using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Runs <c>enemies.json add_waves</c> for one owner: life-threshold waves (once), waves spawned by an attack
    /// (<c>via_attack</c>), repeating phase waves with a cap, kneeling waves released one by one (or all when one is
    /// attacked), phantom waves (hallucination rules, with an attack filter for echoes), and despawn at a phase.
    /// </summary>
    public sealed class WaveRunner
    {
        private sealed class WaveState
        {
            public EnemyAddWave Def;
            public bool Fired;
            public double Timer;
            public double ReleaseTimer;
            public readonly List<AiAgent> Members = new List<AiAgent>();
        }

        private readonly AiAgent _owner;
        private readonly List<WaveState> _waves = new List<WaveState>();

        /// <summary>Creates the runner for an agent with <c>add_waves</c>.</summary>
        public WaveRunner(AiAgent owner)
        {
            _owner = owner ?? throw new ArgumentNullException(nameof(owner));
            if (owner.Profile.Enemy.AddWaves != null)
                foreach (EnemyAddWave w in owner.Profile.Enemy.AddWaves) _waves.Add(new WaveState { Def = w });
            Pack = owner.Director.NewPack();
        }

        /// <summary>The pack every add joins (group aggro among adds).</summary>
        public AiPack Pack { get; }

        /// <summary>Arena centre used to place adds (defaults to the owner's home).</summary>
        public Func<Position3> Center { get; set; }

        /// <summary>Places of the level for adds, by the wave's tag or, without one, its enemy id. Others stand in a circle around the centre.</summary>
        public Dictionary<string, Position3[]> Spots { get; } = new Dictionary<string, Position3[]>();

        /// <summary>Living adds spawned by wave <paramref name="index"/>.</summary>
        public int AliveIn(int index)
        {
            int n = 0;
            foreach (AiAgent a in _waves[index].Members) if (a.Monster.IsAlive && !a.IsDespawned) n++;
            return n;
        }

        /// <summary>Living members of every wave with this tag (niche, ledge, reflection).</summary>
        public List<AiAgent> MembersTagged(string tag, List<AiAgent> into)
        {
            into.Clear();
            foreach (WaveState w in _waves)
                if (w.Def.Tag == tag)
                    foreach (AiAgent a in w.Members) if (a.Monster.IsAlive && !a.IsDespawned) into.Add(a);
            return into;
        }

        /// <summary>Total adds spawned so far.</summary>
        public int SpawnedCount
        {
            get
            {
                int n = 0;
                foreach (WaveState w in _waves) n += w.Members.Count;
                return n;
            }
        }

        /// <summary>Advances threshold, phase and release timers.</summary>
        public void Tick(double dt, string phaseId)
        {
            double lifePct = _owner.LifeFraction * 100;
            foreach (WaveState w in _waves)
            {
                EnemyAddWave d = w.Def;
                if (d.Phase != null)
                {
                    if (d.Phase != phaseId) continue;
                    w.Timer += dt;
                    if (w.Timer >= (d.EverySeconds()))
                    {
                        w.Timer = 0;
                        int cap = d.MaxAlive ?? int.MaxValue;
                        int alive = 0;
                        foreach (AiAgent a in w.Members) if (a.Monster.IsAlive && !a.IsDespawned) alive++;
                        Spawn(w, Math.Min(d.Count, cap - alive));
                    }
                    continue;
                }
                if (!w.Fired && d.ViaAttack == null && d.AtHpPct.HasValue && lifePct <= d.AtHpPct.Value + 1e-9)
                {
                    w.Fired = true;
                    Spawn(w, d.Count);
                }
                if (d.Kneel == true && d.ReleaseEveryS.HasValue) TickRelease(w, dt);
            }
        }

        private void TickRelease(WaveState w, double dt)
        {
            bool provoked = false;
            foreach (AiAgent a in w.Members)
                if (a.Monster.IsAlive && (a.Engaged || a.Monster.Life.Current < a.Monster.Life.Max)) { provoked = true; break; }
            if (provoked)
            {
                foreach (AiAgent a in w.Members) if (a.Monster.IsAlive && !a.Engaged) a.ForceAlert();
                return;
            }
            w.ReleaseTimer += dt;
            if (w.ReleaseTimer < w.Def.ReleaseEveryS.Value) return;
            w.ReleaseTimer = 0;
            foreach (AiAgent a in w.Members)
                if (a.Monster.IsAlive && !a.Engaged) { a.ForceAlert(); break; }
        }

        /// <summary>An attack finished: spawn its <c>via_attack</c> wave for the threshold that triggered it.</summary>
        public void OnAttackFinished(AiAttack attack, double thresholdValue)
        {
            foreach (WaveState w in _waves)
            {
                if (w.Fired || w.Def.ViaAttack != attack.Id) continue;
                if (w.Def.AtHpPct.HasValue && Math.Abs(w.Def.AtHpPct.Value - thresholdValue) > 1e-6) continue;
                w.Fired = true;
                Spawn(w, w.Def.Count);
                return;
            }
        }

        /// <summary>A phase (or transition) started: despawn waves marked <c>despawn_at_phase</c>.</summary>
        public void OnPhaseStarted(string phaseId)
        {
            foreach (WaveState w in _waves)
                if (w.Def.DespawnAtPhase == phaseId)
                    foreach (AiAgent a in w.Members) if (a.Monster.IsAlive) a.Despawn("washed_out");
        }

        /// <summary>Despawns every add (encounter reset or end).</summary>
        public void DespawnAll(string reason)
        {
            foreach (WaveState w in _waves) foreach (AiAgent a in w.Members) if (a.Monster.IsAlive) a.Despawn(reason);
        }

        private void Spawn(WaveState w, int count)
        {
            EnemyAddWave d = w.Def;
            Position3 center = Center != null ? Center() : _owner.Home;
            Spots.TryGetValue(d.Tag ?? d.Enemy, out Position3[] spots);
            for (int i = 0; i < count; i++)
            {
                double ang = 360.0 * (w.Members.Count + i) / Math.Max(1, d.Count) + 15 * _waves.IndexOf(w);
                Position3 pos = spots != null && spots.Length > 0 ? spots[(w.Members.Count) % spots.Length]
                    : AiMath.Offset(center, AiMath.Rotate(new Position3(0, 0, 1), ang), 10);
                var opt = new AiSpawnOptions
                {
                    Phantom = d.Phantom ?? false,
                    Aggro = d.Kneel != true,
                    StartState = d.Kneel == true ? "kneel_passive" : null,
                    AttackFilter = d.Attacks != null && d.Attacks.Count > 0 ? d.Attacks : null,
                    Tag = d.Tag,
                };
                w.Members.Add(_owner.Director.SpawnFor(_owner, d.Enemy, pos, opt, d.Phantom == true ? null : Pack));
            }
        }
    }

    internal static class EnemyAddWaveExtensions
    {
        public static double EverySeconds(this EnemyAddWave w) => w.EveryS ?? double.MaxValue;
    }

    /// <summary>One combat phase of an encounter, with its entry transition.</summary>
    public sealed class EncounterPhase
    {
        /// <summary>Phase id (p1, p2, ...).</summary>
        public string Id;
        /// <summary>Display name.</summary>
        public string Name;
        /// <summary>Upper life % bound.</summary>
        public double Hi;
        /// <summary>Lower life % bound.</summary>
        public double Lo;
        /// <summary>Transition id before this phase (t1, ...), or null.</summary>
        public string TransitionId;
        /// <summary>Transition name.</summary>
        public string TransitionName;
        /// <summary>Invulnerable transition seconds before this phase (0 = none).</summary>
        public double TransitionS;
        /// <summary>Attack-speed bonus.</summary>
        public double AttackSpeedPct;
        /// <summary>Ambient sanity drain per second.</summary>
        public double AmbientSanity;
        /// <summary>Ambient sanity drain during the transition.</summary>
        public double TransitionAmbientSanity;
        /// <summary>Water level during the phase, or null.</summary>
        public string Water;
        /// <summary>Water level during the transition, or null.</summary>
        public string TransitionWater;
        /// <summary>Rooted.</summary>
        public bool Rooted;
    }

    /// <summary>
    /// Phase machine for elites and the boss (ENEMIES.md 6–7): phases by life % (<c>phases[].hp_range_pct</c>),
    /// invulnerable transitions (<c>at_hp_pct</c>/<c>duration_s</c> entries or <c>transition_s</c>) during which life is
    /// held at the threshold, per-phase attack speed, ambient sanity, water level and rooting, the stagger bar reset at
    /// each phase change, fight clock, and the add waves.
    /// </summary>
    public sealed class EncounterController
    {
        private readonly AiAgent _boss;
        private readonly List<EncounterPhase> _phases = new List<EncounterPhase>();

        /// <summary>Builds the controller from the boss's data.</summary>
        public EncounterController(AiAgent boss)
        {
            _boss = boss ?? throw new ArgumentNullException(nameof(boss));
            List<EnemyPhase> data = boss.Profile.Enemy.Phases;
            if (data == null || data.Count == 0) throw new InvalidOperationException("enemies.json " + boss.Profile.Enemy.Id + " has no phases");
            foreach (EnemyPhase p in data)
            {
                if (p.HpRangePct == null || p.HpRangePct.Count != 2) continue;
                var ph = new EncounterPhase
                {
                    Id = p.Id, Name = p.Name, Hi = p.HpRangePct[0], Lo = p.HpRangePct[1], AttackSpeedPct = p.AttackSpeedPct ?? 0,
                    AmbientSanity = p.AmbientSanityPerS ?? 0, Water = p.WaterLevel, Rooted = p.Rooted ?? false, TransitionS = p.TransitionS ?? 0,
                };
                if (ph.TransitionS > 0) { ph.TransitionId = "to_" + p.Id; ph.TransitionName = p.Name; }
                foreach (EnemyPhase t in data)
                    if (t.AtHpPct.HasValue && t.DurationS.HasValue && Math.Abs(t.AtHpPct.Value - ph.Hi) < 1e-6)
                    {
                        ph.TransitionId = t.Id;
                        ph.TransitionName = t.Name;
                        ph.TransitionS = t.DurationS.Value;
                        ph.TransitionAmbientSanity = t.AmbientSanityPerS ?? ph.AmbientSanity;
                        ph.TransitionWater = t.WaterLevel;
                    }
                if (ph.TransitionAmbientSanity <= 0) ph.TransitionAmbientSanity = ph.AmbientSanity;
                _phases.Add(ph);
            }
            Waves = new WaveRunner(boss);
        }

        /// <summary>Combat phases in order.</summary>
        public IReadOnlyList<EncounterPhase> Phases => _phases;
        /// <summary>Index of the current (or upcoming, during a transition) phase.</summary>
        public int PhaseIndex { get; private set; }
        /// <summary>Current phase.</summary>
        public EncounterPhase Phase => _phases[PhaseIndex];
        /// <summary>True during an invulnerable transition.</summary>
        public bool InTransition { get; private set; }
        /// <summary>Seconds left in the transition.</summary>
        public double TransitionLeft { get; private set; }
        /// <summary>Current phase or transition id.</summary>
        public string CurrentId => InTransition ? Phase.TransitionId : Phase.Id;
        /// <summary>Clock time since the fight started (transitions included).</summary>
        public double FightTime { get; private set; }
        /// <summary>Seconds since the current phase (not transition) began.</summary>
        public double PhaseTime { get; private set; }
        /// <summary>Started (player engaged).</summary>
        public bool Started { get; private set; }
        /// <summary>Waves.</summary>
        public WaveRunner Waves { get; }
        /// <summary>Extra attack speed added on top of the phase's (enrage).</summary>
        public double ExtraAttackSpeedPct { get; set; }
        /// <summary>Current water level id, or null.</summary>
        public string Water { get; private set; }
        /// <summary>Ids of phases/transitions entered, in order (for tests and UI).</summary>
        public readonly List<string> History = new List<string>();

        /// <summary>Ambient sanity drain now (phase or transition).</summary>
        public double AmbientSanity => InTransition ? Phase.TransitionAmbientSanity : Phase.AmbientSanity;

        /// <summary>Raised when a phase begins (after its transition).</summary>
        public event Action<EncounterPhase> PhaseStarted;
        /// <summary>Raised when a transition begins.</summary>
        public event Action<EncounterPhase> TransitionStarted;

        /// <summary>Starts the fight (first phase).</summary>
        public void Start()
        {
            if (Started) return;
            Started = true;
            PhaseIndex = 0;
            EnterPhase();
        }

        /// <summary>Sets the water level (emits <see cref="AiEventKind.WaterLevel"/> on a change).</summary>
        public void SetWater(string level, double overSeconds)
        {
            if (level == null || level == Water) return;
            Water = level;
            _boss.Emit(new AiEvent { Kind = AiEventKind.WaterLevel, Id = level, Duration = overSeconds });
        }

        /// <summary>Advances the clock, transitions and waves.</summary>
        public void Tick(double dt)
        {
            if (!Started || !_boss.Monster.IsAlive) return;
            FightTime += dt;
            if (InTransition)
            {
                TransitionLeft -= dt;
                if (TransitionLeft <= 0)
                {
                    InTransition = false;
                    _boss.Emit(new AiEvent { Kind = AiEventKind.TransitionEnded, Id = Phase.TransitionId });
                    _boss.SetTransition(false, null);
                    EnterPhase();
                }
                return;
            }
            PhaseTime += dt;
            double lifePct = _boss.LifeFraction * 100;
            if (PhaseIndex < _phases.Count - 1 && lifePct <= Phase.Lo + 1e-9)
            {
                // Hold life at the threshold: phases can't be skipped.
                _boss.Monster.Life.Set(_boss.Monster.Life.Max * Phase.Lo / 100.0);
                PhaseIndex++;
                if (Phase.TransitionS > 0)
                {
                    InTransition = true;
                    TransitionLeft = Phase.TransitionS;
                    History.Add(Phase.TransitionId);
                    _boss.SetTransition(true, Phase.TransitionId);
                    _boss.Emit(new AiEvent { Kind = AiEventKind.TransitionStarted, Id = Phase.TransitionId, Text = Phase.TransitionName, Duration = Phase.TransitionS });
                    Waves.OnPhaseStarted(Phase.TransitionId);
                    TransitionStarted?.Invoke(Phase);
                    SetWater(Phase.TransitionWater, Phase.TransitionS);
                }
                else EnterPhase();
                return;
            }
            Waves.Tick(dt, Phase.Id);
        }

        private void EnterPhase()
        {
            EncounterPhase p = Phase;
            PhaseTime = 0;
            History.Add(p.Id);
            _boss.SetPhase(p.Id);
            _boss.AttackSpeedBonusPct = p.AttackSpeedPct + ExtraAttackSpeedPct;
            _boss.Rooted = p.Rooted;
            _boss.Monster.ResetStaggerBuildup();
            _boss.Emit(new AiEvent { Kind = AiEventKind.PhaseStarted, Id = p.Id, Text = p.Name });
            Waves.OnPhaseStarted(p.Id);
            SetWater(p.Water, 0);
            PhaseStarted?.Invoke(p);
        }

        /// <summary>Re-applies the phase attack speed plus <see cref="ExtraAttackSpeedPct"/>.</summary>
        public void RefreshAttackSpeed() => _boss.AttackSpeedBonusPct = Phase.AttackSpeedPct + ExtraAttackSpeedPct;
    }

    /// <summary>
    /// Base for elite/boss encounters: always aware once the player is within <see cref="EngageRadius"/> of the arena
    /// (or the level calls <see cref="StartEncounter"/>, or he is hit), a phase controller, melee chase (unless rooted),
    /// and wave hooks.
    /// </summary>
    public abstract class EncounterBehaviour : AiBehaviour
    {
        private Position3? _arena;

        /// <summary>The phase machine (created on spawn).</summary>
        public EncounterController Encounter { get; private set; }

        /// <summary>The agent this behaviour drives.</summary>
        public AiAgent Agent { get; private set; }

        /// <summary>Player distance from the arena centre that starts the fight.</summary>
        public double EngageRadius { get; set; } = 20;

        /// <summary>Sets the arena centre (lens, well, chapel, dais); default is the spawn point.</summary>
        public void SetArena(Position3 center) => _arena = center;

        /// <inheritdoc/>
        public override Position3 ArenaCenter(AiAgent a) => _arena ?? a.Home;

        /// <summary>Starts the fight now (the level's arena trigger).</summary>
        public void StartEncounter()
        {
            if (!Agent.Engaged) Agent.Engage();
        }

        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            Agent = a;
            Encounter = new EncounterController(a);
            Encounter.Waves.Center = () => ArenaCenter(a);
            base.OnSpawn(a);
            Setup(a);
        }

        /// <summary>Reads encounter params (called once on spawn).</summary>
        protected virtual void Setup(AiAgent a) { }

        /// <inheritdoc/>
        public override void OnEngaged(AiAgent a) => Encounter.Start();

        /// <inheritdoc/>
        public override void TickAlways(AiAgent a, double dt)
        {
            if (!a.Monster.IsAlive || !Encounter.Started) return;
            Encounter.Tick(dt);
            TickEncounter(a, dt);
        }

        /// <summary>Arena hazards and scripted timers (alive, fight started, every tick including transitions).</summary>
        protected virtual void TickEncounter(AiAgent a, double dt) { }

        /// <inheritdoc/>
        public override void Tick(AiAgent a, double dt)
        {
            if (a.State == AiState.Transition) return;
            if (!a.Engaged)
            {
                a.SetState(AiState.Idle, "idle");
                if (a.World.PlayerAlive && AiMath.Dist(ArenaCenter(a), a.World.PlayerPosition) <= EngageRadius) a.Engage();
                return;
            }
            if (!a.AlertDone()) return;
            if (!a.World.PlayerAlive) { a.SetState(AiState.Idle, "idle"); return; }
            Fight(a, dt);
        }

        /// <summary>Engaged fight logic (default: forced triggers, weighted attacks, chase within <see cref="Leash"/>).</summary>
        protected virtual void Fight(AiAgent a, double dt)
        {
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            if (a.Rooted) { a.SetState(AiState.Chase, "rooted"); return; }
            Position3 target = a.World.PlayerPosition;
            double leash = Leash(a);
            if (leash > 0 && AiMath.Dist(ArenaCenter(a), target) > leash)
                target = AiMath.Offset(ArenaCenter(a), AiMath.Dir(ArenaCenter(a), target), leash);
            a.SetState(AiState.Chase, "chase");
            if (AiMath.Dist(a.Position, target) > a.MeleeReach()) a.Move(target, a.Profile.ChaseSpeed, Locomotion.Run);
        }

        /// <summary>How far from the arena centre the boss may go in this phase (0 = anywhere).</summary>
        protected virtual double Leash(AiAgent a) => 0;

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            if (!interrupted && attack.Trigger == AttackTrigger.HpThreshold) Encounter.Waves.OnAttackFinished(attack, a.LastThresholdValue);
        }

        /// <summary>Ambient Sanity change per second at a point (negative = drain): phase drain by default.</summary>
        public virtual double SanityRateAt(Position3 point) => Encounter.Started && Agent.Monster.IsAlive ? -Encounter.AmbientSanity : 0;
    }

    /// <summary>
    /// Phantom copy of an encounter monster (Tide-Bishop "Reflections"): stands where it appeared and casts only its
    /// filtered attacks (<c>add_waves[].attacks</c>), sanity-only damage.
    /// </summary>
    public sealed class EchoBehaviour : AiBehaviour
    {
        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            if (a.Options.AttackFilter != null && a.Options.AttackFilter.Count > 0)
            {
                AiAttack first = a.Profile.FindAttack(a.Options.AttackFilter[0]);
                if (first?.Phase != null) a.SetPhase(first.Phase);
            }
            a.Rooted = true;
            base.OnSpawn(a);
            a.Engage();
        }

        /// <inheritdoc/>
        public override void Tick(AiAgent a, double dt)
        {
            if (!a.AlertDone()) return;
            if (!a.World.PlayerAlive) return;
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) a.StartAttack(atk, a.World.PlayerPosition);
            else a.SetState(AiState.Chase, "echo");
        }
    }
}

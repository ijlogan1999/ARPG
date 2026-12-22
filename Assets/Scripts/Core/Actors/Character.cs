using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Actors
{
    /// <summary>
    /// The player character at runtime: stat sheet, Life/Will/Ward/Sanity pools, regeneration and
    /// out-of-combat regen, leech and on-hit/on-kill effects, the dodge roll, tonics, player stagger (stun), and
    /// death/respawn (MECHANICS 4, 6.2, 6.4, 8, 9). Attach a <see cref="Sanity.SanitySystem"/> with
    /// <see cref="AttachSanity"/> and an ailment system with <see cref="Ailments"/>. Advance with <see cref="Tick"/>.
    /// </summary>
    public sealed class Character : CombatActor, ISaveable
    {
        /// <summary>Seconds the <c>recently_dodged</c> / <c>recently_killed</c> conditions last.</summary>
        public const double RecentlyWindow = 4.0;

        /// <summary>Seconds over which <c>damage_taken_recouped_as_life_pct</c> returns Life (stats.json).</summary>
        public const double RecoupSeconds = 3.0;

        private readonly Resource _sanity;
        private readonly List<(double perSec, double left)> _leech = new List<(double, double)>();
        private readonly List<(double perSec, double left)> _recoup = new List<(double, double)>();
        private double _sinceCombat = double.MaxValue / 4;
        private readonly double _baseMoveSpeed;
        private double _sinceDodge = double.MaxValue / 4, _sinceKill = double.MaxValue / 4;
        private double _stunLeft, _stunImmunity, _sinceStaggerHit, _staggerDecayRate;
        private double _deathTimer;
        private IAilmentSystem _ailments;
        private double _lastDt;

        /// <summary>Creates a player of a class at a level from data (class bases, attributes, base mods).</summary>
        public static Character Create(GameDatabase db, StatRegistry registry, string classId, int level, IRandom rng = null, string entityId = "player")
        {
            var cond = new CombatConditionSource(new ConditionState());
            StatCollection stats = CharacterStatsFactory.CreatePlayer(db, registry, classId, level, cond);
            var c = new Character(db, stats, level, classId, entityId);
            if (rng != null) c.EvasionEntropy = rng.NextInt(0, 100);
            return c;
        }

        /// <summary>Creates a player over an existing stat sheet (tests, custom setups). Pools start full.</summary>
        public Character(GameDatabase db, StatCollection stats, int level, string classId = null, string entityId = "player")
            : base(db, entityId, Team.Player, level, stats)
        {
            ClassId = classId;
            _sanity = new Resource(Math.Max(0, stats.Get("max_sanity")), Math.Min(db.Constants.Sanity.Start, stats.Get("max_sanity")));
            ClassDef def = classId != null ? db.Classes.Get(classId) : null;
            Feel = def?.Feel;
            _baseMoveSpeed = def?.MoveSpeedMps ?? db.Constants.Movement.MoveSpeed;
            Dodge = new DodgeController(db.Constants.Movement.Dodge, Feel);
            Dodge.Started += () => { _sinceDodge = 0; Conditions.Set(ConditionIds.RecentlyDodged, true); };
            Tonics = new TonicBelt(db, this);
        }

        /// <summary>Rhythm and impact of the class (classes.json <c>feel</c>), or null for ad-hoc characters.</summary>
        public ClassFeel Feel { get; }

        /// <summary>Class id (classes.json), or null for ad-hoc characters.</summary>
        public string ClassId { get; }

        /// <inheritdoc/>
        public override Resource Sanity => _sanity;

        /// <summary>The sanity system (null until attached).</summary>
        public SanitySystem SanitySystem { get; private set; }

        /// <summary>Ailment system (respawn clearing; passed on to the sanity system for Dread). May be null.</summary>
        public IAilmentSystem Ailments
        {
            get => _ailments;
            set { _ailments = value; if (SanitySystem != null) SanitySystem.Ailments = value; }
        }

        /// <summary>The dodge roll state machine.</summary>
        public DodgeController Dodge { get; }

        /// <summary>The two tonic slots.</summary>
        public TonicBelt Tonics { get; }

        /// <summary>Creates (or replaces) the sanity system for this character and returns it.</summary>
        public SanitySystem AttachSanity(Events.IEventBus bus, IRandom rng)
        {
            SanitySystem = new SanitySystem(Db, this, bus, rng, Ailments);
            return SanitySystem;
        }

        // ================================================================== ICombatActor

        /// <inheritdoc/>
        public override MonsterRarity Rarity => MonsterRarity.Normal;
        /// <inheritdoc/>
        public override bool IsPlayer => true;
        /// <inheritdoc/>
        public override double Accuracy => 0;
        /// <inheritdoc/>
        public override bool IsStaggered => false; // players are stunned, not "staggered" (no 20 % more damage taken)
        /// <inheritdoc/>
        public override double AilmentThreshold => Stats.Get("max_life") * (1 + Stats.Get("ailment_threshold_pct") / 100.0);
        /// <inheritdoc/>
        public override bool IsInvulnerable => Dodge.InIFrames;

        // ================================================================== state for the Unity layer

        /// <summary>Stunned by player stagger (0.4 s).</summary>
        public bool IsStunned => _stunLeft > 0;

        /// <summary>Frozen by an ailment.</summary>
        public bool IsFrozen => Conditions.IsActive(ActorConditionIds.Frozen);

        /// <summary>In Breakdown (input locked).</summary>
        public bool InBreakdown => SanitySystem != null && SanitySystem.InBreakdown;

        /// <summary>Input is ignored (Breakdown, stun, frozen, dead).</summary>
        public bool IsInputLocked => !IsAlive || InBreakdown || IsStunned || IsFrozen;

        /// <summary>True when skills and movement may be used.</summary>
        public bool CanAct => !IsInputLocked;

        /// <summary>In combat: took or dealt hit damage in the last 5 s, or an aggroed enemy is within 20 m.</summary>
        public bool InCombat => _sinceCombat < C.CombatState.InCombatWindow || EnemiesNearby;

        /// <summary>Set by the AI/world layer: an aggroed enemy is within 20 m.</summary>
        public bool EnemiesNearby { get; set; }

        /// <summary>Player stagger threshold: <c>0.5 × max_life + poise</c>.</summary>
        public double StaggerThreshold => 0.5 * Stats.Get("max_life") + Stats.Get("poise");

        /// <summary>Seconds left on the death screen before respawn is allowed (0 when alive or ready).</summary>
        public double DeathScreenRemaining => IsAlive ? 0 : Math.Max(0, _deathTimer);

        /// <summary>Dead and the death screen delay has passed.</summary>
        public bool CanRespawn => !IsAlive && _deathTimer <= 0;

        /// <summary>Extra speed while travelling: in town, or when no fight is on. Set by the session.</summary>
        public double TravelSpeedPct { get; set; }

        /// <summary>Base movement speed in m/s: <c>class move_speed_mps × (1 + movement_speed_pct/100) × (1 + action_speed_pct/100)</c>, plus the travel speed.</summary>
        public double MoveSpeed => _baseMoveSpeed * (1 + TravelSpeedPct / 100.0) * Math.Max(0, 1 + Stats.Get("movement_speed_pct") / 100.0) * Math.Max(0, 1 + Stats.Get("action_speed_pct") / 100.0);

        // ================================================================== actions

        /// <summary>Starts a dodge roll if possible (not frozen, stunned or in Breakdown; cooldown ready).</summary>
        public bool TryDodge()
        {
            bool blocked = !IsAlive || InBreakdown || IsStunned || IsFrozen;
            return Dodge.TryStart(Stats.Get("action_speed_pct"), Stats.Get("dodge_distance_pct"), Stats.Get("dodge_cooldown_recovery_pct"), blocked);
        }

        /// <summary>Drinks the tonic in a slot.</summary>
        public TonicUseResult UseTonic(int slot) => Tonics.TryUse(slot);

        /// <summary>Entering a lit safe haven: refills tonics (sanity restore comes from the SanitySystem environment).</summary>
        public void OnEnterSafeHaven() => Tonics.RefillAll();

        /// <summary>Level up: re-applies class bases, fully restores Life and Will, +10 sanity.</summary>
        public void SetLevel(int newLevel)
        {
            if (newLevel <= Level) { Level = Math.Max(1, newLevel); return; }
            Level = newLevel;
            if (ClassId != null) CharacterStatsFactory.ApplyLevel(Stats, Db.Classes.Get(ClassId), newLevel);
            SyncPools();
            if (C.PlayerBase.LevelUpRestoresLifeWill) { Life.Fill(); Will.Fill(); }
            SanitySystem?.OnLevelUp();
        }

        // ================================================================== damage hooks

        /// <inheritdoc/>
        public override void ApplyDamage(in DamageResult result)
        {
            if (!IsAlive) return;
            if (result.TotalTaken > 0 || result.SanityLost > 0) _sinceCombat = 0;
            base.ApplyDamage(result);
            double recoup = Stats.Get("damage_taken_recouped_as_life_pct");
            if (recoup > 0 && result.LifeLost > 0 && IsAlive) _recoup.Add((result.LifeLost * recoup / 100.0 / RecoupSeconds, RecoupSeconds));
            if (result.SanityLost > 0)
            {
                if (SanitySystem != null) SanitySystem.Lose(result.SanityLost, result.IsDot ? "eldritch_dot" : "eldritch_damage", false);
                else _sanity.Add(-result.SanityLost);
            }
        }

        /// <inheritdoc/>
        public override void OnDealtDamage(in DamageResult result)
        {
            double total = result.TotalTaken;
            if (total > 0) _sinceCombat = 0;
            if (!result.IsDot && total > 0)
            {
                double leechPct = Stats.Get("life_leech_pct");
                if (leechPct > 0)
                {
                    double duration = Math.Max(0.01, C.PlayerBase.LeechDuration);
                    _leech.Add((total * leechPct / 100.0 / duration, duration));
                }
                double onHit = Stats.Get("life_on_hit");
                if (onHit > 0) HealLife(onHit);
            }
            if (result.Killed)
            {
                var victim = result.Target as ICombatActor;
                bool halluc = victim != null && victim.IsHallucination;
                bool unseen = victim != null && victim.IsUnseen;
                if (!halluc)
                {
                    HealLife(Stats.Get("life_on_kill") + (Stats.Registry.Contains("life_on_kill_pct") ? Life.Max * Stats.Get("life_on_kill_pct") / 100.0 : 0));
                    Will.Add(Stats.Get("will_on_kill"));
                    _sinceKill = 0;
                    Conditions.Set(ConditionIds.RecentlyKilled, true);
                }
                Tonics.OnKill(result.Target.Rarity, unseen, halluc);
                SanitySystem?.OnEnemyKilled(unseen, halluc);
            }
        }

        /// <inheritdoc/>
        protected override void AddStagger(double amount)
        {
            if (_stunImmunity > 0 || _stunLeft > 0 || Stats.IsSet("stagger_immune")) return;
            StaggerBuildup += amount;
            _sinceStaggerHit = 0;
            _staggerDecayRate = 0;
            if (StaggerBuildup >= StaggerThreshold)
            {
                StaggerBuildup = 0;
                _stunLeft = C.Stagger.Player.StunDuration * Math.Max(0, 1 + (Stats.Registry.Contains("stun_duration_pct") ? Stats.Get("stun_duration_pct") : 0) / 100.0);
                Conditions.Set(ActorConditionIds.Stunned, true);
                if (Dodge.IsRolling) Dodge.Cancel();
            }
        }

        /// <inheritdoc/>
        protected override void TickStagger(double dt)
        {
            var p = C.Stagger.Player;
            if (_stunLeft > 0)
            {
                _stunLeft -= dt;
                if (_stunLeft <= 1e-9) { _stunLeft = 0; _stunImmunity = p.ImmunityAfter; Conditions.Set(ActorConditionIds.Stunned, false); }
                return;
            }
            if (_stunImmunity > 0) _stunImmunity = Math.Max(0, _stunImmunity - dt);
            if (StaggerBuildup > 0)
            {
                _sinceStaggerHit += dt;
                double decayTime = Math.Min(dt, _sinceStaggerHit - p.DecayDelay);
                if (decayTime > 0)
                {
                    if (_staggerDecayRate <= 0) _staggerDecayRate = StaggerBuildup / Math.Max(0.01, p.DecayTime);
                    StaggerBuildup = Math.Max(0, StaggerBuildup - _staggerDecayRate * decayTime);
                }
            }
        }

        /// <inheritdoc/>
        protected override double ExtraLifeRegenPerSecond() => Life.Max * C.PlayerBase.OutOfCombatLifeRegenPct / 100.0 * OutOfCombatFraction();

        /// <inheritdoc/>
        protected override double ExtraWillRegenPerSecond() => Will.Max * C.PlayerBase.OutOfCombatWillRegenPct / 100.0 * OutOfCombatFraction();

        /// <summary>Share of the current step spent out of combat (the 5 s delay can end mid-step).</summary>
        private double OutOfCombatFraction()
        {
            if (EnemiesNearby || _lastDt <= 0) return 0;
            double delay = Math.Max(C.PlayerBase.OutOfCombatDelay, C.CombatState.InCombatWindow);
            return Math.Max(0, Math.Min(1, (_sinceCombat - delay) / _lastDt));
        }

        // ================================================================== tick

        /// <inheritdoc/>
        public override void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            if (_sanity.Max != Stats.Get("max_sanity")) _sanity.SetMax(Math.Max(0, Stats.Get("max_sanity")), preserveRatio: false);
            _sinceCombat += deltaSeconds;
            _lastDt = deltaSeconds;
            if (!IsAlive) { _deathTimer -= deltaSeconds; base.Tick(deltaSeconds); return; }

            Dodge.Tick(deltaSeconds);
            Conditions.Set(ActorConditionIds.Dodging, Dodge.InIFrames);
            _sinceDodge += deltaSeconds;
            _sinceKill += deltaSeconds;
            if (_sinceDodge >= RecentlyWindow) Conditions.Set(ConditionIds.RecentlyDodged, false);
            if (_sinceKill >= RecentlyWindow) Conditions.Set(ConditionIds.RecentlyKilled, false);

            TickLeech(deltaSeconds);
            HealLife(TimedRate(_recoup, deltaSeconds) * deltaSeconds);
            Tonics.Tick(deltaSeconds);
            base.Tick(deltaSeconds);
        }

        private void TickLeech(double dt)
        {
            if (_leech.Count == 0) return;
            double rate = TimedRate(_leech, dt);
            double cap = Life.Max * C.PlayerBase.LeechRateCapPctPerSec / 100.0;
            HealLife(Math.Min(rate, cap) * dt);
        }

        // Average healing per second of timed heals over this step; expired ones are removed.
        private static double TimedRate(List<(double perSec, double left)> heals, double dt)
        {
            double rate = 0;
            for (int i = heals.Count - 1; i >= 0; i--)
            {
                var (perSec, left) = heals[i];
                rate += perSec * Math.Min(dt, left) / dt;
                left -= dt;
                if (left <= 1e-9) heals.RemoveAt(i);
                else heals[i] = (perSec, left);
            }
            return rate;
        }

        // ================================================================== death and respawn (MECHANICS 9, D23)

        /// <inheritdoc/>
        protected override void OnDied(in DamageResult killingBlow)
        {
            _deathTimer = DeathRules.DeathScreenDelay(Db);
            Dodge.Reset();
            _leech.Clear();
            _recoup.Clear();
            _stunLeft = 0;
            Conditions.Set(ActorConditionIds.Stunned, false);
        }

        /// <summary>
        /// Respawns at the last checkpoint (the caller moves the body): full Life/Will/Ward, sanity 75, full tonics,
        /// ailments, buffs (<c>status_*</c> modifiers) and hallucinations cleared. XP loss is applied by progression
        /// via <see cref="DeathRules.XpLoss"/> (Act I: none). Returns false if the death screen hasn't finished.
        /// </summary>
        public bool Respawn(bool force = false)
        {
            if (IsAlive || (!force && !CanRespawn)) return false;
            Ailments?.Clear(this);
            var buffSources = new List<string>();
            foreach (StatModifier m in Stats.AllModifiers())
                if (m.Source.StartsWith("status_", StringComparison.Ordinal) && !buffSources.Contains(m.Source)) buffSources.Add(m.Source);
            foreach (string s in buffSources) Stats.RemoveModifiersFromSource(s);
            Tonics.ClearEffects();
            RestoreFull();
            _stunLeft = 0;
            _stunImmunity = 0;
            _sinceCombat = double.MaxValue / 4;
            Dodge.Reset();
            Tonics.RefillAll();
            if (SanitySystem != null) SanitySystem.OnRespawn();
            else _sanity.Set(DeathRules.RespawnSanity(Db));
            return true;
        }

        // ================================================================== save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            save.Character.ClassId = ClassId ?? save.Character.ClassId;
            save.Character.Level = Level;
            save.Character.Life = Life.Current;
            save.Character.Will = Will.Current;
            save.Character.Ward = Ward.Current;
            save.Character.EvasionEntropy = EvasionEntropy;
            if (SanitySystem != null) SanitySystem.WriteTo(save);
            else save.Character.Sanity = _sanity.Current;
        }

        /// <inheritdoc/>
        public void ReadFrom(SaveGame save)
        {
            SyncPools();
            Life.Set(save.Character.Life > 0 ? save.Character.Life : Life.Max);
            Will.Set(save.Character.Will);
            Ward.Set(save.Character.Ward);
            EvasionEntropy = save.Character.EvasionEntropy;
            if (SanitySystem != null) SanitySystem.ReadFrom(save);
            else _sanity.Set(save.Character.Sanity);
        }
    }
}

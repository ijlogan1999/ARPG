using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>Optional settings for spawning an agent.</summary>
    public sealed class AiSpawnOptions
    {
        /// <summary>Hallucination (sanity-only hits, 1 Life, limited lifetime).</summary>
        public bool Phantom;
        /// <summary>Start state override (idle, dormant, hidden, disguised, guard, kneel_passive), or null for the profile's.</summary>
        public string StartState;
        /// <summary>Start aggroed on the player (adds, phantoms, Unseen).</summary>
        public bool Aggro;
        /// <summary>Life fraction to start at (moth split halves).</summary>
        public double LifeFraction = 1.0;
        /// <summary>Monster mods to apply (stats via <see cref="Monster.ApplyMonsterMod"/>, effects by the AI).</summary>
        public IReadOnlyList<MonsterModDef> Mods;
        /// <summary>Only these attacks may be used (phantom echoes), or null for all.</summary>
        public IReadOnlyList<string> AttackFilter;
        /// <summary>Placement/role tag from data (niche, ledge, reflection), or null.</summary>
        public string Tag;
        /// <summary>Moth split children don't split again.</summary>
        public bool NoSplit;
        /// <summary>Phantom lifetime override in seconds (0 = constants hallucination lifetime).</summary>
        public double PhantomLifetime;
        /// <summary>It stands as an exhibit, turned to this angle (degrees, 0 = +Z), until somebody comes close. Null for all others.</summary>
        public double? ExhibitYaw;
    }

    /// <summary>
    /// One monster's decision maker: perception (aggro radius, line of sight, leash), the attack pipeline
    /// (selection by range/cooldown/weight/trigger → wind-up with <see cref="TelegraphRequest"/> → <see cref="AttackRequest"/>
    /// exactly when the fill completes → active hits → recovery), stagger interrupts, death effects, monster-mod
    /// effects and an archetype <see cref="AiBehaviour"/> for everything specific. Tick once per frame through
    /// <see cref="AiDirector.Tick"/>; read <see cref="Intent"/>.
    /// </summary>
    public sealed class AiAgent
    {
        private struct Pending
        {
            public double At;
            public bool IsTelegraph;
            public int Step;
            public int Decal;
            public int HitIndex;
            public AttackShape Area;
            public double Delay;
            public double Fill;
        }

        private readonly List<Pending> _pending = new List<Pending>(16);
        private readonly double[] _cooldown;
        private readonly HashSet<string> _firedOnce = new HashSet<string>();
        private readonly double[] _lastUse;
        private readonly List<TimedMod> _timedMods = new List<TimedMod>(2);
        private readonly HashSet<string> _attackFilter;
        private readonly AiModEffects _modEffects;

        private AiAttack _attack;
        private bool _deathAction;
        private int _seq;
        private int _step;
        private double _actionTime;
        private double _stepStart;
        private double _stepFill;
        private double _recoveryLeft;
        private double _recoveryTotal;
        private Position3 _targetPoint;
        private Position3 _attackDir;
        private AttackShape _lastArea;
        private bool _stepsDone;
        private double _forcedStagger;
        private double _actionMoveSpeed;
        private Position3 _actionMoveTarget;
        private Locomotion _actionLocomotion;
        private bool _hasActionMove;
        private bool _deathHandled;
        private double _windupOverride = -1;
        private double _phaseStartTime;

        private struct TimedMod
        {
            public string Source;
            public double Left;
        }

        private bool _ticking;

        internal AiAgent(AiDirector director, Monster monster, AiProfile profile, AiBehaviour behaviour, IRandom rng, AiSpawnOptions options)
        {
            Director = director;
            Monster = monster;
            Profile = profile;
            Behaviour = behaviour;
            Rng = rng;
            Options = options ?? new AiSpawnOptions();
            IsPhantom = Options.Phantom;
            _cooldown = new double[profile.Attacks.Count];
            _lastUse = new double[profile.Attacks.Count];
            for (int i = 0; i < _lastUse.Length; i++) _lastUse[i] = double.NegativeInfinity;
            if (Options.AttackFilter != null) _attackFilter = new HashSet<string>(Options.AttackFilter);
            Home = monster.Position;
            Mods = Options.Mods ?? Array.Empty<MonsterModDef>();
            _modEffects = new AiModEffects(this);
            Intent = new AiIntent();
            _phaseStartTime = director.Time;
            if (IsPhantom)
                PhantomTimeLeft = Options.PhantomLifetime > 0 ? Options.PhantomLifetime : director.Db.Constants.Sanity.Hallucinations.Lifetime;
        }

        // ================================================================== identity and wiring

        /// <summary>Runtime id (the monster's entity id).</summary>
        public string Id => Monster.EntityId;
        /// <summary>The body (stats, life, stagger).</summary>
        public Monster Monster { get; }
        /// <summary>AI data.</summary>
        public AiProfile Profile { get; }
        /// <summary>Archetype behaviour.</summary>
        public AiBehaviour Behaviour { get; }
        /// <summary>Owning director.</summary>
        public AiDirector Director { get; }
        /// <summary>World facts.</summary>
        public IAiWorld World => _decoy != null ? _decoy : Director.World;
        /// <summary>This agent's random stream.</summary>
        public IRandom Rng { get; }
        /// <summary>Spawn options.</summary>
        public AiSpawnOptions Options { get; }
        /// <summary>Pack, or null.</summary>
        public AiPack Pack { get; internal set; }
        /// <summary>Monster-mod effect runtime (auras for the view, Kindred numbers, blink, regen).</summary>
        public AiModEffects ModEffects => _modEffects;
        /// <summary>Applied monster mods.</summary>
        public IReadOnlyList<MonsterModDef> Mods { get; }
        /// <summary>Hallucination.</summary>
        public bool IsPhantom { get; }
        /// <summary>Seconds left before a phantom despawns.</summary>
        public double PhantomTimeLeft { get; private set; }
        /// <summary>This tick's output.</summary>
        public AiIntent Intent { get; }
        /// <summary>Behaviour-private state slot (archetypes keep their per-agent memory here).</summary>
        public object Memory { get; set; }

        /// <summary>Seconds a knockback or pull takes.</summary>
        public const double PushSeconds = 0.2;

        private DecoyWorld _decoy;
        private double _tauntLeft, _pushLeft;
        private Position3 _push;

        // ================================================================== state

        /// <summary>Coarse state.</summary>
        public AiState State { get; private set; }
        /// <summary>ENEMIES.md behaviour state name.</summary>
        public string BehaviourState { get; private set; } = "idle";
        /// <summary>Behaviour name when the agent died (kneel_passive Hearers cost Sanity), or null while alive.</summary>
        public string BehaviourStateAtDeath { get; private set; }
        /// <summary>Seconds in the current <see cref="State"/>.</summary>
        public double TimeInState { get; private set; }
        /// <summary>Seconds since aggro.</summary>
        public double TimeEngaged { get; private set; }
        /// <summary>Aggroed on the player.</summary>
        public bool Engaged { get; private set; }
        /// <summary>Home/spawn point (rare escorts follow their leader).</summary>
        public Position3 Home { get; set; }
        /// <summary>Current position (written by the Unity adapter into the monster).</summary>
        public Position3 Position => Monster.Position;
        /// <summary>Current encounter phase id (attacks with a <c>phase</c> must match), or null.</summary>
        public string PhaseId { get; private set; }
        /// <summary>Scripted attack-speed bonus (phase, enrage).</summary>
        public double AttackSpeedBonusPct { get; set; }
        /// <summary>No movement (rooted phases, kneeling).</summary>
        public bool Rooted { get; set; }
        /// <summary>Visible to the player (false while hidden).</summary>
        public bool Visible { get; set; } = true;
        /// <summary>Attacks completed (Angle-Whelp recede count; reset by behaviours).</summary>
        public int AttacksDone { get; set; }
        /// <summary>The attack in progress, or null.</summary>
        public AiAttack CurrentAttack => _attack;
        /// <summary>
        /// How far the current attack step is, for the animator: 0..0.5 over the wind-up, 0.5 at the strike, 0.5..1 over
        /// the recovery. The telegraph and the clip read the same clock, so they always strike together.
        /// </summary>
        public double AttackProgress
        {
            get
            {
                if (_attack == null) return 0;
                if (_recoveryTotal > 0) return 0.5 + 0.5 * Math.Min(1, Math.Max(0, 1 - _recoveryLeft / _recoveryTotal));
                return _stepsDone || _stepFill <= 0 ? 0.5 : 0.5 * Math.Min(1, Math.Max(0, (_actionTime - _stepStart) / _stepFill));
            }
        }
        /// <summary>Changes with every attack step, so the animator knows when to start the clip again.</summary>
        public int AttackKey => _attack == null ? 0 : _seq * 8 + _step + 1;
        /// <summary>True while an attack (wind-up, channel, active or recovery) is in progress.</summary>
        public bool IsAttacking => _attack != null;
        /// <summary>The target point of the attack in progress.</summary>
        public Position3 AttackTarget => _targetPoint;
        /// <summary>Attack direction of the attack in progress.</summary>
        public Position3 AttackDirection => _attackDir;
        /// <summary>A skeleton of the museum that began as an exhibit.</summary>
        public bool IsExhibit => Options.ExhibitYaw.HasValue;

        /// <summary>Where its body points (reported by the engine; matters for long bodies only).</summary>
        public Position3 Facing { get; set; } = new Position3(0, 0, 1);

        /// <summary>The point of the body's middle line nearest to <paramref name="from"/>: its position, unless it is long.</summary>
        public Position3 BodyPoint(Position3 from)
        {
            double half = Behaviour.BodyHalfLength(this);
            return half <= 0 ? Position : AiMath.NearestOnSegment(from, AiMath.Offset(Position, Facing, -half), AiMath.Offset(Position, Facing, half));
        }
        /// <summary>Still pretending to be a thing: nothing on the screen or in the player's aim may give it away.</summary>
        public bool IsDisguised => State == AiState.Dormant && BehaviourState == "disguised";
        /// <summary>Seconds an exhibit takes from the first twitch to its first step (set by its behaviour).</summary>
        public double AwakenSeconds { get; set; }
        /// <summary>How far an exhibit has come to life: 0 on its stand, 1 on its feet, -1 when it is not (or no longer) one.</summary>
        public double AwakenProgress => !IsExhibit ? -1 : IsDisguised ? 0 : BehaviourState != "awaken" ? -1 : AwakenSeconds <= 0 ? 1 : Math.Min(1, TimeInState / AwakenSeconds);
        /// <summary>Removed from play.</summary>
        public bool IsDespawned => State == AiState.Despawned;
        /// <summary>Seconds since the encounter phase began (interval triggers).</summary>
        public double TimeInPhase => Director.Time - _phaseStartTime;

        /// <summary>Ground distance to the player.</summary>
        public double DistToPlayer => AiMath.Dist(Position, World.PlayerPosition);

        /// <summary>Life fraction 0..1.</summary>
        public double LifeFraction => Monster.Life.Max > 0 ? Monster.Life.Current / Monster.Life.Max : 0;

        // ================================================================== decoys, pushes, holds

        /// <summary>The ally (servitor, totem) this agent fights instead of the player, or null.</summary>
        public IEntity Decoy => _decoy?.Target;

        /// <summary>True while a taunt fixes the target.</summary>
        public bool IsTaunted => _tauntLeft > 0;

        /// <summary>Forces the target for some seconds: an ally, or the player when <paramref name="target"/> is null. Wakes the agent.</summary>
        public void Taunt(IEntity target, double seconds)
        {
            if (!Monster.IsAlive || seconds <= 0) return;
            _tauntLeft = seconds;
            SetDecoy(target);
            Engage();
        }

        /// <summary>Chooses an ally to fight (null = the player). Ignored while taunted.</summary>
        public void PreferTarget(IEntity target)
        {
            if (!IsTaunted) SetDecoy(target);
        }

        private void SetDecoy(IEntity target)
        {
            if (ReferenceEquals(target, Decoy)) return;
            _decoy = target == null ? null : new DecoyWorld(Director.World, target);
        }

        /// <summary>Frozen solid: no actions and no movement (MECHANICS 3).</summary>
        public bool IsFrozen => Monster.Conditions.IsActive(Combat.ActorConditionIds.Frozen);

        /// <summary>Cannot walk: scripted, or a root status (<c>rooted</c>).</summary>
        public bool IsHeld => Rooted || Monster.Stats.IsSet("rooted");

        /// <summary>Knockback or pull: moves the body by this vector over <see cref="PushSeconds"/>. Bosses are immune.</summary>
        public void AddPush(Position3 displacement)
        {
            if (Monster.Rarity == MonsterRarity.Boss || Monster.Invulnerable || AwakenProgress >= 0) return;
            _push = new Position3(_push.X + displacement.X, 0, _push.Z + displacement.Z);
            _pushLeft = PushSeconds;
        }

        /// <summary>The part of the push to apply in this step; whoever moves the body adds it to the position.</summary>
        public Position3 TakePush(double dt)
        {
            if (_pushLeft <= 0) return default;
            float f = (float)Math.Min(1, dt / _pushLeft);
            var step = new Position3(_push.X * f, 0, _push.Z * f);
            _push = new Position3(_push.X - step.X, 0, _push.Z - step.Z);
            _pushLeft -= dt;
            return step;
        }

        // ================================================================== tick

        /// <summary>Advances the agent by <paramref name="dt"/> seconds and fills <see cref="Intent"/>.</summary>
        public void Tick(double dt)
        {
            _ticking = true;
            try { TickCore(dt); }
            finally { _ticking = false; }
        }

        private void TickCore(double dt)
        {
            Intent.Clear();
            if (State == AiState.Despawned) { WriteIntentState(); return; }
            Behaviour.TickAlways(this, dt);
            if (!Monster.IsAlive)
            {
                if (!_deathHandled) HandleDeath();
                if (_attack != null) AdvanceAttack(dt);
                Behaviour.TickDead(this, dt);
                WriteIntentState();
                return;
            }

            TickTimers(dt);
            _modEffects.Tick(dt);
            if (IsPhantom)
            {
                PhantomTimeLeft -= dt;
                if (PhantomTimeLeft <= 0) { Despawn("phantom_lifetime"); WriteIntentState(); return; }
            }
            if (Engaged) TimeEngaged += dt;
            TimeInState += dt;
            _tauntLeft = Math.Max(0, _tauntLeft - dt);
            if (_decoy != null && !((IDamageable)_decoy.Target).IsAlive) { _decoy = null; _tauntLeft = 0; }

            if (State == AiState.Transition)
            {
                Behaviour.Tick(this, dt);
                WriteIntentState();
                return;
            }

            if (Monster.IsStaggered || _forcedStagger > 0)
            {
                if (State != AiState.Stagger)
                {
                    InterruptAttack();
                    SetState(AiState.Stagger, "stagger");
                    Behaviour.OnStaggered(this);
                }
                _forcedStagger = Math.Max(0, _forcedStagger - dt);
                WriteIntentState();
                return;
            }
            if (IsFrozen)
            {
                InterruptAttack();
                Intent.LockFacing = true;
                WriteIntentState();
                return;
            }
            if (State == AiState.Stagger) SetState(Engaged ? AiState.Chase : AiState.Idle, Engaged ? "chase" : "idle");

            if (_attack != null)
            {
                AdvanceAttack(dt);
                if (_hasActionMove) Move(_actionMoveTarget, _actionMoveSpeed, _actionLocomotion);
                Intent.FacePoint = _targetPoint;
                Intent.LockFacing = State != AiState.WindUp || (_attack != null && _attack.TelegraphOf(_step).Shape == TelegraphShape.Line);
                WriteIntentState();
                return;
            }

            if (Engaged && !Profile.AlwaysAware && LeashExceeded())
            {
                Disengage();
                SetState(AiState.Leash, "leash");
            }
            if (State == AiState.Leash)
            {
                TickLeash();
                WriteIntentState();
                return;
            }

            Behaviour.Tick(this, dt);
            WriteIntentState();
        }

        private void WriteIntentState()
        {
            Intent.State = State;
            Intent.Behaviour = BehaviourState;
            Intent.Visible = Visible && State != AiState.Despawned && State != AiState.Hidden;
            Intent.Invulnerable = Monster.Invulnerable;
            if (AwakenProgress >= 0) Intent.LockFacing = true;
            if (IsHeld) { Intent.HasMoveTarget = false; Intent.Locomotion = Locomotion.None; }
            if (!Intent.LockFacing && State != AiState.Dead && State != AiState.Hidden && World.PlayerAlive && _attack == null)
                Intent.FacePoint = World.PlayerPosition;
        }

        private void TickTimers(double dt)
        {
            for (int i = 0; i < _cooldown.Length; i++) if (_cooldown[i] > 0) _cooldown[i] = Math.Max(0, _cooldown[i] - dt);
            for (int i = _timedMods.Count - 1; i >= 0; i--)
            {
                TimedMod m = _timedMods[i];
                m.Left -= dt;
                if (m.Left <= 0)
                {
                    Monster.Stats.RemoveModifiersFromSource(m.Source);
                    Monster.SyncPools();
                    _timedMods.RemoveAt(i);
                }
                else _timedMods[i] = m;
            }
        }

        // ================================================================== state helpers

        /// <summary>Sets the state and behaviour name (emits <see cref="AiEventKind.StateChanged"/> on a change).</summary>
        public void SetState(AiState state, string behaviourName)
        {
            if (state != State)
            {
                AiState prev = State;
                State = state;
                TimeInState = 0;
                Emit(new AiEvent { Kind = AiEventKind.StateChanged, Value = (int)prev, Id = behaviourName });
            }
            else if (behaviourName != null && behaviourName != BehaviourState) TimeInState = 0;
            BehaviourState = behaviourName ?? BehaviourState;
        }

        /// <summary>Adds an event to this tick's intent (agent and time filled in).</summary>
        public void Emit(AiEvent e)
        {
            e.Agent = this;
            e.Time = Director.Time;
            if (e.Position.X == 0 && e.Position.Z == 0 && e.Position.Y == 0) e.Position = Position;
            Output(e);
        }

        // Output emitted during this agent's own tick goes to its intent; output caused from outside (another agent's
        // hook, a pack, a level call between ticks) goes to the director so it is not lost when the intent is cleared.
        private void Output(in AiEvent e)
        {
            if (_ticking) Intent.Events.Add(e);
            else Director.Outbox.Events.Add(e);
        }

        private void Output(in TelegraphRequest t)
        {
            if (_ticking) Intent.Telegraphs.Add(t);
            else Director.Outbox.Telegraphs.Add(t);
        }

        private void Output(in AttackRequest r)
        {
            if (_ticking) Intent.Attacks.Add(r);
            else Director.Outbox.Attacks.Add(r);
        }

        /// <summary>Requests movement this tick.</summary>
        public void Move(Position3 target, double speed, Locomotion locomotion)
        {
            if (IsHeld) return;
            Intent.HasMoveTarget = true;
            Intent.MoveTarget = target;
            Intent.MoveSpeed = speed * MoveSpeedMultiplier;
            Intent.Locomotion = locomotion;
        }

        /// <summary>Movement during the current attack (charge, leap), kept until the attack ends.</summary>
        public void SetActionMove(Position3 target, double speed, Locomotion locomotion)
        {
            _hasActionMove = true;
            _actionMoveTarget = target;
            _actionMoveSpeed = speed;
            _actionLocomotion = locomotion;
        }

        /// <summary>Movement-speed multiplier from stats (<c>movement_speed_pct</c>: Gaunt, Kindred, chill, dread).</summary>
        public double MoveSpeedMultiplier => Math.Max(0.1, 1 + Monster.Stats.Get("movement_speed_pct") / 100.0);

        /// <summary>Teleports (emits <see cref="AiEventKind.Teleported"/>; the adapter warps the NavMeshAgent).</summary>
        public void Teleport(Position3 destination)
        {
            Monster.SetPosition(destination);
            Emit(new AiEvent { Kind = AiEventKind.Teleported, Position = destination });
        }

        /// <summary>Removes the agent from play (phantom timeout, fade, split, wash-out).</summary>
        public void Despawn(string reason)
        {
            if (State == AiState.Despawned) return;
            InterruptAttack();
            State = AiState.Despawned;
            BehaviourState = "despawned";
            Emit(new AiEvent { Kind = AiEventKind.Despawned, Id = reason });
        }

        /// <summary>Holds the AI in stagger for at least <paramref name="seconds"/> (diver override, lamp beam) and staggers the monster.</summary>
        public void ForceStagger(double seconds)
        {
            if (!Monster.IsAlive) return;
            if (!Monster.IsStaggered) Monster.Stagger();
            _forcedStagger = Math.Max(_forcedStagger, seconds);
        }

        /// <summary>Sets the encounter phase (resets interval-trigger timers).</summary>
        public void SetPhase(string phaseId)
        {
            PhaseId = phaseId;
            _phaseStartTime = Director.Time;
            for (int i = 0; i < _lastUse.Length; i++) _lastUse[i] = double.NegativeInfinity;
        }

        /// <summary>Enters or leaves a scripted transition (invulnerable, no actions).</summary>
        public void SetTransition(bool on, string name)
        {
            if (on)
            {
                InterruptAttack();
                Monster.Invulnerable = true;
                SetState(AiState.Transition, name);
            }
            else
            {
                Monster.Invulnerable = false;
                SetState(Engaged ? AiState.Chase : AiState.Idle, Engaged ? "chase" : "idle");
            }
        }

        /// <summary>Adds a stat modifier for <paramref name="seconds"/> (source must be unique per effect).</summary>
        public void AddTimedModifier(StatModifier modifier, double seconds)
        {
            Monster.Stats.RemoveModifiersFromSource(modifier.Source);
            Monster.Stats.AddModifier(modifier);
            Monster.SyncPools();
            for (int i = _timedMods.Count - 1; i >= 0; i--) if (_timedMods[i].Source == modifier.Source) _timedMods.RemoveAt(i);
            _timedMods.Add(new TimedMod { Source = modifier.Source, Left = seconds });
        }

        /// <summary>Removes a timed modifier early.</summary>
        public void RemoveTimedModifier(string source)
        {
            Monster.Stats.RemoveModifiersFromSource(source);
            Monster.SyncPools();
            for (int i = _timedMods.Count - 1; i >= 0; i--) if (_timedMods[i].Source == source) _timedMods.RemoveAt(i);
        }

        // ================================================================== perception and aggro

        /// <summary>True when the player is within the aggro radius and visible (or the agent is always aware).</summary>
        public bool CanPerceivePlayer()
        {
            if (!World.PlayerAlive) return false;
            if (Profile.AlwaysAware) return true;
            double d = DistToPlayer;
            return d <= Profile.AggroRadius && World.HasLineOfSight(Position, World.PlayerPosition);
        }

        /// <summary>Aggroes: Alert state (alert_s), calls packmates within <c>call_radius_m</c>, notifies the pack.</summary>
        public void Engage()
        {
            if (Engaged || !Monster.IsAlive) return;
            Engaged = true;
            TimeEngaged = 0;
            double alert = AiProfile.Or(Profile.Ai.AlertS, 0);
            SetState(alert > 0 ? AiState.Alert : AiState.Chase, alert > 0 ? "alert" : "chase");
            double call = AiProfile.Or(Profile.Ai.CallRadiusM, 0);
            Emit(new AiEvent { Kind = AiEventKind.Alerted, Value = call });
            Behaviour.OnEngaged(this);
            Pack?.OnMemberEngaged(this, call);
        }

        /// <summary>Drops aggro.</summary>
        public void Disengage()
        {
            Engaged = false;
            TimeEngaged = 0;
        }

        /// <summary>The player hit this monster (from <see cref="AiDirector.NotifyMonsterHit"/>).</summary>
        internal void OnHitByPlayer()
        {
            if (!Monster.IsAlive) return;
            Behaviour.OnDamaged(this);
            Pack?.OnMemberHit(this);
            if (!Engaged && State != AiState.Dormant && State != AiState.Hidden) Engage();
        }

        private bool LeashExceeded() => !double.IsInfinity(Profile.Leash) && AiMath.Dist(Position, Home) > Profile.Leash;

        private void TickLeash()
        {
            if (AiMath.Dist(Position, Home) <= 1.0)
            {
                Monster.ResetForPlayerRespawn();
                SetState(AiState.Idle, "idle");
                return;
            }
            Move(Home, Profile.ChaseSpeed, Locomotion.Run);
        }

        // ================================================================== attack selection

        /// <summary>Seconds of cooldown left on an attack.</summary>
        public double CooldownLeft(AiAttack a) => a.Index >= 0 ? _cooldown[a.Index] : 0;

        /// <summary>Puts an attack on cooldown.</summary>
        public void SetCooldown(AiAttack a, double seconds)
        {
            if (a.Index >= 0) _cooldown[a.Index] = Math.Max(_cooldown[a.Index], seconds);
        }

        /// <summary>True when the attack is permitted right now: filter, phase, cooldown, zone gate, and the behaviour's veto.</summary>
        public bool IsAvailable(AiAttack a)
        {
            if (_attackFilter != null && !_attackFilter.Contains(a.Id)) return false;
            if (a.Phase != null && a.Phase != PhaseId) return false;
            if (a.Index >= 0 && _cooldown[a.Index] > 0) return false;
            if (a.MinZoneOrder >= 0 && !(a.RareAnywhere && Monster.Rarity >= MonsterRarity.Rare))
            {
                int zone = Director.ZoneOrder;
                if (zone < a.MinZoneOrder) return false;
            }
            return true;
        }

        /// <summary>
        /// Starts any forced attack whose trigger fired (hp thresholds, life-below, intervals, after-N-attacks).
        /// Returns true if one started.
        /// </summary>
        public bool TryForcedAttack()
        {
            double lifePct = LifeFraction * 100.0;
            foreach (AiAttack a in Profile.Attacks)
            {
                if (!IsAvailable(a)) continue;
                switch (a.Trigger)
                {
                    case AttackTrigger.HpThreshold:
                        foreach (double v in a.TriggerValues)
                        {
                            string key = a.Id + "@" + v;
                            if (lifePct <= v + 1e-9 && !_firedOnce.Contains(key))
                            {
                                _firedOnce.Add(key);
                                LastThresholdValue = v;
                                StartAttack(a, World.PlayerPosition);
                                return true;
                            }
                        }
                        break;
                    case AttackTrigger.LifeBelowPct:
                        if (a.TriggerValues.Length > 0 && lifePct < a.TriggerValues[0] && !(a.Once && _firedOnce.Contains(a.Id)) && Behaviour.AllowAttack(this, a, DistToPlayer))
                        {
                            _firedOnce.Add(a.Id);
                            StartAttack(a, World.PlayerPosition);
                            return true;
                        }
                        break;
                    case AttackTrigger.Interval:
                        if (a.TriggerValues.Length > 0)
                        {
                            double interval = Behaviour.IntervalOf(this, a);
                            double since = Director.Time - Math.Max(_lastUse[a.Index], _phaseStartTime);
                            if (since >= interval && Behaviour.AllowAttack(this, a, DistToPlayer))
                            {
                                StartAttack(a, World.PlayerPosition);
                                return true;
                            }
                        }
                        break;
                    case AttackTrigger.AfterAttacks:
                        if (a.TriggerValues.Length > 0 && AttacksDone >= a.TriggerValues[0] && Behaviour.AllowAttack(this, a, DistToPlayer))
                        {
                            StartAttack(a, Position);
                            return true;
                        }
                        break;
                }
            }
            return false;
        }

        /// <summary>The hp-threshold value that started the current/last forced attack.</summary>
        public double LastThresholdValue { get; private set; }

        /// <summary>Marks a once-only key as used (behaviour-level one-shots).</summary>
        public bool TryUseOnce(string key)
        {
            if (_firedOnce.Contains(key)) return false;
            _firedOnce.Add(key);
            return true;
        }

        /// <summary>
        /// Weighted pick among available attacks with a selectable trigger (default, charge, target_disabled,
        /// lights_nearby, teleport and behaviour-allowed others) whose range band contains the player distance.
        /// Returns null when none fits.
        /// </summary>
        public AiAttack SelectAttack()
        {
            if (!World.PlayerAlive) return null;
            double dist = DistToPlayer;
            double total = 0;
            int count = 0;
            Span4 picks = default;
            foreach (AiAttack a in Profile.Attacks)
            {
                if (!IsSelectable(a, dist)) continue;
                double w = a.Weight * Behaviour.ScoreAttack(this, a, dist);
                if (w <= 0) continue;
                picks.Set(count++, a.Index, w);
                total += w;
                if (count >= Span4.Capacity) break;
            }
            if (count == 0) return null;
            double r = Rng.NextDouble() * total;
            for (int i = 0; i < count; i++)
            {
                r -= picks.Weight(i);
                if (r <= 0 || i == count - 1) return Profile.Attacks[picks.Index(i)];
            }
            return null;
        }

        private bool IsSelectable(AiAttack a, double dist)
        {
            if (!IsAvailable(a)) return false;
            switch (a.Trigger)
            {
                case AttackTrigger.Default:
                case AttackTrigger.Charge:
                case AttackTrigger.Teleport:
                case AttackTrigger.TargetDisabled:
                case AttackTrigger.LightsNearby:
                case AttackTrigger.Swarm:
                case AttackTrigger.SupportBuff:
                case AttackTrigger.SupportWard:
                    break;
                default:
                    return false;
            }
            if (a.Trigger != AttackTrigger.LightsNearby && (dist > a.Range + 0.25 || dist < a.MinRange)) return false;
            if (a.Trigger == AttackTrigger.TargetDisabled && !World.PlayerDisabled) return false;
            if (a.Trigger == AttackTrigger.LightsNearby && World.CountLights(Position, a.TriggerValues.Length > 0 ? a.TriggerValues[0] : a.Range) == 0) return false;
            if (a.Trigger == AttackTrigger.Charge && !World.HasPath(Position, World.PlayerPosition)) return false;
            if (a.Range > 3.0 && a.IsDamaging && !a.TelegraphOf(0).Unblockable && !World.HasLineOfSight(Position, World.PlayerPosition)) return false;
            return Behaviour.AllowAttack(this, a, dist);
        }

        // ================================================================== attack pipeline

        /// <summary>Starts an attack aimed at <paramref name="targetPoint"/> (the player's position for most).</summary>
        public void StartAttack(AiAttack attack, Position3 targetPoint) => StartAttack(attack, targetPoint, -1);

        private void StartAttack(AiAttack attack, Position3 targetPoint, double windupOverride)
        {
            if (attack == null) throw new ArgumentNullException(nameof(attack));
            if (_attack != null) InterruptAttack();
            _attack = attack;
            _seq = Director.NextSequence();
            _step = 0;
            _actionTime = 0;
            _stepStart = 0;
            _stepsDone = false;
            _recoveryLeft = 0;
            _hasActionMove = false;
            _windupOverride = windupOverride;
            _targetPoint = targetPoint;
            _attackDir = AiMath.Dir(Position, targetPoint);
            _pending.Clear();
            if (attack.Index >= 0) _lastUse[attack.Index] = Director.Time;
            if (State != AiState.Dead) SetState(AiState.WindUp, attack.Id);
            Behaviour.OnAttackStarted(this, attack);
            BeginStep();
        }

        /// <summary>Starts an attack as a death effect (the agent stays Dead).</summary>
        public void StartDeathAttack(AiAttack attack)
        {
            _deathAction = true;
            StartAttack(attack, Position);
        }

        /// <summary>Scaled wind-up for a step: <c>× rarity windup_mult ÷ (1 + attack speed)</c>, floored at 0.35 s for decals.</summary>
        public double ScaledWindup(AiAttack a, int step)
        {
            double raw = _windupOverride >= 0 && step == 0 ? _windupOverride : a.Windups[Math.Min(step, a.Windups.Length - 1)];
            double speed = Monster.Stats.Get("attack_speed_pct") + AttackSpeedBonusPct;
            double rarityMult = Director.Db.MonsterRarities.Get(Monster.Rarity.ToId()).WindupMult;
            double scaled = raw * rarityMult / Math.Max(0.2, 1 + speed / 100.0);
            if (a.TelegraphOf(step).IsDecal && raw >= AiDirector.MinDecalWindup - 1e-9) scaled = Math.Max(AiDirector.MinDecalWindup, scaled);
            return scaled;
        }

        private void BeginStep()
        {
            AiAttack a = _attack;
            AiTelegraphSpec spec = a.TelegraphOf(_step);
            _stepFill = ScaledWindup(a, _step) + (_step == a.Windups.Length - 1 ? a.Channel : 0);
            _stepStart = _actionTime;
            int count = spec.Count;
            if (spec.Shape == TelegraphShape.Cone || spec.Shape == TelegraphShape.Tell || spec.Shape == TelegraphShape.None) count = 1;
            for (int i = 0; i < count; i++)
            {
                double delay = i * spec.Interval;
                var p = new Pending { At = _actionTime + delay, IsTelegraph = true, Step = _step, Decal = i, Delay = 0, Fill = _stepFill };
                if (delay <= 1e-9) EmitTelegraph(ref p, count);
                else _pending.Add(p);
            }
        }

        private void EmitTelegraph(ref Pending p, int count)
        {
            AiAttack a = _attack;
            AiTelegraphSpec spec = a.TelegraphOf(p.Step);
            AttackShape area = BuildArea(spec, p.Decal, count);
            if (p.Decal == 0) _lastArea = area;
            if (spec.Shape != TelegraphShape.None)
            {
                Output(new TelegraphRequest
                {
                    Sequence = _seq, Step = p.Step, Decal = p.Decal, Agent = this, AttackId = a.Id, Area = area,
                    Colour = Behaviour.ColourOf(this, a), Delay = 0, Duration = p.Fill, Travel = spec.Travel,
                    Grab = spec.Grab, Unblockable = spec.Unblockable, Phantom = IsPhantom, Time = Director.Time,
                });
            }
            _pending.Add(new Pending { At = p.At + p.Fill, IsTelegraph = false, Step = p.Step, Decal = p.Decal, HitIndex = p.Step, Area = area });
        }

        /// <summary>Builds decal geometry from a spec at the current moment.</summary>
        public AttackShape BuildArea(AiTelegraphSpec spec, int decal, int count)
        {
            Position3 player = World.PlayerPosition;
            Position3 origin = Position;
            Position3 dir = _attackDir;
            switch (spec.Anchor)
            {
                case TelegraphAnchor.Target:
                case TelegraphAnchor.Landing:
                    origin = player;
                    if (count > 1 && spec.Interval <= 0 && decal > 0)
                    {
                        double ang = 360.0 * (decal - 1) / Math.Max(1, count - 1) + Rng.Range(-15, 15);
                        origin = AiMath.Offset(player, AiMath.Rotate(new Position3(0, 0, 1), ang), Math.Max(2.0, spec.Radius * 2.0));
                    }
                    else if (spec.Interval > 0 && decal > 0 && count > 4)
                    {
                        double ang = Rng.Range(0, 360);
                        origin = AiMath.Offset(player, AiMath.Rotate(new Position3(0, 0, 1), ang), Rng.Range(0, Math.Max(0.1, spec.Radius * 3)));
                    }
                    dir = AiMath.Dir(Position, origin);
                    break;
                case TelegraphAnchor.BehindTarget:
                    origin = AiMath.Offset(player, World.PlayerForward, -1.5);
                    dir = World.PlayerForward;
                    break;
                case TelegraphAnchor.Ahead:
                    origin = AiMath.Offset(Position, _attackDir, spec.Spacing * (decal + 1) + 1.5);
                    break;
                case TelegraphAnchor.Arena:
                    origin = Behaviour.ArenaCenter(this);
                    dir = AiMath.Dir(origin, player);
                    break;
                case TelegraphAnchor.Ally:
                    origin = Behaviour.AllyTarget(this, out _) ?? Position;
                    break;
            }
            var area = new AttackShape
            {
                Shape = spec.Shape, Anchor = spec.Anchor, Origin = origin, Direction = dir, Radius = spec.Radius,
                AngleDeg = spec.AngleDeg, Length = spec.Length, Width = spec.Width, Thickness = spec.Thickness,
                InnerRadius = spec.InnerRadius, SweepDeg = spec.SweepDeg, Closing = spec.Closing,
            };
            if (spec.Shape == TelegraphShape.Line && count > 1)
            {
                if (spec.Spacing > 0)
                {
                    double offset = (decal - (count - 1) / 2.0) * spec.Spacing;
                    area.Origin = AiMath.Offset(AiMath.Offset(origin, AiMath.Perp(dir), offset), dir, spec.Anchor == TelegraphAnchor.Arena ? -spec.Length / 2 : 0);
                }
                else area.Direction = AiMath.Rotate(dir, 360.0 * decal / count + Behaviour.RotationOffset(this));
            }
            if (spec.Shape == TelegraphShape.Tell && _attack != null)
            {
                // Body tells resolve as the attack's reach; projectile tells as a 1 m line toward the target.
                if (_attack.IsProjectile) { area.Length = _attack.Range; area.Width = 1.0; }
                else area.Radius = _attack.Range + 0.5;
            }
            Behaviour.AdjustArea(this, spec, decal, ref area);
            return area;
        }

        private void AdvanceAttack(double dt)
        {
            _actionTime += dt;
            AiAttack a = _attack;
            // Fire pending telegraphs and hits that are due.
            for (int guard = 0; guard < 64; guard++)
            {
                int idx = -1;
                double best = double.MaxValue;
                for (int i = 0; i < _pending.Count; i++)
                    if (_pending[i].At <= _actionTime + 1e-9 && _pending[i].At < best) { best = _pending[i].At; idx = i; }
                if (idx < 0) break;
                Pending p = _pending[idx];
                _pending.RemoveAt(idx);
                if (p.IsTelegraph)
                {
                    AiTelegraphSpec spec = a.TelegraphOf(p.Step);
                    EmitTelegraph(ref p, spec.Count);
                }
                else FireHit(p);
                if (_attack != a) return; // finished or interrupted by a hook
            }

            if (!_stepsDone)
            {
                double stepEnd = _stepStart + _stepFill;
                bool inChannel = a.Channel > 0 && _step == a.Windups.Length - 1 && _actionTime >= _stepStart + _stepFill - a.Channel;
                if (State != AiState.Dead && (State == AiState.WindUp || State == AiState.Channel))
                    SetState(inChannel ? AiState.Channel : AiState.WindUp, a.Id);
                if (_actionTime + 1e-9 >= stepEnd)
                {
                    if (_step < a.Windups.Length - 1)
                    {
                        _step++;
                        BeginStep();
                    }
                    else
                    {
                        _stepsDone = true;
                        for (int i = 1; i <= a.ExtraHits; i++)
                            _pending.Add(new Pending { At = stepEnd + i * a.HitInterval, Step = _step, Decal = 0, HitIndex = i, Area = _lastArea });
                        if (State != AiState.Dead) SetState(AiState.Active, a.Id);
                    }
                }
                return;
            }

            if (_pending.Count > 0 || (_hasActionMove && !ActionMoveArrived())) return;
            if (_recoveryTotal <= 0 && _recoveryLeft <= 0)
            {
                if (a.FollowUpId != null && State != AiState.Dead)
                {
                    AiAttack follow = Profile.FindAttack(a.FollowUpId);
                    if (follow != null)
                    {
                        FinishAttack(false, false);
                        StartAttack(follow, World.PlayerPosition, a.FollowUpWindup);
                        return;
                    }
                }
                _recoveryTotal = Math.Max(1e-6, a.Recovery / Math.Max(0.2, 1 + (Monster.Stats.Get("attack_speed_pct") + AttackSpeedBonusPct) / 100.0));
                _recoveryLeft = _recoveryTotal;
                if (State != AiState.Dead) SetState(AiState.Recovery, Behaviour.RecoveryName(this, a));
                _hasActionMove = false;
            }
            _recoveryLeft -= dt;
            if (_recoveryLeft <= 0) FinishAttack(false, true);
        }

        private bool ActionMoveArrived() => AiMath.Dist(Position, _actionMoveTarget) <= 0.3;

        private void FireHit(Pending p)
        {
            AiAttack a = _attack;
            AttackShape area = p.Area;
            if (p.HitIndex > 0 && a.ExtraHits > 0 && area.SweepDeg > 0)
                area.Direction = AiMath.Rotate(area.Direction, area.SweepDeg * p.HitIndex / a.ExtraHits * Behaviour.SweepSign(this));
            if (p.Decal == 0 && p.HitIndex == p.Step) Behaviour.OnStepResolved(this, a, p.Step, area);
            if (_attack != a) return;
            if (p.HitIndex == p.Step && a.Def.LeavesHazard != null) EmitHazard(a, area);
            if (!a.IsDamaging) return;
            AiTelegraphSpec spec = a.TelegraphOf(p.Step);
            var req = new AttackRequest
            {
                Sequence = _seq, Step = p.Step, Decal = p.Decal, HitIndex = Math.Max(p.HitIndex, p.Step), Agent = this, Attack = a.Def, Area = area,
                ImpactDelay = a.IsProjectile ? spec.Travel : 0, ProjectileCount = 1, Grab = spec.Grab, Unblockable = spec.Unblockable,
                SanityOnly = IsPhantom || Monster.IsHallucination, SanityLossOnHit = IsPhantom ? 0 : a.SanityLossOnHit, DamageScale = 1.0,
                Time = Director.Time,
            };
            Behaviour.ModifyHit(this, ref req);
            if (Behaviour.KeepHit(this, ref req)) Output(req);
        }

        private void EmitHazard(AiAttack a, in AttackShape area)
        {
            EnemyAttackLeavesHazard h = a.Def.LeavesHazard;
            Position3 at = area.Shape == TelegraphShape.Line ? AiMath.Offset(area.Origin, area.Direction, area.Length / 2) : area.Origin;
            Emit(new AiEvent
            {
                Kind = AiEventKind.Hazard, Id = h.Id, Position = at, Value = area.Shape == TelegraphShape.Line ? area.Length / 2 : h.RadiusM,
                Duration = Behaviour.HazardDuration(this, a, h.DurationS), Text = a.Id, SlowPct = -(h.MovementSpeedPct ?? 0),
                Direction = area.Direction, HalfWidth = area.Shape == TelegraphShape.Line ? area.Width / 2 : 0,
            });
        }

        /// <summary>
        /// Emits a hit outside the attack pipeline (contact damage, arena effects such as the lamp beam), with an
        /// optional telegraph emitted now (fill 0). <paramref name="sequence"/> 0 = a new sequence. Hits without their own
        /// telegraph carry <c>HitIndex</c> 1 (a continuation of an earlier telegraph of the same sequence).
        /// </summary>
        public int EmitDirectHit(AiAttack attack, in AttackShape area, double damageScale, double sanityLoss, bool withTelegraph, int sequence = 0)
        {
            int seq = sequence > 0 ? sequence : Director.NextSequence();
            if (withTelegraph)
                Output(new TelegraphRequest
                {
                    Sequence = seq, Agent = this, AttackId = attack.Id, Area = area, Colour = attack.Colour, Duration = 0,
                    Phantom = IsPhantom, Time = Director.Time, Unblockable = attack.TelegraphOf(0).Unblockable,
                });
            var req = new AttackRequest
            {
                Sequence = seq, HitIndex = withTelegraph ? 0 : 1, Agent = this, Attack = attack.Def, Area = area, ProjectileCount = 1, DamageScale = damageScale,
                SanityOnly = IsPhantom || Monster.IsHallucination, SanityLossOnHit = IsPhantom ? 0 : sanityLoss,
                Unblockable = attack.TelegraphOf(0).Unblockable, Time = Director.Time,
            };
            Behaviour.ModifyHit(this, ref req);
            if (Behaviour.KeepHit(this, ref req)) Output(req);
            return seq;
        }

        /// <summary>Emits a telegraph outside the attack pipeline (arena warnings); returns its sequence.</summary>
        public int EmitTelegraph(string attackId, in AttackShape area, TelegraphColour colour, double duration, bool unblockable)
        {
            int seq = Director.NextSequence();
            Output(new TelegraphRequest
            {
                Sequence = seq, Agent = this, AttackId = attackId, Area = area, Colour = colour, Duration = duration,
                Unblockable = unblockable, Phantom = IsPhantom, Time = Director.Time,
            });
            return seq;
        }

        private void FinishAttack(bool interrupted, bool applyCooldown)
        {
            AiAttack a = _attack;
            if (a == null) return;
            _attack = null;
            _pending.Clear();
            _hasActionMove = false;
            _recoveryLeft = 0;
            _recoveryTotal = 0;
            _windupOverride = -1;
            if (applyCooldown || interrupted) SetCooldown(a, a.Cooldown);
            if (!interrupted) AttacksDone++;
            bool death = _deathAction;
            _deathAction = false;
            Behaviour.OnAttackFinished(this, a, interrupted);
            if (!death && State != AiState.Dead && State != AiState.Despawned && _attack == null && (State == AiState.WindUp || State == AiState.Channel || State == AiState.Active || State == AiState.Recovery))
                SetState(Engaged ? AiState.Chase : AiState.Idle, Engaged ? "chase" : "idle");
        }

        /// <summary>Cancels the attack in progress (stagger, transition): pending telegraphs and hits are dropped.</summary>
        public void InterruptAttack()
        {
            if (_attack == null) return;
            if (_deathAction) return;
            Emit(new AiEvent { Kind = AiEventKind.TelegraphCancelled, Id = _attack.Id, Value = _seq });
            FinishAttack(true, false);
        }

        /// <summary>Ends the attack early without interrupting (e.g. a charge that hit a wall).</summary>
        public void EndAttackNow() => FinishAttack(false, true);

        // ================================================================== death

        private void HandleDeath()
        {
            _deathHandled = true;
            InterruptAttack();
            BehaviourStateAtDeath = BehaviourState;
            SetState(AiState.Dead, "dead");
            Rooted = true;
            Behaviour.OnDeath(this);
            _modEffects.OnDeath();
            Pack?.OnMemberDied(this);
            foreach (AiAttack a in Profile.Attacks)
                if (a.Trigger == AttackTrigger.OnDeath && _attack == null && !IsPhantom) { StartDeathAttack(a); break; }
        }

        // ================================================================== helpers for behaviours

        /// <summary>Default engaged loop: forced triggers, then a selected attack, else chase to <paramref name="desiredRange"/>.</summary>
        public void ChaseAndAttack(double desiredRange, string chaseName = "chase")
        {
            if (TryForcedAttack()) return;
            AiAttack a = SelectAttack();
            if (a != null) { StartAttack(a, World.PlayerPosition); return; }
            double d = DistToPlayer;
            if (d > desiredRange)
            {
                SetState(AiState.Chase, chaseName);
                Move(World.PlayerPosition, Profile.ChaseSpeed, Locomotion.Run);
            }
            else SetState(AiState.Chase, chaseName);
        }

        /// <summary>Shortest range among available default attacks (how close a melee agent wants to be).</summary>
        public double MeleeReach()
        {
            double best = double.MaxValue;
            foreach (AiAttack a in Profile.Attacks)
                if (a.Trigger == AttackTrigger.Default && a.IsDamaging && (a.Phase == null || a.Phase == PhaseId) && a.Range < best) best = a.Range;
            return best == double.MaxValue ? 2.0 : Math.Max(0.5, best * 0.85);
        }

        /// <summary>Idle loop: wake on perception (Alert), otherwise wander around home now and then.</summary>
        public void IdleOrPatrol(double dt)
        {
            if (CanPerceivePlayer()) { Engage(); return; }
            if (State == AiState.Patrol)
            {
                if (AiMath.Dist(Position, _actionMoveTarget) < 0.5 || TimeInState > (Pack?.Roam != null ? 12 : 6)) SetState(AiState.Idle, "idle");
                else Move(_actionMoveTarget, Profile.WalkSpeed, Locomotion.Walk);
                return;
            }
            if (State != AiState.Idle) SetState(AiState.Idle, "idle");
            if (TimeInState > (Pack?.Roam != null ? 1 : 3) && Rng.ChancePct(dt * (Pack?.Roam != null ? 60 : 20)))
            {
                _actionMoveTarget = AiMath.Offset(Home, AiMath.Rotate(new Position3(0, 0, 1), Rng.Range(0, 360)), Rng.Range(1, 4));
                SetState(AiState.Patrol, "wander");
            }
        }

        /// <summary>Alert countdown; returns true once the alert is over (the caller then engages normally).</summary>
        public bool AlertDone()
        {
            if (State != AiState.Alert) return true;
            if (TimeInState >= AiProfile.Or(Profile.Ai.AlertS, 0)) { SetState(AiState.Chase, "chase"); return true; }
            return false;
        }

        /// <summary>Heals a fraction of max life (emits <see cref="AiEventKind.Healed"/>).</summary>
        public double HealPct(double pct, string reason)
        {
            double healed = Monster.HealLife(Monster.Life.Max * pct / 100.0);
            if (healed > 0) Emit(new AiEvent { Kind = AiEventKind.Healed, Value = healed, Id = reason });
            return healed;
        }

        /// <summary>Lets the agent wake from a dormant/hidden start (pack alert).</summary>
        internal void ForceAlert()
        {
            if (Engaged || !Monster.IsAlive) return;
            Behaviour.OnPackAlert(this);
        }

        // Up to 8 weighted picks without allocation.
        private struct Span4
        {
            public const int Capacity = 8;
            private int _i0, _i1, _i2, _i3, _i4, _i5, _i6, _i7;
            private double _w0, _w1, _w2, _w3, _w4, _w5, _w6, _w7;

            public void Set(int slot, int index, double weight)
            {
                switch (slot)
                {
                    case 0: _i0 = index; _w0 = weight; break;
                    case 1: _i1 = index; _w1 = weight; break;
                    case 2: _i2 = index; _w2 = weight; break;
                    case 3: _i3 = index; _w3 = weight; break;
                    case 4: _i4 = index; _w4 = weight; break;
                    case 5: _i5 = index; _w5 = weight; break;
                    case 6: _i6 = index; _w6 = weight; break;
                    default: _i7 = index; _w7 = weight; break;
                }
            }

            public int Index(int slot) => slot switch { 0 => _i0, 1 => _i1, 2 => _i2, 3 => _i3, 4 => _i4, 5 => _i5, 6 => _i6, _ => _i7 };
            public double Weight(int slot) => slot switch { 0 => _w0, 1 => _w1, 2 => _w2, 3 => _w3, 4 => _w4, 5 => _w5, 6 => _w6, _ => _w7 };
        }

        /// <inheritdoc/>
        public override string ToString() => "AiAgent(" + Id + " " + Profile.Enemy.Id + " " + State + "/" + BehaviourState + ")";
    }
}

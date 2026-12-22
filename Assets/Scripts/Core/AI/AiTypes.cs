using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.AI
{
    /// <summary>Coarse AI state of an <see cref="AiAgent"/> (drives animation layers in Unity).</summary>
    public enum AiState
    {
        /// <summary>Standing at its post (idle animation).</summary>
        Idle,
        /// <summary>Lying dormant / kneeling / grazing / disguised: wakes on a trigger.</summary>
        Dormant,
        /// <summary>Not visible (inside a wall, a crack or a corner).</summary>
        Hidden,
        /// <summary>Wandering around its home point.</summary>
        Patrol,
        /// <summary>Just noticed the player (head snap, shout); calls packmates.</summary>
        Alert,
        /// <summary>Moving toward the player.</summary>
        Chase,
        /// <summary>Moving to a better position (cover, side-step, orbit).</summary>
        Reposition,
        /// <summary>Backing away from the player (ranged).</summary>
        Kite,
        /// <summary>Running away (low life, scatter).</summary>
        Flee,
        /// <summary>Attack wind-up: the telegraph is filling.</summary>
        WindUp,
        /// <summary>Channelling (interruptible by stagger).</summary>
        Channel,
        /// <summary>Attack active (hits landing, charge/leap travelling).</summary>
        Active,
        /// <summary>Attack recovery (punish window).</summary>
        Recovery,
        /// <summary>Staggered: actions interrupted.</summary>
        Stagger,
        /// <summary>Self-stunned (charger hit a wall).</summary>
        Stunned,
        /// <summary>Scripted invulnerable phase transition.</summary>
        Transition,
        /// <summary>Returning home after leashing.</summary>
        Leash,
        /// <summary>Dead (corpse; on-death effects may still be pending).</summary>
        Dead,
        /// <summary>Removed (phantom timed out, Unseen faded, split, washed out). Destroy the view.</summary>
        Despawned,
    }

    /// <summary>Telegraph decal shape (<c>enemies.json attacks[].telegraphs[].shape</c>).</summary>
    public enum TelegraphShape
    {
        /// <summary>Cone of <c>Radius</c> and <c>AngleDeg</c> from the origin toward the direction.</summary>
        Cone,
        /// <summary>Circle of <c>Radius</c> at the origin.</summary>
        Circle,
        /// <summary>Rectangle <c>Length</c> × <c>Width</c> from the origin along the direction.</summary>
        Line,
        /// <summary>Ring of <c>Thickness</c> expanding to (or closing from) <c>Radius</c>.</summary>
        Ring,
        /// <summary>Full-width band <c>Thickness</c> thick crossing <c>Length</c> metres of arena.</summary>
        Band,
        /// <summary>Everything within <c>Radius</c> except the annulus <c>InnerRadius</c>..<c>InnerRadius+Thickness</c>.</summary>
        SafeRing,
        /// <summary>Body/animation tell only (no ground decal).</summary>
        Tell,
        /// <summary>No telegraph (non-damaging utility).</summary>
        None,
    }

    /// <summary>Where a telegraph is drawn (<c>telegraphs[].anchor</c>).</summary>
    public enum TelegraphAnchor
    {
        /// <summary>From the monster toward its target.</summary>
        Self,
        /// <summary>At the player's position when the decal appears.</summary>
        Target,
        /// <summary>At a landing point (leaps).</summary>
        Landing,
        /// <summary>Behind the player.</summary>
        BehindTarget,
        /// <summary>From the wall anchor it bursts from.</summary>
        Wall,
        /// <summary>From the corner it emerges from.</summary>
        Corner,
        /// <summary>On its corpse.</summary>
        Corpse,
        /// <summary>Arena-relative (placed by the encounter from the arena centre).</summary>
        Arena,
        /// <summary>On an ally.</summary>
        Ally,
        /// <summary>In a line ahead of the monster.</summary>
        Ahead,
    }

    /// <summary>Telegraph colour palette = damage type (ENEMIES.md 1).</summary>
    public enum TelegraphColour
    {
        /// <summary>Amber.</summary>
        Physical,
        /// <summary>Ember orange.</summary>
        Fire,
        /// <summary>Brine cyan.</summary>
        Cold,
        /// <summary>White-violet.</summary>
        Lightning,
        /// <summary>The Hue shader.</summary>
        Eldritch,
    }

    /// <summary>When the AI may use an attack (<c>attacks[].use.trigger</c>).</summary>
    public enum AttackTrigger
    {
        /// <summary>Whenever ready and in range.</summary>
        Default,
        /// <summary>Opening move from hiding (wall burst, corner lunge).</summary>
        Opener,
        /// <summary>On death (ash burst).</summary>
        OnDeath,
        /// <summary>At life % marks (once each).</summary>
        HpThreshold,
        /// <summary>Every N seconds of the phase.</summary>
        Interval,
        /// <summary>Below a life % (usually once).</summary>
        LifeBelowPct,
        /// <summary>After N other attacks.</summary>
        AfterAttacks,
        /// <summary>When N swarm members touch the player.</summary>
        Swarm,
        /// <summary>Only on a knocked-down/rooted/held player.</summary>
        TargetDisabled,
        /// <summary>Buff allies when N are engaged.</summary>
        SupportBuff,
        /// <summary>Ward an ally below a life %.</summary>
        SupportWard,
        /// <summary>When player-lit lights are within N metres.</summary>
        LightsNearby,
        /// <summary>Continuous contact damage (ticks every hit interval while overlapping).</summary>
        Continuous,
        /// <summary>Teleport (no damage).</summary>
        Teleport,
        /// <summary>Charge: needs a clear straight path.</summary>
        Charge,
    }

    /// <summary>How the Unity layer should move the agent this frame.</summary>
    public enum Locomotion
    {
        /// <summary>Stand still.</summary>
        None,
        /// <summary>Walk speed.</summary>
        Walk,
        /// <summary>Chase/run speed.</summary>
        Run,
        /// <summary>Backpedal / strafe while facing the player.</summary>
        Strafe,
        /// <summary>Charge in a straight line (no steering).</summary>
        Charge,
        /// <summary>Leap to the move target (ballistic).</summary>
        Leap,
        /// <summary>Drift through walls straight at the target.</summary>
        Drift,
    }

    /// <summary>Kinds of <see cref="AiEvent"/>.</summary>
    public enum AiEventKind
    {
        /// <summary>The agent changed <see cref="AiState"/> (Value = previous state index).</summary>
        StateChanged,
        /// <summary>The agent noticed the player and called packmates within <c>Value</c> metres.</summary>
        Alerted,
        /// <summary>A new agent was spawned (<c>Id</c> = enemy id, <c>Target</c> = the new agent).</summary>
        Spawned,
        /// <summary>The agent despawned (Id = reason).</summary>
        Despawned,
        /// <summary>The agent teleported to <c>Position</c> (warp the NavMeshAgent).</summary>
        Teleported,
        /// <summary>A telegraph was cancelled (stagger interrupt). <c>Value</c> = attack sequence.</summary>
        TelegraphCancelled,
        /// <summary>Encounter phase started (Id = phase id, Text = phase name).</summary>
        PhaseStarted,
        /// <summary>Invulnerable transition started (Id = transition id, Duration).</summary>
        TransitionStarted,
        /// <summary>Invulnerable transition ended.</summary>
        TransitionEnded,
        /// <summary>Arena water level changes to Id over Duration seconds.</summary>
        WaterLevel,
        /// <summary>Enrage (Id = soft/hard).</summary>
        Enrage,
        /// <summary>Ground hazard created at Position (Id = hazard, Value = radius, Duration).</summary>
        Hazard,
        /// <summary>Ground hazard removed (Id = hazard, Position).</summary>
        HazardCleared,
        /// <summary>The player loses Value sanity (scripted: awaken, killing a passive Hearer).</summary>
        SanityLoss,
        /// <summary>Buff or ward applied to Target (Id = buff id, Duration).</summary>
        Buff,
        /// <summary>The agent healed Value life (Id = reason).</summary>
        Healed,
        /// <summary>Lights out begins (Duration) / ends (Duration 0).</summary>
        LightsOut,
        /// <summary>Braziers/lamps extinguished (Value = count) or lit (Id = "lit").</summary>
        Lights,
        /// <summary>Lamp-beam / arena effect warning (Id = effect, Duration = warning time).</summary>
        ArenaWarning,
        /// <summary>Post-kill escape timer started (Duration) or ended (Duration 0).</summary>
        Escape,
        /// <summary>The agent damaged itself (Value = life lost, Id = cause), e.g. walking into the lamp beam.</summary>
        SelfDamage,
        /// <summary>A bark/animation cue (Id).</summary>
        Cue,
    }

    /// <summary>
    /// Geometry of one telegraph decal / hit area on the ground plane. Directions are unit vectors (x east, z north).
    /// </summary>
    public struct AttackShape
    {
        /// <summary>Shape.</summary>
        public TelegraphShape Shape;
        /// <summary>Anchor it was placed by.</summary>
        public TelegraphAnchor Anchor;
        /// <summary>Origin (cone apex, circle centre, line start).</summary>
        public Position3 Origin;
        /// <summary>Facing direction (unit, ground plane).</summary>
        public Position3 Direction;
        /// <summary>Radius / reach in metres.</summary>
        public double Radius;
        /// <summary>Cone arc in degrees.</summary>
        public double AngleDeg;
        /// <summary>Line/band length.</summary>
        public double Length;
        /// <summary>Line width.</summary>
        public double Width;
        /// <summary>Ring/band thickness, or the safe annulus width of a safe ring.</summary>
        public double Thickness;
        /// <summary>Safe ring inner radius.</summary>
        public double InnerRadius;
        /// <summary>Sweep rotation in degrees over <see cref="TelegraphRequest.Travel"/>.</summary>
        public double SweepDeg;
        /// <summary>Ring closes inwards.</summary>
        public bool Closing;
    }

    /// <summary>
    /// "Draw this telegraph": emitted when a decal appears. It fills over <see cref="Duration"/> seconds starting
    /// <see cref="Delay"/> seconds after emission; the matching <see cref="AttackRequest"/> (same <see cref="Sequence"/>
    /// and <see cref="Decal"/>) is emitted exactly when the fill completes.
    /// </summary>
    public struct TelegraphRequest
    {
        /// <summary>Attack instance id (unique per agent action).</summary>
        public int Sequence;
        /// <summary>Wind-up step (combo attacks have several).</summary>
        public int Step;
        /// <summary>Decal index within the step (multi-decal attacks).</summary>
        public int Decal;
        /// <summary>Emitting agent.</summary>
        public AiAgent Agent;
        /// <summary>Attack id.</summary>
        public string AttackId;
        /// <summary>Geometry.</summary>
        public AttackShape Area;
        /// <summary>Colour by damage type.</summary>
        public TelegraphColour Colour;
        /// <summary>Seconds after emission before this decal appears (0 when emitted on its own frame).</summary>
        public double Delay;
        /// <summary>Fill time in seconds (the wind-up, plus channel time).</summary>
        public double Duration;
        /// <summary>Seconds the effect travels after the fill (projectile flight, ring expansion, sweep).</summary>
        public double Travel;
        /// <summary>Grab: double outline.</summary>
        public bool Grab;
        /// <summary>White pulsing rim: cover does not block it.</summary>
        public bool Unblockable;
        /// <summary>Phantom telegraph (hallucination): Art shows the phantom tells.</summary>
        public bool Phantom;
        /// <summary>Director time at emission.</summary>
        public double Time;
    }

    /// <summary>
    /// "Resolve this hit now": emitted when a telegraph's fill completes (or per tick of a multi-hit attack). Unity
    /// finds who is inside <see cref="Area"/> (and applies cover unless <see cref="Unblockable"/>), then builds the hit
    /// with <see cref="BuildSpec"/> and runs the damage pipeline.
    /// </summary>
    public struct AttackRequest
    {
        /// <summary>Attack instance id (matches the telegraph).</summary>
        public int Sequence;
        /// <summary>Wind-up step.</summary>
        public int Step;
        /// <summary>Decal index.</summary>
        public int Decal;
        /// <summary>Hit index within a multi-hit attack (index into a <c>damage_mult</c> list).</summary>
        public int HitIndex;
        /// <summary>Attacking agent.</summary>
        public AiAgent Agent;
        /// <summary>Attack data (synthetic for mod/arena effects).</summary>
        public EnemyAttackDef Attack;
        /// <summary>Hit area.</summary>
        public AttackShape Area;
        /// <summary>Seconds until impact after this request (projectile flight); 0 = now.</summary>
        public double ImpactDelay;
        /// <summary>Projectiles in a fan (1 = single).</summary>
        public int ProjectileCount;
        /// <summary>Fan arc for <see cref="ProjectileCount"/>.</summary>
        public double FanDeg;
        /// <summary>Grab (hold the player).</summary>
        public bool Grab;
        /// <summary>Not blocked by cover.</summary>
        public bool Unblockable;
        /// <summary>Hallucination: sanity-only damage (the pipeline handles it from the attacker).</summary>
        public bool SanityOnly;
        /// <summary>Extra flat Sanity lost on hit.</summary>
        public double SanityLossOnHit;
        /// <summary>Damage multiplier on top of the attack (arena effects).</summary>
        public double DamageScale;
        /// <summary>Percent of the damage converted to eldritch (Lantern-Deacon Hue-Flame).</summary>
        public double EldritchConversionPct;
        /// <summary>Director time at emission.</summary>
        public double Time;

        /// <summary>
        /// Builds the hit spec (<see cref="Monster.BuildAttackSpec"/>) with <see cref="DamageScale"/> and conversion applied.
        /// </summary>
        public HitSpec BuildSpec(IRandom rng)
        {
            if (Agent == null) throw new InvalidOperationException("attack request has no agent");
            HitSpec spec = Agent.Monster.BuildAttackSpec(Attack, rng, null, HitIndex);
            if (DamageScale > 0 && Math.Abs(DamageScale - 1.0) > 1e-12) spec.BaseDamage = spec.BaseDamage.Scaled(DamageScale);
            if (EldritchConversionPct > 0 && Attack?.DamageType != null)
            {
                DamageType from = GameIds.ParseDamageType(Attack.DamageType);
                if (from != DamageType.Eldritch) spec = spec.WithConversion(from, DamageType.Eldritch, EldritchConversionPct);
            }
            return spec;
        }
    }

    /// <summary>Something the Unity layer should react to (spawn, teleport, phase change, hazard, ...).</summary>
    public struct AiEvent
    {
        /// <summary>Kind.</summary>
        public AiEventKind Kind;
        /// <summary>Emitting agent (or null for director-level events).</summary>
        public AiAgent Agent;
        /// <summary>Other agent involved (spawned agent, buffed ally), or null.</summary>
        public AiAgent Target;
        /// <summary>Id (enemy, phase, hazard, water level, cue).</summary>
        public string Id;
        /// <summary>Display text, or null.</summary>
        public string Text;
        /// <summary>Position.</summary>
        public Position3 Position;
        /// <summary>Numeric payload.</summary>
        public double Value;
        /// <summary>Duration in seconds.</summary>
        public double Duration;
        /// <summary>Hazard strips: direction, with <see cref="Value"/> as half the length.</summary>
        public Position3 Direction;
        /// <summary>Hazard strips: half the width; 0 = a circle of radius <see cref="Value"/>.</summary>
        public double HalfWidth;
        /// <summary>Hazards: slow on the player standing in it, percent.</summary>
        public double SlowPct;
        /// <summary>Director time.</summary>
        public double Time;
    }

    /// <summary>
    /// Everything an agent wants this tick. The Unity adapter moves the NavMeshAgent toward <see cref="MoveTarget"/>
    /// at <see cref="MoveSpeed"/>, faces <see cref="FacePoint"/>, plays the animation for <see cref="State"/> /
    /// <see cref="Behaviour"/>, and handles the lists. Reused every tick (copy what you keep).
    /// </summary>
    public sealed class AiIntent
    {
        /// <summary>Coarse state.</summary>
        public AiState State;
        /// <summary>ENEMIES.md behaviour state name (e.g. <c>circle_flank</c>, <c>take_cover</c>).</summary>
        public string Behaviour;
        /// <summary>True when the agent wants to move.</summary>
        public bool HasMoveTarget;
        /// <summary>Destination.</summary>
        public Position3 MoveTarget;
        /// <summary>Speed in m/s (already includes movement-speed modifiers).</summary>
        public double MoveSpeed;
        /// <summary>Locomotion style.</summary>
        public Locomotion Locomotion;
        /// <summary>Point to face.</summary>
        public Position3 FacePoint;
        /// <summary>True when the agent should not turn (charges, lunges mid-flight).</summary>
        public bool LockFacing;
        /// <summary>False while hidden or faded.</summary>
        public bool Visible = true;
        /// <summary>Damage is ignored (transitions).</summary>
        public bool Invulnerable;
        /// <summary>Telegraphs that appeared this tick.</summary>
        public readonly List<TelegraphRequest> Telegraphs = new List<TelegraphRequest>(8);
        /// <summary>Hits to resolve this tick.</summary>
        public readonly List<AttackRequest> Attacks = new List<AttackRequest>(8);
        /// <summary>Events this tick.</summary>
        public readonly List<AiEvent> Events = new List<AiEvent>(4);

        /// <summary>Clears per-tick lists and the move request.</summary>
        public void Clear()
        {
            HasMoveTarget = false;
            MoveSpeed = 0;
            Locomotion = Locomotion.None;
            LockFacing = false;
            Telegraphs.Clear();
            Attacks.Clear();
            Events.Clear();
        }
    }
}

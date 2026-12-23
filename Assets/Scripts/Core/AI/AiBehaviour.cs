using System;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Archetype logic plugged into an <see cref="AiAgent"/>. The agent owns the generic machinery (perception,
    /// attack pipeline, stagger, death, leash); a behaviour decides what to do when the agent is free to act and
    /// reacts to hooks. Behaviours are stateless singletons per archetype: per-agent memory lives in
    /// <see cref="AiAgent.Memory"/>.
    /// </summary>
    public abstract class AiBehaviour
    {
        /// <summary>Called once after the agent is created (set start state, memory).</summary>
        public virtual void OnSpawn(AiAgent agent)
        {
            string start = agent.Options.StartState ?? agent.Profile.StartState;
            switch (start)
            {
                case "dormant": agent.SetState(AiState.Dormant, "dormant"); break;
                case "hidden": agent.SetState(AiState.Hidden, "hidden"); agent.Visible = false; break;
                case "disguised": agent.SetState(AiState.Dormant, "disguised"); break;
                case "guard": agent.SetState(AiState.Idle, "guard"); break;
                case "kneel_passive": agent.SetState(AiState.Dormant, "kneel_passive"); agent.Rooted = true; break;
                default: agent.SetState(AiState.Idle, "idle"); break;
            }
            if (agent.Options.Aggro) agent.Engage();
        }

        /// <summary>Main logic when the agent is alive, not attacking, not staggered and not leashing.</summary>
        public abstract void Tick(AiAgent agent, double dt);

        /// <summary>Called every tick before anything else, alive or dead (encounter clocks).</summary>
        public virtual void TickAlways(AiAgent agent, double dt) { }

        /// <summary>True while a dead agent must keep ticking (post-kill escape timer).</summary>
        public virtual bool KeepsTicking(AiAgent agent) => false;

        /// <summary>For a body much longer than wide: metres from its middle to either end, along <see cref="AiAgent.Facing"/>; blows reach all of it.</summary>
        public virtual double BodyHalfLength(AiAgent agent) => 0;

        /// <summary>Called every tick while dead (post-kill timers).</summary>
        public virtual void TickDead(AiAgent agent, double dt) { }

        /// <summary>Veto for an attack that is otherwise usable.</summary>
        public virtual bool AllowAttack(AiAgent agent, AiAttack attack, double distance) =>
            attack.Trigger != AttackTrigger.Swarm && attack.Trigger != AttackTrigger.SupportBuff && attack.Trigger != AttackTrigger.SupportWard;

        /// <summary>Score multiplier for weighted selection (1 = data weight).</summary>
        public virtual double ScoreAttack(AiAgent agent, AiAttack attack, double distance) => 1.0;

        /// <summary>Interval of an <see cref="AttackTrigger.Interval"/> attack (enrage can shorten it).</summary>
        public virtual double IntervalOf(AiAgent agent, AiAttack attack) => attack.TriggerValues[0];

        /// <summary>An attack started.</summary>
        public virtual void OnAttackStarted(AiAgent agent, AiAttack attack) { }

        /// <summary>
        /// The first decal of a step resolved (wind-up complete): start charges and leaps, teleport, apply buffs.
        /// Called for damaging and non-damaging attacks.
        /// </summary>
        public virtual void OnStepResolved(AiAgent agent, AiAttack attack, int step, in AttackShape area) { }

        /// <summary>Last chance to adjust a hit (damage scale, conversion, projectile count).</summary>
        public virtual void ModifyHit(AiAgent agent, ref AttackRequest request) { }

        /// <summary>Return false to drop a hit (e.g. the player stands in a lit brazier circle).</summary>
        public virtual bool KeepHit(AiAgent agent, ref AttackRequest request) => true;

        /// <summary>Duration of a hazard left by an attack (data value by default).</summary>
        public virtual double HazardDuration(AiAgent agent, AiAttack attack, double dataSeconds) => dataSeconds;

        /// <summary>An attack finished (or was interrupted).</summary>
        public virtual void OnAttackFinished(AiAgent agent, AiAttack attack, bool interrupted) { }

        /// <summary>The agent was staggered (its attack is already interrupted).</summary>
        public virtual void OnStaggered(AiAgent agent) { }

        /// <summary>The player hit the agent.</summary>
        public virtual void OnDamaged(AiAgent agent)
        {
            if (agent.State == AiState.Dormant || agent.State == AiState.Hidden) OnPackAlert(agent);
        }

        /// <summary>The agent aggroed.</summary>
        public virtual void OnEngaged(AiAgent agent) { }

        /// <summary>A packmate called: wake from dormant/hidden starts and engage.</summary>
        public virtual void OnPackAlert(AiAgent agent)
        {
            agent.Visible = true;
            agent.Rooted = false;
            agent.Engage();
        }

        /// <summary>The agent died (before on-death attacks start).</summary>
        public virtual void OnDeath(AiAgent agent) { }

        /// <summary>Telegraph colour of an attack (data colour by default).</summary>
        public virtual TelegraphColour ColourOf(AiAgent agent, AiAttack attack) => attack.Colour;

        /// <summary>Arena centre for arena-anchored telegraphs (the agent's home by default).</summary>
        public virtual Position3 ArenaCenter(AiAgent agent) => agent.Home;

        /// <summary>Ally targeted by an ally-anchored attack, or null.</summary>
        public virtual Position3? AllyTarget(AiAgent agent, out AiAgent ally)
        {
            ally = null;
            return null;
        }

        /// <summary>Extra rotation for radiating multi-line telegraphs (Root Spears rotate 45° between casts).</summary>
        public virtual double RotationOffset(AiAgent agent) => 0;

        /// <summary>Direction sign of sweeping attacks (+1 counter-clockwise).</summary>
        public virtual double SweepSign(AiAgent agent) => 1;

        /// <summary>Final adjustment of a decal's geometry.</summary>
        public virtual void AdjustArea(AiAgent agent, AiTelegraphSpec spec, int decal, ref AttackShape area) { }

        /// <summary>Behaviour name during recovery (<c>reload</c> for gunmen).</summary>
        public virtual string RecoveryName(AiAgent agent, AiAttack attack) => "recovery";

        /// <summary>Memory of type <typeparamref name="T"/>, created on first use.</summary>
        protected static T Mem<T>(AiAgent agent) where T : class, new()
        {
            if (!(agent.Memory is T m))
            {
                m = new T();
                agent.Memory = m;
            }
            return m;
        }
    }

    /// <summary>Creates the behaviour for an archetype (one shared instance per archetype).</summary>
    public static class AiBehaviours
    {
        private static readonly AiBehaviour[] Shared =
        {
            new BruteBehaviour(), new FlankerBehaviour(), new SpitterBehaviour(), new SwarmBehaviour(), new AmbusherBehaviour(),
            new GunnerBehaviour(), new CasterBehaviour(), new DisguisedBehaviour(), new ChargerBehaviour(), new HordeBehaviour(),
            new MothBehaviour(), new HeavyBehaviour(), new StalkerBehaviour(), new AngleHunterBehaviour(), new DrifterBehaviour(),
        };

        /// <summary>
        /// Behaviour for a profile. Encounter archetypes get a fresh instance (they hold encounter state);
        /// phantom echoes of encounter monsters get <see cref="EchoBehaviour"/>.
        /// </summary>
        public static AiBehaviour Create(AiProfile profile, bool phantom)
        {
            switch (profile.Archetype)
            {
                case AiArchetype.WreckCaptain: return phantom ? new EchoBehaviour() : (AiBehaviour)new WreckCaptainBehaviour();
                case AiArchetype.OrchardFather: return phantom ? new EchoBehaviour() : (AiBehaviour)new OrchardFatherBehaviour();
                case AiArchetype.LanternDeacon: return phantom ? new EchoBehaviour() : (AiBehaviour)new LanternDeaconBehaviour();
                case AiArchetype.TideBishop: return phantom ? new EchoBehaviour() : (AiBehaviour)new TideBishopBehaviour();
                case AiArchetype.GreatSkeleton: return phantom ? new EchoBehaviour() : (AiBehaviour)new GreatSkeletonBehaviour();
                default:
                    int i = (int)profile.Archetype;
                    if (i < 0 || i >= Shared.Length) throw new InvalidOperationException("no behaviour for archetype " + profile.Archetype);
                    return Shared[i];
            }
        }
    }
}

using System.Collections.Generic;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// One thing the presentation layer must spawn for a Rite use: a projectile volley, an area, a ground effect, a
    /// melee arc, a dash, a summon, a trap, a totem, a curse area or a buff. Carries resolved geometry
    /// (<see cref="Behaviour"/>), the hit to deliver (<see cref="Hit"/>), when to spawn it (<see cref="Trigger"/>,
    /// <see cref="DelayS"/>) and the presentation cue ids. Pure data.
    /// </summary>
    public sealed class SpawnRequest
    {
        /// <summary>Behaviour type to spawn.</summary>
        public BehaviourType Type;
        /// <summary>Resolved numbers (radius, count, speed, duration, ...). For payload-defined children (aftershock, pool) a synthesized behaviour.</summary>
        public ResolvedBehaviour Behaviour;
        /// <summary>Hit delivered on contact / per tick, or null (dash, buff, pure status).</summary>
        public HitTemplate Hit;
        /// <summary>Status the behaviour applies to what it touches (curse areas, taunts) or to the user (buffs), or null.</summary>
        public StatusApplication Status;
        /// <summary>When to spawn.</summary>
        public SpawnTrigger Trigger;
        /// <summary>Behaviour id of the parent for <see cref="SpawnTrigger.OnLand"/>/<see cref="SpawnTrigger.OnEnd"/>/<see cref="SpawnTrigger.OnTrigger"/>, or null.</summary>
        public string ParentId;
        /// <summary>Extra delay (s) after the trigger.</summary>
        public double DelayS;
        /// <summary>Anchor override (<c>destination</c> for Impossible Angle's Mad tier), else <see cref="ResolvedBehaviour.Anchor"/>.</summary>
        public string Anchor;
        /// <summary>Minion id for summons (<c>minion_inkborn</c>), or null.</summary>
        public string MinionId;
        /// <summary>VFX cue id: <c>&lt;rite_id&gt;.&lt;behaviour_id&gt;</c>, with <c>.insight</c> appended while an Insight tier is active.</summary>
        public string VfxCue;
        /// <summary>SFX cue id, same convention as <see cref="VfxCue"/>.</summary>
        public string SfxCue;
    }

    /// <summary>
    /// Result of <see cref="ISkillRuntime.TryActivate"/> (and of channel ticks / Annotate echoes emitted by
    /// <see cref="ISkillRuntime.Tick"/>): whether the Rite fired and, if so, everything the presentation layer must
    /// play and spawn. Costs have already been paid. Pure data out.
    /// </summary>
    public sealed class SkillActivation
    {
        /// <summary>Outcome. Only <see cref="SkillUseResult.Ok"/> carries spawns.</summary>
        public SkillUseResult Result;
        /// <summary>Slot used (0–5).</summary>
        public int Slot;
        /// <summary>Rite id, or null when the slot was empty.</summary>
        public string RiteId;
        /// <summary>The resolved Rite used, or null on failure.</summary>
        public SkillInstance Skill;
        /// <summary>User position at activation.</summary>
        public Position3 Origin;
        /// <summary>Aim point clamped to the Rite's range (ground Rites), or the raw aim (direction Rites), or <see cref="Origin"/> (self Rites).</summary>
        public Position3 Target;
        /// <summary>Use time (s) after speed.</summary>
        public double UseTimeS;
        /// <summary>Animation clip id (<c>presentation.anim</c>, or the combo step's clip).</summary>
        public string AnimClip;
        /// <summary>Playback speed for the clip (1 = data speed).</summary>
        public double AnimSpeed = 1.0;
        /// <summary>Prop drawn for the Rite (<c>revolver</c>, <c>bottle</c>, ...), or null.</summary>
        public string WeaponProp;
        /// <summary>Cast VFX cue id (<c>&lt;rite_id&gt;.cast</c>, with <c>.insight</c> while an Insight tier is active).</summary>
        public string CastVfxCue;
        /// <summary>Cast SFX cue id.</summary>
        public string CastSfxCue;
        /// <summary>True when an Insight tier is active (slot rim, Insight VFX variants).</summary>
        public bool InsightActive;
        /// <summary>This starts a channel; ticks follow from <see cref="ISkillRuntime.Tick"/> until stopped.</summary>
        public bool IsChannel;
        /// <summary>This is one channel tick.</summary>
        public bool IsChannelTick;
        /// <summary>Channel tick index (1-based) for ticks.</summary>
        public int ChannelTickIndex;
        /// <summary>Movement speed multiplier while channelling (e.g. 0.4), 1 when not a channel.</summary>
        public double MoveSpeedMultiplier = 1.0;
        /// <summary>This is an Annotate echo (free recast at reduced damage).</summary>
        public bool IsEcho;
        /// <summary>Combo step (1-based) used, 0 for non-combo Rites.</summary>
        public int ComboStep;
        /// <summary>Will paid.</summary>
        public double WillSpent;
        /// <summary>Sanity paid.</summary>
        public double SanitySpent;
        /// <summary>Firearm shot consumed (rounds, Inscribed, last round), or null.</summary>
        public ShotInfo Shot;
        /// <summary>What to spawn, in data order.</summary>
        public List<SpawnRequest> Spawns = new List<SpawnRequest>();
        /// <summary>Statuses to apply to the user now (buffs, Insight self buffs).</summary>
        public List<StatusApplication> SelfStatuses = new List<StatusApplication>();
        /// <summary>Sanity the caller should restore through the sanity system (Hip Flask), 0 if none.</summary>
        public double SanityRestore;
        /// <summary>Phosphor Inscribed shot: spawn a light pool (radius m, duration s); 0 = none.</summary>
        public double LightPoolRadiusM;
        /// <summary>Duration of <see cref="LightPoolRadiusM"/>'s pool (s).</summary>
        public double LightPoolDurationS;

        /// <summary>A failed activation.</summary>
        public static SkillActivation Fail(SkillUseResult result, int slot, string riteId) =>
            new SkillActivation { Result = result, Slot = slot, RiteId = riteId };
    }
}

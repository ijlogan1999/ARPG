using System.Collections.Generic;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// Runs Rites from the 6-slot Rite panel with their 3 Glyph sockets each (D41): level (= character level,
    /// cap 20, D40), costs (Will, sanity, rounds), cooldowns, combos, channels, Glyph and Insight modifications and
    /// class signature hooks. Everything it produces is data (<see cref="SkillActivation"/>): the Unity layer spawns
    /// the behaviours and reports contacts, then builds hits with <see cref="SkillHitBuilder"/> and the
    /// <c>IDamagePipeline</c>.
    /// </summary>
    public interface ISkillRuntime
    {
        /// <summary>The Rite panel.</summary>
        RitePanel Panel { get; }

        /// <summary>Tries to use the Rite in a slot (0..5) toward a world aim point. Costs are paid on success.</summary>
        SkillActivation TryActivate(int slot, Position3 aim);

        /// <summary>The Rite in a slot resolved for its next use (tooltips, AI), or null.</summary>
        SkillInstance Resolve(int slot);

        /// <summary>Seconds of cooldown remaining for a slot.</summary>
        double CooldownRemaining(int slot);

        /// <summary>True while a channel Rite is held.</summary>
        bool IsChanneling { get; }

        /// <summary>Ends the current channel (key released, dodge, stun).</summary>
        void StopChannel();

        /// <summary>
        /// Advances cooldowns, combos, channels (drains costs and emits tick activations), Annotate echoes and the
        /// class mechanics. Returns the activations produced during this step; the list is reused by the next call.
        /// </summary>
        IReadOnlyList<SkillActivation> Tick(double deltaSeconds);

        /// <summary>Reports that a hit from the Rite in <paramref name="slot"/> killed an enemy (on-kill Insight ops).</summary>
        void NotifyKill(int slot);
    }
}

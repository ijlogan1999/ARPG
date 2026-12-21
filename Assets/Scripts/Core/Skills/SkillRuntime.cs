using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Skills
{
    /// <summary>Why a Rite could not be used.</summary>
    public enum SkillUseResult
    {
        /// <summary>Started.</summary>
        Ok,
        /// <summary>Slot is empty.</summary>
        NoRite,
        /// <summary>Still on cooldown.</summary>
        OnCooldown,
        /// <summary>Not enough Will.</summary>
        NotEnoughWill,
        /// <summary>Wrong or missing weapon, or no rounds.</summary>
        WeaponRequirement,
        /// <summary>Character cannot act (frozen, Breakdown, dead).</summary>
        CannotAct,
    }

    /// <summary>
    /// Runs Rites from the 6-slot Rite panel with their 3 Glyph sockets each (D41): level (= character level,
    /// cap 20, D40), costs (Will, sanity), cooldowns, Glyph and Insight modifications, behaviours and payloads,
    /// handing damage to the DamagePipeline.
    /// </summary>
    // TODO(swarm): Skills Programmer — implement SkillRuntime and one behaviour handler per rites.json behaviour
    // type (projectile, area, ground_effect, melee_arc, channel, dash, summon, trap, totem, buff, aura, curse),
    // plus Glyph ops and insight_ops handlers. Engine-facing parts (spawning projectiles, hit detection) go through
    // an interface implemented in Assets/Scripts/Game.
    public interface ISkillRuntime
    {
        /// <summary>Rite id in a slot (0..5), or null.</summary>
        string RiteInSlot(int slot);
        /// <summary>Puts a Rite (and up to 3 Glyphs) in a slot.</summary>
        void SetSlot(int slot, string riteId, string[] glyphIds);
        /// <summary>Tries to start the Rite in a slot toward a world target.</summary>
        SkillUseResult TryUse(int slot, Position3 target);
        /// <summary>Seconds of cooldown remaining for a slot.</summary>
        double CooldownRemaining(int slot);
        /// <summary>Advances cooldowns, channels and durations.</summary>
        void Tick(double deltaSeconds);
    }
}

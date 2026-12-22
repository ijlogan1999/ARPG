using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// Pure Rite/Glyph rules from <c>rites.json rules</c> and SKILLS 2: Rite level (D40), unlock and class lock
    /// (D41), Glyph tag fit.
    /// </summary>
    public static class RiteRules
    {
        /// <summary>Default Rite level cap (overridden by <c>rites.json rules.rite_level_cap</c> where a database is at hand).</summary>
        public const int DefaultLevelCap = 20;

        /// <summary>Glyph tag that fits every Rite.</summary>
        public const string AnyTag = "any";

        /// <summary>
        /// <c>rite_level = clamp(character_level + gear bonus, 1, cap)</c> (D40). Gear bonus is floored (whole levels).
        /// </summary>
        public static int RiteLevel(int characterLevel, double gearBonus, int cap = DefaultLevelCap)
        {
            int level = characterLevel + (int)Math.Floor(gearBonus + 1e-9);
            if (level < 1) level = 1;
            if (level > cap) level = cap;
            return level;
        }

        /// <summary>Checks whether a Rite can be socketed by a character of <paramref name="classId"/> at <paramref name="characterLevel"/>.</summary>
        public static RitePanelResult CanSocket(RiteDef rite, string classId, int characterLevel)
        {
            if (rite == null || rite.BasicAttack != null) return RitePanelResult.UnknownItem;
            if (!string.Equals(rite.ClassId, classId, StringComparison.Ordinal)) return RitePanelResult.WrongClass;
            if (characterLevel < rite.UnlockLevel) return RitePanelResult.LevelTooLow;
            return RitePanelResult.Ok;
        }

        /// <summary>
        /// Tags a Rite carries for hit queries: its data tags, plus <c>firearm</c> when it requires a firearm
        /// (<c>use.requires_weapon</c>), plus <c>eldritch</c> while a Glyph with <c>convert_to_eldritch_pct</c> (Glyph of
        /// the Hue) is socketed.
        /// </summary>
        public static SkillTags EffectiveTags(RiteDef rite, IReadOnlyList<GlyphDef> activeGlyphs)
        {
            SkillTags tags = SkillTagIds.ParseAll(rite.Tags);
            if (rite.Use != null && rite.Use.RequiresWeapon == "firearm") tags |= SkillTags.Firearm;
            if (activeGlyphs != null)
                foreach (GlyphDef g in activeGlyphs)
                    foreach (GlyphMod m in g.Mods)
                        if (m.Op == "convert_to_eldritch_pct") tags |= SkillTags.Eldritch;
            return tags;
        }

        /// <summary>
        /// A Glyph fits a Rite that has at least one allowed tag (or the Glyph allows <c>any</c>) and none of the
        /// excluded tags.
        /// </summary>
        public static bool GlyphFits(GlyphDef glyph, RiteDef rite)
        {
            if (glyph == null || rite == null) return false;
            SkillTags riteTags = SkillTagIds.ParseAll(rite.Tags);
            foreach (string ex in glyph.ExcludedTags)
                if (riteTags.Satisfies(SkillTagIds.Parse(ex))) return false;
            foreach (string allowed in glyph.AllowedTags)
            {
                if (allowed == AnyTag) return true;
                if (riteTags.Satisfies(SkillTagIds.Parse(allowed))) return true;
            }
            return false;
        }
    }
}

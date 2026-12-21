using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Items
{
    /// <summary>Why a reagent can or cannot be used on an item.</summary>
    public enum CraftOutcome
    {
        /// <summary>Legal / applied.</summary>
        Applied,
        /// <summary>The target is not an equipment item.</summary>
        NotEquipment,
        /// <summary>The target's rarity (or identification state) is not in the reagent's targets.</summary>
        WrongTarget,
        /// <summary>Hue-Touched items refuse every reagent except the Loupe.</summary>
        HueTouched,
        /// <summary>Identify the item first (only the Loupe works on unidentified items).</summary>
        Unidentified,
        /// <summary>The rule has nothing to do (no affix to remove, already 6 affixes, already identified).</summary>
        NothingToDo,
        /// <summary>No eligible affix could be rolled; the reagent is not consumed.</summary>
        NoEligibleAffix,
    }

    /// <summary>Result of applying a reagent.</summary>
    public sealed class CraftResult
    {
        /// <summary>Outcome.</summary>
        public CraftOutcome Outcome;
        /// <summary>True when the reagent was used up (only on <see cref="CraftOutcome.Applied"/>).</summary>
        public bool Consumed;
        /// <summary>Sanity the player loses (Shard of the Hue 5; identifying a unique 3). The caller applies it.</summary>
        public double SanityCost;
        /// <summary>Shard of the Hue outcome id (hue_implicit, hue_reforge, hue_ascend, hue_nothing), else null.</summary>
        public string HueOutcome;
        /// <summary>True when applied.</summary>
        public bool Success => Outcome == CraftOutcome.Applied;
    }

    /// <summary>
    /// Reagent crafting (ITEMS §7, reagents.json <c>rule</c>): identify, upgrade_common_to_magic, scour,
    /// reroll_affixes, remove_random_affix, upgrade_magic_to_rare, add_affix_rare and hue_touch, each with its
    /// legality check. Reagents act on identified equipment of the listed rarities; Hue-Touched items accept only the
    /// Loupe. A failed application never changes the item and never consumes the reagent.
    /// </summary>
    public sealed class ReagentCrafting
    {
        /// <summary>Affix count range of a Hue reforge (ITEMS §7: "a rare with 4–6 affixes").</summary>
        public const int HueReforgeMinAffixes = 4, HueReforgeMaxAffixes = 6;
        private const int RareMinAffixes = 3;
        private const double T0FallbackScale = 1.25;

        private readonly ItemGenerator _gen;
        private GameDatabase Db => _gen.Db;

        /// <summary>Creates the crafting service.</summary>
        public ReagentCrafting(ItemGenerator generator)
        {
            _gen = generator ?? throw new ArgumentNullException(nameof(generator));
        }

        /// <summary>Legality check (the UI greys out items for which this is not <see cref="CraftOutcome.Applied"/>).</summary>
        public CraftOutcome CanApply(string reagentId, ItemInstance target)
        {
            ReagentDef r = Db.Reagents.Get(reagentId);
            if (target == null || target.Kind != ItemKind.Equipment) return CraftOutcome.NotEquipment;
            if (r.Rule == "identify")
            {
                if (target.Identified) return CraftOutcome.NothingToDo;
                return r.Targets.Contains("unidentified") ? CraftOutcome.Applied : CraftOutcome.WrongTarget;
            }
            if (target.HueTouched) return CraftOutcome.HueTouched;
            if (!target.Identified) return CraftOutcome.Unidentified;
            if (!r.Targets.Contains(target.Rarity)) return CraftOutcome.WrongTarget;
            ItemBaseDef b = _gen.Catalog.GetBase(target);
            switch (r.Rule)
            {
                case "remove_random_affix":
                    return target.Affixes.Count > 0 ? CraftOutcome.Applied : CraftOutcome.NothingToDo;
                case "add_affix_rare":
                {
                    var (pl, sl) = _gen.AffixLimits(RarityIds.Rare);
                    if (target.Affixes.Count >= pl + sl) return CraftOutcome.NothingToDo;
                    return HasRoom(target, b, RarityIds.Rare) ? CraftOutcome.Applied : CraftOutcome.NoEligibleAffix;
                }
                case "upgrade_common_to_magic":
                    return HasRoom(target, b, RarityIds.Magic) ? CraftOutcome.Applied : CraftOutcome.NoEligibleAffix;
                case "upgrade_magic_to_rare":
                    return HasRoom(target, b, RarityIds.Rare) ? CraftOutcome.Applied : CraftOutcome.NoEligibleAffix;
                case "scour":
                case "reroll_affixes":
                case "hue_touch":
                    return CraftOutcome.Applied;
                default:
                    throw new InvalidOperationException("reagent " + r.Id + " has unknown rule '" + r.Rule + "'");
            }
        }

        // True when at least one more affix could be added under the given rarity's limits.
        private bool HasRoom(ItemInstance item, ItemBaseDef b, string asRarity)
        {
            var (pl, sl) = _gen.AffixLimits(asRarity);
            var (pc, sc) = _gen.CountAffixTypes(item);
            var used = _gen.UsedGroups(item);
            if (pc < pl && _gen.EligibleAffixes(b, item.ItemLevel, "prefix", used).Count > 0) return true;
            if (sc < sl && _gen.EligibleAffixes(b, item.ItemLevel, "suffix", used).Count > 0) return true;
            return false;
        }

        /// <summary>Applies a reagent. On anything but <see cref="CraftOutcome.Applied"/> the item is unchanged and the reagent kept.</summary>
        public CraftResult Apply(string reagentId, ItemInstance target, IRandom rng)
        {
            var res = new CraftResult { Outcome = CanApply(reagentId, target) };
            if (!res.Success) return res;
            ReagentDef r = Db.Reagents.Get(reagentId);
            ItemBaseDef b = _gen.Catalog.GetBase(target);
            ItemInstance backup = target.Clone(target.InstanceId);
            switch (r.Rule)
            {
                case "identify":
                    res.SanityCost = Identify(target);
                    break;
                case "upgrade_common_to_magic":
                    target.Rarity = RarityIds.Magic;
                    _gen.RollAffixes(target, b, rng);
                    if (target.Affixes.Count == 0) return Fail(res, target, backup);
                    break;
                case "scour":
                    target.Affixes.Clear();
                    target.Rarity = RarityIds.Common;
                    target.RareName = null;
                    break;
                case "reroll_affixes":
                    _gen.RollAffixes(target, b, rng);
                    break;
                case "remove_random_affix":
                    target.Affixes.RemoveAt(rng.NextInt(0, target.Affixes.Count));
                    break;
                case "upgrade_magic_to_rare":
                {
                    target.Rarity = RarityIds.Rare;
                    int added = 0;
                    while (target.Affixes.Count < RareMinAffixes || added == 0)
                    {
                        if (!_gen.TryAddAffix(target, b, rng, false)) break;
                        added++;
                    }
                    if (added == 0) return Fail(res, target, backup);
                    target.RareName = _gen.GenerateRareName(b, rng);
                    break;
                }
                case "add_affix_rare":
                    if (!_gen.TryAddAffix(target, b, rng, false)) return Fail(res, target, backup);
                    break;
                case "hue_touch":
                    res.HueOutcome = HueTouch(r, target, b, rng);
                    res.SanityCost = r.SanityCost ?? 0;
                    target.HueTouched = true;
                    break;
            }
            res.Consumed = true;
            return res;
        }

        private static CraftResult Fail(CraftResult res, ItemInstance target, ItemInstance backup)
        {
            CopyInto(backup, target);
            res.Outcome = CraftOutcome.NoEligibleAffix;
            res.Consumed = false;
            return res;
        }

        private static void CopyInto(ItemInstance from, ItemInstance to)
        {
            to.Rarity = from.Rarity;
            to.RareName = from.RareName;
            to.Affixes = from.Affixes;
            to.Implicits = from.Implicits;
            to.HueImplicit = from.HueImplicit;
            to.HueTouched = from.HueTouched;
            to.Identified = from.Identified;
        }

        /// <summary>Marks an item identified; returns the sanity cost (constants.identification.unique_identify_sanity_cost for uniques).</summary>
        public double Identify(ItemInstance item)
        {
            if (item.Identified) return 0;
            item.Identified = true;
            return item.Rarity == RarityIds.Unique ? Db.Constants.Identification.UniqueIdentifySanityCost : 0;
        }

        private string HueTouch(ReagentDef r, ItemInstance item, ItemBaseDef b, IRandom rng)
        {
            if (r.Outcomes.Count == 0) return null;
            ReagentOutcome o = rng.PickWeighted(r.Outcomes, x => x.Weight);
            switch (o.Id)
            {
                case "hue_implicit":
                    GiveHueImplicit(r, item, rng);
                    break;
                case "hue_reforge":
                    if (item.Rarity == RarityIds.Unique) { GiveHueImplicit(r, item, rng); break; }
                    item.Rarity = RarityIds.Rare;
                    item.Affixes.Clear();
                    int n = rng.RangeInclusive(HueReforgeMinAffixes, HueReforgeMaxAffixes);
                    _gen.TryAddAffix(item, b, rng, true);
                    while (item.Affixes.Count < n && _gen.TryAddAffix(item, b, rng, false)) { }
                    item.RareName = _gen.GenerateRareName(b, rng);
                    break;
                case "hue_ascend":
                    if (!Ascend(item, b, rng)) GiveHueImplicit(r, item, rng);
                    break;
                case "hue_nothing":
                    break;
                default:
                    throw new InvalidOperationException("unknown Shard of the Hue outcome '" + o.Id + "'");
            }
            return o.Id;
        }

        private void GiveHueImplicit(ReagentDef r, ItemInstance item, IRandom rng)
        {
            if (r.HueImplicits.Count == 0) throw new InvalidOperationException("reagent " + r.Id + " has no hue_implicits");
            int idx = rng.NextInt(0, r.HueImplicits.Count);
            RolledMod m = r.HueImplicits[idx];
            item.HueImplicit = new AffixRoll { AffixId = r.Id, Tier = idx, Values = new List<double> { ItemGenerator.RollValue(m.Min, m.Max, 1, rng) } };
        }

        // Raises one random affix by one tier, ignoring item level; T1 rises to a synthesized T0. False when none can rise.
        private bool Ascend(ItemInstance item, ItemBaseDef b, IRandom rng)
        {
            var candidates = new List<AffixRoll>();
            foreach (AffixRoll a in item.Affixes) if (a.Tier > 0) candidates.Add(a);
            if (candidates.Count == 0) return false;
            AffixRoll pick = rng.Pick(candidates);
            AffixDef def = Db.Affixes.Get(pick.AffixId);
            int newTier = pick.Tier - 1;
            AffixTier tier = newTier >= 1 ? ItemStatCalculator.TierOf(def, newTier) : SynthesizeT0(def);
            pick.Tier = newTier;
            pick.Values = _gen.RollTierValues(def, tier, b, rng);
            return true;
        }

        /// <summary>
        /// The "T0" tier above T1 (Shard of the Hue ascension): each bound extends T1 by the T2→T1 step, or ×1.25
        /// when the affix has a single tier. Whole-number bounds stay whole.
        /// </summary>
        public static AffixTier SynthesizeT0(AffixDef a)
        {
            AffixTier t1 = ItemStatCalculator.TierOf(a, 1);
            AffixTier t2 = null;
            foreach (AffixTier t in a.Tiers) if (t.Tier == 2) t2 = t;
            var t0 = new AffixTier { Tier = 0, Ilvl = t1.Ilvl, Stats = new List<AffixTierStat>() };
            for (int i = 0; i < t1.Stats.Count; i++)
            {
                AffixTierStat s1 = t1.Stats[i];
                double min, max;
                if (t2 != null && i < t2.Stats.Count)
                {
                    min = s1.Min + Math.Max(0, s1.Min - t2.Stats[i].Min);
                    max = s1.Max + Math.Max(0, s1.Max - t2.Stats[i].Max);
                }
                else { min = s1.Min * T0FallbackScale; max = s1.Max * T0FallbackScale; }
                if (IsWhole(s1.Min) && IsWhole(s1.Max)) { min = Math.Round(min); max = Math.Round(max); }
                if (max < min) max = min;
                t0.Stats.Add(new AffixTierStat { Stat = s1.Stat, Kind = s1.Kind, Min = min, Max = max });
            }
            return t0;
        }

        private static bool IsWhole(double x) => Math.Abs(x - Math.Round(x)) < 1e-9;
    }
}

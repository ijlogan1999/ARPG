using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>Parameters of one item roll (ITEMS §9.3–9.5).</summary>
    public struct ItemRollRequest
    {
        /// <summary>Item level: gates bases, uniques and affix tiers.</summary>
        public int ItemLevel;
        /// <summary>Total increased rarity in percent (player + monster/chest + Unseen + sanity state).</summary>
        public double RarityBonusPct;
        /// <summary>Rarity floor id (guaranteed drops, Unseen); null = common.</summary>
        public string MinRarity;
        /// <summary>Restrict the base to an item category (<c>weapon</c>, <c>off_hand</c>, <c>armour</c>, <c>accessory</c>); null = any.</summary>
        public string Category;
        /// <summary>Player class for smart loot (×1.5 weight on bases needing the class primary attribute); null = off.</summary>
        public string ClassId;
        /// <summary>Only bases suited to <see cref="ClassId"/> (native weapon classes, else primary-attribute bases).</summary>
        public bool ClassAppropriate;
        /// <summary>Multiplier on the unique rarity weight (Hue-Lit Cache ×3). 0 is treated as 1.</summary>
        public double UniqueWeightMult;

        /// <summary>A plain roll at an item level.</summary>
        public static ItemRollRequest At(int itemLevel, double rarityBonusPct = 0, string classId = null) =>
            new ItemRollRequest { ItemLevel = itemLevel, RarityBonusPct = rarityBonusPct, ClassId = classId };
    }

    /// <summary>
    /// The item generator (ITEMS §4, §9, §14; reference: design/items/sim_drops.py). Deterministic: every roll
    /// goes through the <see cref="IRandom"/> passed in. Generation order: rarity → (unique) or base → implicits →
    /// affix count → affixes (prefix/suffix capacity, one per group, tier by ilvl and weight, multipliers) →
    /// name → identification state (D51).
    /// </summary>
    public sealed class ItemGenerator : IItemGenerator
    {
        private static readonly string[] Categories = { "weapon", "off_hand", "armour", "accessory" };
        private readonly ItemStatCalculator _stats;
        private LootDropper _dropper;

        /// <summary>Lookups.</summary>
        public ItemCatalog Catalog { get; }

        /// <summary>The database.</summary>
        public GameDatabase Db => Catalog.Db;

        /// <summary>Creates a generator over a catalog.</summary>
        public ItemGenerator(ItemCatalog catalog)
        {
            Catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            _stats = new ItemStatCalculator(catalog);
        }

        /// <summary>Creates a generator (and catalog) over a database.</summary>
        public ItemGenerator(GameDatabase db) : this(new ItemCatalog(db)) { }

        // ------------------------------------------------------------------ IItemGenerator

        /// <inheritdoc/>
        public List<ItemInstance> RollLoot(string lootTableId, in LootContext context, IRandom rng)
        {
            if (_dropper == null) _dropper = new LootDropper(this);
            return _dropper.Roll(lootTableId, context, rng).Items;
        }

        /// <inheritdoc/>
        public ItemInstance Create(string baseId, string rarity, int itemLevel, IRandom rng)
        {
            ItemBaseDef b = Db.ItemBases.Get(baseId);
            if (rarity == RarityIds.Unique)
            {
                var pool = new List<UniqueDef>();
                foreach (UniqueDef u in Db.Uniques) if (u.Base == baseId) pool.Add(u);
                if (pool.Count == 0) throw new ArgumentException("no unique uses base '" + baseId + "'");
                return CreateUnique(rng.Pick(pool).Id, itemLevel, rng);
            }
            return CreateFromBase(b, rarity, itemLevel, rng);
        }

        /// <inheritdoc/>
        public IReadOnlyList<StatModifier> GetModifiers(ItemInstance item) => _stats.GetModifiers(item);

        // ------------------------------------------------------------------ top-level rolls

        /// <summary>Rolls one equipment item: rarity, then a world unique or a base with affixes.</summary>
        public ItemInstance Generate(in ItemRollRequest req, IRandom rng)
        {
            int ilvl = Math.Max(1, req.ItemLevel);
            string rarity = RollRarity(ilvl, req.RarityBonusPct, req.MinRarity, req.UniqueWeightMult, rng);
            if (rarity == RarityIds.Unique)
            {
                UniqueDef u = PickWorldUnique(ilvl, req.Category, rng);
                if (u != null) return CreateUnique(u.Id, ilvl, rng);
                rarity = RarityIds.Rare; // ITEMS §9.3: no eligible unique -> rare
            }
            ItemBaseDef b = PickBase(ilvl, req.ClassId, req.Category, req.ClassAppropriate, rng);
            return CreateFromBase(b, rarity, ilvl, rng);
        }

        /// <summary>
        /// ITEMS §9.3 rarity roll: magic ×(1+R/100); rare and unique ×(1+R/100)×curve with
        /// curve = min(max, base + per_ilvl·ilvl); rarities below the floor are dropped.
        /// </summary>
        public string RollRarity(int itemLevel, double rarityBonusPct, string minRarity, double uniqueWeightMult, IRandom rng)
        {
            var rw = Db.LootTablesData.Rules.RarityWeights;
            var c = Db.LootTablesData.Rules.IlvlCurve;
            double f = Math.Max(0, 1 + rarityBonusPct / 100.0);
            double curve = Math.Min(c.Max, c.Base + c.PerIlvl * itemLevel);
            double um = uniqueWeightMult > 0 ? uniqueWeightMult : 1;
            var w = new double[] { rw.Common, rw.Magic * f, rw.Rare * f * curve, rw.Unique * f * curve * um };
            int floor = string.IsNullOrEmpty(minRarity) ? 0 : RarityIds.Rank(minRarity);
            for (int i = 0; i < floor; i++) w[i] = 0;
            bool any = false;
            for (int i = 0; i < w.Length; i++) if (w[i] > 0) any = true;
            if (!any) w[w.Length - 1] = 1;
            return RarityFromRank(rng.WeightedIndex(w));
        }

        private static string RarityFromRank(int r) =>
            r == 0 ? RarityIds.Common : r == 1 ? RarityIds.Magic : r == 2 ? RarityIds.Rare : RarityIds.Unique;

        /// <summary>
        /// ITEMS §9.4: category by weight (categories with no eligible base are skipped), then a base with
        /// drop_level ≤ ilvl by drop_weight, ×smart-loot multiplier when its attr_req includes the class primary.
        /// </summary>
        public ItemBaseDef PickBase(int itemLevel, string classId, string category, bool classAppropriate, IRandom rng)
        {
            var rules = Db.LootTablesData.Rules;
            string primary = Catalog.PrimaryAttributeOf(classId);
            ClassDef cls = string.IsNullOrEmpty(classId) ? null : Db.Classes.Get(classId);
            var pools = new List<ItemBaseDef>[Categories.Length];
            var catW = new double[Categories.Length];
            for (int ci = 0; ci < Categories.Length; ci++)
            {
                string cat = Categories[ci];
                if (category != null && category != cat) continue;
                var pool = new List<ItemBaseDef>();
                foreach (ItemBaseDef b in Db.ItemBases)
                    if (b.Category == cat && b.DropLevel <= itemLevel) pool.Add(b);
                if (classAppropriate && cls != null)
                {
                    var fit = new List<ItemBaseDef>();
                    foreach (ItemBaseDef b in pool) if (SuitsClass(b, cls)) fit.Add(b);
                    if (fit.Count > 0) pool = fit;
                }
                pools[ci] = pool;
                if (pool.Count == 0) continue;
                catW[ci] = cat == "weapon" ? rules.CategoryWeights.Weapon
                    : cat == "off_hand" ? rules.CategoryWeights.OffHand
                    : cat == "armour" ? rules.CategoryWeights.Armour
                    : rules.CategoryWeights.Accessory;
                if (category != null) catW[ci] = Math.Max(catW[ci], 1);
            }
            bool any = false;
            foreach (double x in catW) if (x > 0) any = true;
            if (!any) throw new InvalidOperationException("no item base can drop at ilvl " + itemLevel + (category != null ? " in category " + category : ""));
            List<ItemBaseDef> chosen = pools[rng.WeightedIndex(catW)];
            double mult = rules.SmartLoot.PrimaryAttributeWeightMult;
            var bw = new double[chosen.Count];
            for (int i = 0; i < bw.Length; i++)
            {
                ItemBaseDef b = chosen[i];
                bw[i] = b.DropWeight * (primary != null && ItemCatalog.AttrReq(b, primary) > 0 ? mult : 1);
            }
            return chosen[rng.WeightedIndex(bw)];
        }

        private static bool SuitsClass(ItemBaseDef b, ClassDef cls)
        {
            if (b.Category == "weapon" || b.Category == "off_hand")
            {
                var nw = cls.NativeWeapons;
                if (b.Category == "weapon" && (nw.MainHand.Contains(b.ItemClass) || nw.TwoHand.Contains(b.ItemClass))) return true;
                if (b.Category == "off_hand" && nw.OffHand.Contains(b.ItemClass)) return true;
                return false;
            }
            return ItemCatalog.AttrReq(b, cls.PrimaryAttribute) > 0;
        }

        /// <summary>World-drop unique with drop_level ≤ ilvl by weight (optionally of a base category), or null.</summary>
        public UniqueDef PickWorldUnique(int itemLevel, string category, IRandom rng)
        {
            var pool = new List<UniqueDef>();
            foreach (UniqueDef u in Db.Uniques)
            {
                if (!u.WorldDrop || u.Weight <= 0 || u.DropLevel > itemLevel) continue;
                if (category != null && Db.ItemBases.Get(u.Base).Category != category) continue;
                pool.Add(u);
            }
            if (pool.Count == 0) return null;
            return rng.PickWeighted(pool, u => u.Weight);
        }

        // ------------------------------------------------------------------ item construction

        /// <summary>Creates a common, magic or rare item of a base (implicits, affixes, name, identification).</summary>
        public ItemInstance CreateFromBase(ItemBaseDef b, string rarity, int itemLevel, IRandom rng)
        {
            if (rarity == RarityIds.Unique) throw new ArgumentException("use CreateUnique for unique items");
            RarityIds.Rank(rarity);
            var item = new ItemInstance
            {
                InstanceId = ItemCatalog.NewInstanceId(rng),
                Kind = ItemKind.Equipment,
                DefinitionId = b.Id,
                Rarity = rarity,
                ItemLevel = Math.Max(1, itemLevel),
            };
            RollImplicits(item, b, rng);
            if (rarity != RarityIds.Common) RollAffixes(item, b, rng);
            if (rarity == RarityIds.Rare) item.RareName = GenerateRareName(b, rng);
            item.Identified = !DropsUnidentified(rarity);
            return item;
        }

        /// <summary>Creates a unique: its base's implicits plus the unique's fixed mods rolled in range. Drops unidentified.</summary>
        public ItemInstance CreateUnique(string uniqueId, int itemLevel, IRandom rng)
        {
            UniqueDef u = Db.Uniques.Get(uniqueId);
            ItemBaseDef b = Db.ItemBases.Get(u.Base);
            var item = new ItemInstance
            {
                InstanceId = ItemCatalog.NewInstanceId(rng),
                Kind = ItemKind.Equipment,
                DefinitionId = b.Id,
                UniqueId = u.Id,
                Rarity = RarityIds.Unique,
                ItemLevel = Math.Max(1, itemLevel),
            };
            RollImplicits(item, b, rng);
            var mods = new AffixRoll { AffixId = u.Id, Tier = 0 };
            foreach (RolledMod m in u.Mods) mods.Values.Add(RollValue(m.Min, m.Max, 1, rng));
            item.UniqueMods = mods;
            item.Identified = !DropsUnidentified(RarityIds.Unique);
            return item;
        }

        /// <summary>True when items of this rarity drop unidentified (constants.identification, D51).</summary>
        public bool DropsUnidentified(string rarity)
        {
            var id = Db.Constants.Identification;
            return id.Kept && id.UnidentifiedRarities.Contains(rarity);
        }

        /// <summary>Rolls the base implicits into <see cref="ItemInstance.Implicits"/> (replacing any).</summary>
        public void RollImplicits(ItemInstance item, ItemBaseDef b, IRandom rng)
        {
            item.Implicits.Clear();
            foreach (RolledMod m in b.Implicits)
                item.Implicits.Add(new AffixRoll { Tier = 0, Values = new List<double> { RollValue(m.Min, m.Max, 1, rng) } });
        }

        /// <summary>
        /// Clears and rolls affixes for the item's rarity: magic 1–2 (≤1 prefix, ≤1 suffix), rare 3–6 (≤3/≤3), with
        /// counts weighted by affixes.json rules. Stops early when no eligible affix remains.
        /// </summary>
        public void RollAffixes(ItemInstance item, ItemBaseDef b, IRandom rng)
        {
            item.Affixes.Clear();
            int n = RollAffixCount(item.Rarity, rng);
            for (int i = 0; i < n; i++)
                if (!TryAddAffix(item, b, rng, false)) break;
        }

        /// <summary>Rolls how many affixes an item of this rarity gets (0 for common/unique).</summary>
        public int RollAffixCount(string rarity, IRandom rng)
        {
            var r = Db.AffixesData.Rules;
            if (rarity == RarityIds.Magic)
                return r.MagicAffixCountWeights[rng.WeightedIndex(Weights(r.MagicAffixCountWeights.ConvertAll(x => x.Weight)))].Count;
            if (rarity == RarityIds.Rare)
                return r.RareAffixCountWeights[rng.WeightedIndex(Weights(r.RareAffixCountWeights.ConvertAll(x => x.Weight)))].Count;
            return 0;
        }

        private static double[] Weights(List<double> l) => l.ToArray();

        /// <summary>Prefix/suffix limits for a rarity (magic 1/1, rare 3/3, others 0/0).</summary>
        public (int prefix, int suffix) AffixLimits(string rarity)
        {
            var l = Db.AffixesData.Rules.AffixLimits;
            if (rarity == RarityIds.Magic) return (l.Magic.Prefix, l.Magic.Suffix);
            if (rarity == RarityIds.Rare) return (l.Rare.Prefix, l.Rare.Suffix);
            return (0, 0);
        }

        /// <summary>Number of prefixes and suffixes currently on an item.</summary>
        public (int prefix, int suffix) CountAffixTypes(ItemInstance item)
        {
            int p = 0, s = 0;
            foreach (AffixRoll r in item.Affixes)
            {
                if (Db.Affixes.Get(r.AffixId).Type == "prefix") p++; else s++;
            }
            return (p, s);
        }

        /// <summary>
        /// Adds one random affix within the item's rarity limits: picks prefix or suffix at random among types with
        /// free capacity, falling back to the other type when its pool is empty (ITEMS §4). Returns false when
        /// nothing can be added. <paramref name="eldritchOnly"/> restricts the pool to Eldritch-tagged affixes.
        /// </summary>
        public bool TryAddAffix(ItemInstance item, ItemBaseDef b, IRandom rng, bool eldritchOnly)
        {
            var (pl, sl) = AffixLimits(item.Rarity);
            var (pc, sc) = CountAffixTypes(item);
            var kinds = new List<string>(2);
            if (pc < pl) kinds.Add("prefix");
            if (sc < sl) kinds.Add("suffix");
            rng.Shuffle(kinds);
            var used = UsedGroups(item);
            foreach (string kind in kinds)
            {
                List<AffixDef> pool = EligibleAffixes(b, item.ItemLevel, kind, used, eldritchOnly);
                if (pool.Count == 0) continue;
                AffixDef a = rng.PickWeighted(pool, x => x.Weight);
                item.Affixes.Add(RollAffix(a, b, item.ItemLevel, rng));
                return true;
            }
            return false;
        }

        /// <summary>Affix groups already on the item.</summary>
        public HashSet<string> UsedGroups(ItemInstance item)
        {
            var used = new HashSet<string>(StringComparer.Ordinal);
            foreach (AffixRoll r in item.Affixes) used.Add(Db.Affixes.Get(r.AffixId).Group);
            return used;
        }

        /// <summary>
        /// Affixes of a type that can roll on a base at an item level: shares an allowed tag, group not used, and at
        /// least one tier unlocked (tier ilvl ≤ item level).
        /// </summary>
        public List<AffixDef> EligibleAffixes(ItemBaseDef b, int itemLevel, string type, ICollection<string> usedGroups, bool eldritchOnly = false)
        {
            var tags = Catalog.TagsOf(b.Id);
            var src = type == "prefix" ? Catalog.Prefixes : Catalog.Suffixes;
            var outList = new List<AffixDef>();
            foreach (AffixDef a in src)
            {
                if (eldritchOnly && !a.Eldritch) continue;
                if (usedGroups != null && usedGroups.Contains(a.Group)) continue;
                if (!SharesTag(tags, a.AllowedTags)) continue;
                if (!HasUnlockedTier(a, itemLevel)) continue;
                outList.Add(a);
            }
            return outList;
        }

        /// <summary>True when an affix may appear on the base at all (tag match), ignoring item level.</summary>
        public bool AffixAllowedOnBase(AffixDef a, ItemBaseDef b) => SharesTag(Catalog.TagsOf(b.Id), a.AllowedTags);

        private static bool SharesTag(HashSet<string> tags, List<string> allowed)
        {
            foreach (string t in allowed) if (tags.Contains(t)) return true;
            return false;
        }

        private static bool HasUnlockedTier(AffixDef a, int itemLevel)
        {
            foreach (AffixTier t in a.Tiers) if (t.Ilvl <= itemLevel) return true;
            return false;
        }

        /// <summary>Picks a tier among those unlocked at the item level by tier weight, then rolls its values.</summary>
        public AffixRoll RollAffix(AffixDef a, ItemBaseDef b, int itemLevel, IRandom rng)
        {
            var tiers = new List<AffixTier>();
            foreach (AffixTier t in a.Tiers) if (t.Ilvl <= itemLevel) tiers.Add(t);
            if (tiers.Count == 0) throw new InvalidOperationException("affix " + a.Id + " has no tier unlocked at ilvl " + itemLevel);
            AffixTier tier = rng.PickWeighted(tiers, t => Catalog.TierWeight(t.Tier));
            return new AffixRoll { AffixId = a.Id, Tier = tier.Tier, Values = RollTierValues(a, tier, b, rng) };
        }

        /// <summary>Rolls every stat of a tier (shared roll when <c>same_roll</c>), with the affix's multipliers for this base.</summary>
        public List<double> RollTierValues(AffixDef a, AffixTier tier, ItemBaseDef b, IRandom rng)
        {
            double mult = AffixMultiplier(a, b);
            var vals = new List<double>(tier.Stats.Count);
            if (a.SameRoll == true)
            {
                double v = RollValue(tier.Stats[0].Min, tier.Stats[0].Max, mult, rng);
                for (int i = 0; i < tier.Stats.Count; i++) vals.Add(v);
                return vals;
            }
            foreach (AffixTierStat s in tier.Stats) vals.Add(RollValue(s.Min, s.Max, mult, rng));
            return vals;
        }

        /// <summary>
        /// Value multiplier of an affix on a base: <c>two_hand_multiplier</c> on two-handers, every matching
        /// <c>tag_multipliers</c> entry (body armour, shields) and the <c>item_class_multipliers</c> entry (tommy-gun chambers).
        /// </summary>
        public double AffixMultiplier(AffixDef a, ItemBaseDef b)
        {
            double mult = 1;
            if (b.Hands == 2 && a.TwoHandMultiplier.HasValue) mult *= a.TwoHandMultiplier.Value;
            var tags = Catalog.TagsOf(b.Id);
            foreach (AffixTagMultiplier tm in a.TagMultipliers) if (tags.Contains(tm.Tag)) mult *= tm.Mult;
            foreach (AffixItemClassMultiplier cm in a.ItemClassMultipliers) if (cm.ItemClass == b.ItemClass) mult *= cm.Mult;
            return mult;
        }

        /// <summary>
        /// Rolls a value in [min, max]×mult. Whole-number ranges give whole numbers (uniform integers when unscaled,
        /// rounded otherwise); fractional ranges round to 0.1.
        /// </summary>
        public static double RollValue(double min, double max, double mult, IRandom rng)
        {
            if (max < min) { double t = min; min = max; max = t; }
            bool whole = IsWhole(min) && IsWhole(max);
            if (whole && mult == 1) return rng.RangeInclusive((int)Math.Round(min), (int)Math.Round(max));
            double v = rng.Range(min * mult, max * mult);
            return whole ? Math.Round(v, MidpointRounding.AwayFromZero) : Math.Round(v, 1, MidpointRounding.AwayFromZero);
        }

        private static bool IsWhole(double x) => Math.Abs(x - Math.Round(x)) < 1e-9;

        /// <summary>
        /// Rare name "&lt;first&gt; &lt;second&gt;" from name_lists.json (second list by the base's item-class name group).
        /// Rerolls when both words are the same or the pair equals a unique's name.
        /// </summary>
        public string GenerateRareName(ItemBaseDef b, IRandom rng)
        {
            var nl = Db.NameLists;
            string group = Catalog.NameGroupOf(b);
            List<string> second = null;
            foreach (var g in nl.RareItemSecond) if (g.Group == group) second = g.Words;
            if (second == null || second.Count == 0) throw new InvalidOperationException("name_lists.json has no rare_item_second group '" + group + "' (base " + b.Id + ")");
            string name = null;
            for (int attempt = 0; attempt < 32; attempt++)
            {
                string f = rng.Pick(nl.RareItemFirst);
                string s = rng.Pick(second);
                name = f + " " + s;
                if (string.Equals(f, s, StringComparison.OrdinalIgnoreCase)) continue;
                if (Catalog.IsUniqueName(name)) continue;
                return name;
            }
            return name;
        }

        // ------------------------------------------------------------------ non-equipment items

        /// <summary>Creates a tonic (common or magic). Charges start full.</summary>
        public ItemInstance CreateTonic(string tonicId, string rarity, int itemLevel, IRandom rng)
        {
            TonicBaseDef t = Db.Tonics.Get(tonicId);
            if (rarity != RarityIds.Common && rarity != RarityIds.Magic)
                throw new ArgumentException("tonics are common or magic only (asked for " + rarity + ")");
            var item = new ItemInstance
            {
                InstanceId = ItemCatalog.NewInstanceId(rng),
                Kind = ItemKind.Tonic,
                DefinitionId = t.Id,
                Rarity = rarity,
                ItemLevel = Math.Max(1, itemLevel),
                Charges = t.MaxCharges,
            };
            if (rarity == RarityIds.Magic)
            {
                int n = RollAffixCount(RarityIds.Magic, rng);
                int pl = (int)Db.TonicsData.Rules.MagicAffixLimits.Prefix, sl = (int)Db.TonicsData.Rules.MagicAffixLimits.Suffix;
                int pc = 0, sc = 0;
                for (int i = 0; i < n; i++)
                {
                    var kinds = new List<string>(2);
                    if (pc < pl) kinds.Add("prefix");
                    if (sc < sl) kinds.Add("suffix");
                    rng.Shuffle(kinds);
                    bool added = false;
                    foreach (string kind in kinds)
                    {
                        var pool = new List<TonicAffixDef>();
                        foreach (TonicAffixDef a in Db.TonicAffixes)
                        {
                            if (a.Type != kind || a.Ilvl > item.ItemLevel) continue;
                            bool dup = false;
                            foreach (AffixRoll r in item.Affixes) if (r.AffixId == a.Id) dup = true;
                            if (!dup) pool.Add(a);
                        }
                        if (pool.Count == 0) continue;
                        TonicAffixDef pick = rng.PickWeighted(pool, x => x.Weight);
                        item.Affixes.Add(new AffixRoll { AffixId = pick.Id, Tier = 1, Values = new List<double> { RollValue(pick.Mod.Min, pick.Mod.Max, 1, rng) } });
                        if (kind == "prefix") pc++; else sc++;
                        added = true;
                        break;
                    }
                    if (!added) break;
                }
            }
            return item;
        }

        /// <summary>A random tonic drop: uniform among tonic bases with drop_level ≤ ilvl; magic with tonics.json drop_magic_chance_pct.</summary>
        public ItemInstance CreateRandomTonic(int itemLevel, IRandom rng)
        {
            var pool = new List<TonicBaseDef>();
            foreach (TonicBaseDef t in Db.Tonics) if (t.DropLevel <= itemLevel) pool.Add(t);
            if (pool.Count == 0) throw new InvalidOperationException("no tonic base can drop at ilvl " + itemLevel);
            TonicBaseDef b = rng.Pick(pool);
            string rarity = rng.ChancePct(Db.TonicsData.Rules.DropMagicChancePct) ? RarityIds.Magic : RarityIds.Common;
            return CreateTonic(b.Id, rarity, itemLevel, rng);
        }

        /// <summary>Creates a reagent stack.</summary>
        public ItemInstance CreateReagent(string reagentId, int count, IRandom rng)
        {
            ReagentDef r = Db.Reagents.Get(reagentId);
            if (count < 1 || count > r.Stack) throw new ArgumentOutOfRangeException(nameof(count), "reagent " + reagentId + " stack must be 1.." + r.Stack + " (got " + count + ")");
            return new ItemInstance { InstanceId = ItemCatalog.NewInstanceId(rng), Kind = ItemKind.Reagent, DefinitionId = r.Id, StackCount = count };
        }

        /// <summary>Creates a Rite item.</summary>
        public ItemInstance CreateRite(string riteId, IRandom rng)
        {
            Db.Rites.Get(riteId);
            return new ItemInstance { InstanceId = ItemCatalog.NewInstanceId(rng), Kind = ItemKind.Rite, DefinitionId = riteId };
        }

        /// <summary>Creates a Glyph item.</summary>
        public ItemInstance CreateGlyph(string glyphId, IRandom rng)
        {
            Db.Glyphs.Get(glyphId);
            return new ItemInstance { InstanceId = ItemCatalog.NewInstanceId(rng), Kind = ItemKind.Glyph, DefinitionId = glyphId };
        }

        /// <summary>Creates a quest item.</summary>
        public ItemInstance CreateQuestItem(string questItemId, IRandom rng)
        {
            Db.QuestItems.Get(questItemId);
            return new ItemInstance { InstanceId = ItemCatalog.NewInstanceId(rng), Kind = ItemKind.QuestItem, DefinitionId = questItemId };
        }
    }
}

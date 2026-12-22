using System;
using System.Collections.Generic;
using System.Globalization;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>A weapon's final local properties after its own mods (ITEMS §14: flat added → % increased → conversion).</summary>
    public sealed class WeaponProperties
    {
        /// <summary>Item class id (revolver, shotgun, maul, tome, ...).</summary>
        public string ItemClass;
        /// <summary>1 or 2.</summary>
        public int Hands;
        /// <summary>Base tags (firearm, melee, caster, ...).</summary>
        public IReadOnlyCollection<string> Tags;
        /// <summary>True for tomes: no attack of their own.</summary>
        public bool IsSpellWeapon;
        /// <summary>Minimum damage per type of one weapon hit.</summary>
        public DamageByType MinDamage;
        /// <summary>Maximum damage per type of one weapon hit.</summary>
        public DamageByType MaxDamage;
        /// <summary>Attacks per second.</summary>
        public double AttacksPerSecond;
        /// <summary>Base critical strike chance in percent.</summary>
        public double CritChancePct;
        /// <summary>Range in metres.</summary>
        public double RangeM;
        /// <summary>Rounds per reload (firearms; 0 otherwise). Includes local <c>chamber_count_flat</c> on this weapon.</summary>
        public int Chambers;
        /// <summary>Reload time in seconds (firearms).</summary>
        public double ReloadTimeS;

        /// <summary>True when the base carries the tag.</summary>
        public bool HasTag(string tag)
        {
            foreach (string t in Tags) if (t == tag) return true;
            return false;
        }
    }

    /// <summary>Everything an item contributes: final local defences, weapon properties and global modifiers.</summary>
    public sealed class ItemProperties
    {
        /// <summary>Final armour of the piece (after local mods).</summary>
        public double Armour;
        /// <summary>Final evasion of the piece.</summary>
        public double Evasion;
        /// <summary>Final maximum Ward of the piece.</summary>
        public double Ward;
        /// <summary>Local block chance added by affixes (shields).</summary>
        public double LocalBlockChancePct;
        /// <summary>Weapon properties, or null for non-weapons.</summary>
        public WeaponProperties Weapon;
        /// <summary>Global modifiers to add to the wearer's <see cref="StatCollection"/> (source = item instance id).</summary>
        public List<StatModifier> Modifiers = new List<StatModifier>();
    }

    /// <summary>Which part of the item a tooltip line comes from.</summary>
    public enum ItemModOrigin
    {
        /// <summary>Base implicit.</summary>
        Implicit,
        /// <summary>Hue implicit (Shard of the Hue).</summary>
        HueImplicit,
        /// <summary>Prefix.</summary>
        Prefix,
        /// <summary>Suffix.</summary>
        Suffix,
        /// <summary>Unique fixed mod.</summary>
        Unique,
    }

    /// <summary>One formatted tooltip line.</summary>
    public sealed class ItemModLine
    {
        /// <summary>Origin.</summary>
        public ItemModOrigin Origin;
        /// <summary>Formatted text ("+12 to maximum Life").</summary>
        public string Text;
        /// <summary>Affix id (prefix/suffix lines), else null.</summary>
        public string AffixId;
        /// <summary>Tier (prefix/suffix lines; 0 = Hue-ascended T0).</summary>
        public int Tier;
    }

    /// <summary>
    /// Turns an <see cref="ItemInstance"/> into stats (ITEMS §2 local vs global): <c>item_local</c>-scope stats fold into
    /// the item's own defences and weapon numbers; everything else becomes a <see cref="StatModifier"/> whose source is
    /// the item instance id. Base defences reach the sheet as flat <c>armour</c>, <c>evasion</c> and <c>max_ward</c>.
    /// </summary>
    public sealed class ItemStatCalculator
    {
        private const string ChamberStat = "chamber_count_flat";
        private readonly ItemCatalog _catalog;

        /// <summary>Creates the calculator.</summary>
        public ItemStatCalculator(ItemCatalog catalog) { _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog)); }

        /// <summary>Global modifiers of an equipment item (empty for other kinds and for unidentified items).</summary>
        public IReadOnlyList<StatModifier> GetModifiers(ItemInstance item) => Compute(item).Modifiers;

        /// <summary>Computes all properties of an equipment item.</summary>
        public ItemProperties Compute(ItemInstance item)
        {
            var p = new ItemProperties();
            if (item == null || item.Kind != ItemKind.Equipment) return p;
            ItemBaseDef b = _catalog.GetBase(item);
            var bs = b.BaseStats;
            bool isWeapon = bs.PhysicalMin.HasValue || bs.SpellWeapon == true;
            bool hasChambers = bs.Chambers.HasValue;
            var local = new Dictionary<string, double>(StringComparer.Ordinal);
            string src = item.InstanceId ?? string.Empty;

            foreach (var (stat, kind, value, tags) in EnumerateMods(item, b))
            {
                bool isLocal = _catalog.IsItemLocalStat(stat) || (stat == ChamberStat && hasChambers);
                if (isLocal)
                {
                    local.TryGetValue(stat, out double cur);
                    local[stat] = cur + value;
                }
                else p.Modifiers.Add(new StatModifier(stat, ModifierKinds.Parse(kind), value, src, tags));
            }

            double L(string s) => local.TryGetValue(s, out double v) ? v : 0;
            double defPct = L("local_defences_pct");
            if (bs.Armour.HasValue || L("local_armour_flat") != 0)
                p.Armour = Math.Round(((bs.Armour ?? 0) + L("local_armour_flat")) * (1 + (L("local_armour_pct") + defPct) / 100.0));
            if (bs.Evasion.HasValue || L("local_evasion_flat") != 0)
                p.Evasion = Math.Round(((bs.Evasion ?? 0) + L("local_evasion_flat")) * (1 + (L("local_evasion_pct") + defPct) / 100.0));
            if (bs.Ward.HasValue || L("local_ward_flat") != 0)
                p.Ward = Math.Round(((bs.Ward ?? 0) + L("local_ward_flat")) * (1 + (L("local_ward_pct") + defPct) / 100.0));
            p.LocalBlockChancePct = L("local_block_chance_pct");
            if (p.Armour > 0) p.Modifiers.Add(new StatModifier("armour", ModifierKind.Flat, p.Armour, src));
            if (p.Evasion > 0) p.Modifiers.Add(new StatModifier("evasion", ModifierKind.Flat, p.Evasion, src));
            if (p.Ward > 0) p.Modifiers.Add(new StatModifier("max_ward", ModifierKind.Flat, p.Ward, src));
            if (p.LocalBlockChancePct != 0) p.Modifiers.Add(new StatModifier("block_chance_pct", ModifierKind.Flat, p.LocalBlockChancePct, src));

            if (isWeapon)
            {
                var w = new WeaponProperties
                {
                    ItemClass = b.ItemClass,
                    Hands = b.Hands,
                    Tags = b.Tags,
                    IsSpellWeapon = bs.SpellWeapon == true,
                    RangeM = bs.RangeM ?? 0,
                    ReloadTimeS = bs.ReloadTimeS ?? 0,
                    Chambers = (int)Math.Round((bs.Chambers ?? 0) + (hasChambers ? L(ChamberStat) : 0)),
                    AttacksPerSecond = (bs.AttacksPerSecond ?? 0) * (1 + L("local_attack_speed_pct") / 100.0),
                    CritChancePct = (bs.CritChancePct ?? 0) * (1 + L("local_crit_chance_pct") / 100.0),
                };
                if (!w.IsSpellWeapon)
                {
                    double physInc = 1 + L("local_physical_damage_pct") / 100.0;
                    double pmin = ((bs.PhysicalMin ?? 0) + L("local_added_physical_min")) * physInc;
                    double pmax = ((bs.PhysicalMax ?? 0) + L("local_added_physical_max")) * physInc;
                    double conv = Math.Max(0, Math.Min(100, L("local_physical_to_eldritch_pct"))) / 100.0;
                    w.MinDamage = new DamageByType
                    {
                        Physical = pmin * (1 - conv),
                        Fire = L("local_added_fire_min"),
                        Cold = L("local_added_cold_min"),
                        Lightning = L("local_added_lightning_min"),
                        Eldritch = L("local_added_eldritch_min") + pmin * conv,
                    };
                    w.MaxDamage = new DamageByType
                    {
                        Physical = pmax * (1 - conv),
                        Fire = L("local_added_fire_max"),
                        Cold = L("local_added_cold_max"),
                        Lightning = L("local_added_lightning_max"),
                        Eldritch = L("local_added_eldritch_max") + pmax * conv,
                    };
                }
                p.Weapon = w;
            }
            return p;
        }

        /// <summary>
        /// Every (stat, kind, value, tags required) the item carries: base implicits (or the Hue implicit that replaces them),
        /// affixes and unique mods. Unidentified items still expose implicits (ITEMS §4) but no affixes/unique mods.
        /// </summary>
        public IEnumerable<(string stat, string kind, double value, SkillTags tagsRequired)> EnumerateMods(ItemInstance item, ItemBaseDef b)
        {
            if (item.HueImplicit != null)
            {
                RolledMod hm = HueImplicitDef(item.HueImplicit.Tier);
                yield return (hm.Stat, hm.Kind, item.HueImplicit.Values[0], SkillTagIds.ParseAll(hm.TagsRequired));
            }
            else
            {
                for (int i = 0; i < b.Implicits.Count && i < item.Implicits.Count; i++)
                    yield return (b.Implicits[i].Stat, b.Implicits[i].Kind, item.Implicits[i].Values.Count > 0 ? item.Implicits[i].Values[0] : 0,
                        SkillTagIds.ParseAll(b.Implicits[i].TagsRequired));
            }
            if (!item.Identified) yield break;
            if (item.GivenMods != null)
                foreach (StatMod m in item.GivenMods) yield return (m.Stat, m.Kind, m.Value, SkillTags.None);
            foreach (AffixRoll r in item.Affixes)
            {
                AffixDef a = _catalog.Db.Affixes.Get(r.AffixId);
                AffixTier t = TierOf(a, r.Tier);
                for (int i = 0; i < t.Stats.Count && i < r.Values.Count; i++)
                    yield return (t.Stats[i].Stat, t.Stats[i].Kind, r.Values[i], SkillTags.None);
            }
            if (item.UniqueMods != null && item.UniqueId != null)
            {
                UniqueDef u = _catalog.Db.Uniques.Get(item.UniqueId);
                for (int i = 0; i < u.Mods.Count && i < item.UniqueMods.Values.Count; i++)
                    yield return (u.Mods[i].Stat, u.Mods[i].Kind, item.UniqueMods.Values[i], SkillTagIds.ParseAll(u.Mods[i].TagsRequired));
            }
        }

        /// <summary>The tier entry of an affix (tier 0 — Hue-ascended — uses tier 1's stat list).</summary>
        public static AffixTier TierOf(AffixDef a, int tier)
        {
            AffixTier best = null;
            foreach (AffixTier t in a.Tiers)
            {
                if (t.Tier == tier) return t;
                if (best == null || t.Tier < best.Tier) best = t;
            }
            if (tier == 0 && best != null) return best;
            throw new KeyNotFoundException("affix " + a.Id + " has no tier " + tier);
        }

        /// <summary>The Hue implicit definition at an index of reag_hue_shard.hue_implicits.</summary>
        public RolledMod HueImplicitDef(int index)
        {
            foreach (ReagentDef r in _catalog.Db.Reagents)
                if (r.Rule == "hue_touch" && index >= 0 && index < r.HueImplicits.Count) return r.HueImplicits[index];
            throw new KeyNotFoundException("no Hue implicit at index " + index);
        }

        /// <summary>Formatted tooltip lines (implicits, affixes, unique mods). Affixes are hidden while unidentified.</summary>
        public List<ItemModLine> GetModLines(ItemInstance item)
        {
            var lines = new List<ItemModLine>();
            if (item.Kind != ItemKind.Equipment) return lines;
            ItemBaseDef b = _catalog.GetBase(item);
            if (item.HueImplicit != null)
            {
                RolledMod hm = HueImplicitDef(item.HueImplicit.Tier);
                lines.Add(new ItemModLine { Origin = ItemModOrigin.HueImplicit, Text = Format(hm.Text, item.HueImplicit.Values) });
            }
            else AddRolledModLines(lines, ItemModOrigin.Implicit, b.Implicits, Flatten(item.Implicits));
            if (!item.Identified) return lines;
            if (item.GivenMods != null)
                foreach (StatMod m in item.GivenMods)
                    lines.Add(new ItemModLine { Origin = ItemModOrigin.Implicit, Text = (m.Value < 0 ? "" : "+") + m.Value.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture) + " " + _catalog.Db.Stats.Get(m.Stat).Name });
            foreach (AffixRoll r in item.Affixes)
            {
                AffixDef a = _catalog.Db.Affixes.Get(r.AffixId);
                lines.Add(new ItemModLine
                {
                    Origin = a.Type == "prefix" ? ItemModOrigin.Prefix : ItemModOrigin.Suffix,
                    Text = Format(a.Text, r.Values),
                    AffixId = a.Id,
                    Tier = r.Tier,
                });
            }
            if (item.UniqueMods != null && item.UniqueId != null)
                AddRolledModLines(lines, ItemModOrigin.Unique, _catalog.Db.Uniques.Get(item.UniqueId).Mods, item.UniqueMods.Values);
            return lines;
        }

        private static List<double> Flatten(List<AffixRoll> rolls)
        {
            var l = new List<double>();
            foreach (AffixRoll r in rolls) l.Add(r.Values.Count > 0 ? r.Values[0] : 0);
            return l;
        }

        // DATA_SCHEMA 1.1: an empty text merges into the next line ({lo}/{hi} or {0}/{1} pair).
        private static void AddRolledModLines(List<ItemModLine> lines, ItemModOrigin origin, List<RolledMod> defs, List<double> values)
        {
            var pending = new List<double>();
            for (int i = 0; i < defs.Count && i < values.Count; i++)
            {
                pending.Add(values[i]);
                if (string.IsNullOrEmpty(defs[i].Text)) continue;
                lines.Add(new ItemModLine { Origin = origin, Text = Format(defs[i].Text, pending) });
                pending = new List<double>();
            }
        }

        /// <summary>Fills <c>{0}</c>, <c>{1}</c>, <c>{lo}</c>, <c>{hi}</c> placeholders with values.</summary>
        public static string Format(string text, IReadOnlyList<double> values)
        {
            if (string.IsNullOrEmpty(text)) return string.Empty;
            string s = text;
            if (values.Count > 0) s = s.Replace("{lo}", Num(values[0]));
            if (values.Count > 1) s = s.Replace("{hi}", Num(values[1]));
            for (int i = 0; i < values.Count; i++) s = s.Replace("{" + i + "}", Num(values[i]));
            return s;
        }

        private static string Num(double v) => v.ToString(Math.Abs(v - Math.Round(v)) < 1e-9 ? "0" : "0.0", CultureInfo.InvariantCulture);
    }
}

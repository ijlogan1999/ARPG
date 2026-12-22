using System;
using System.Collections.Generic;
using System.Globalization;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>How a line of a description is meant.</summary>
    public enum TextTone
    {
        /// <summary>Plain.</summary>
        Normal,
        /// <summary>Of little weight.</summary>
        Dim,
        /// <summary>A bonus of the item.</summary>
        Bonus,
        /// <summary>A bonus of the Hue.</summary>
        Eldritch,
        /// <summary>Better, or allowed.</summary>
        Good,
        /// <summary>Worse, or not allowed.</summary>
        Bad,
        /// <summary>Flavour text.</summary>
        Flavor,
        /// <summary>A rule between sections (no text).</summary>
        Divider,
    }

    /// <summary>One line of a description.</summary>
    public sealed class TextLine
    {
        /// <summary>The words.</summary>
        public string Text;
        /// <summary>The meaning.</summary>
        public TextTone Tone;
        /// <summary>Extra detail on demand (affix kind and tier), or null.</summary>
        public string Detail;
    }

    /// <summary>Writes the tooltips of items (UI_SPEC 4.8), with what would change if the item were worn.</summary>
    public sealed class ItemDescriber
    {
        // Lower is better for these.
        private static readonly string[] Reversed = { "_delay", "_cost", "damage_taken" };
        private readonly ItemCatalog _catalog;
        private readonly ItemStatCalculator _stats;
        private readonly PlayerItems _items;
        private readonly Func<int> _level;

        /// <summary>Creates a describer for one character.</summary>
        public ItemDescriber(ItemCatalog catalog, PlayerItems items, Func<int> level)
        {
            _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            _items = items ?? throw new ArgumentNullException(nameof(items));
            _level = level ?? throw new ArgumentNullException(nameof(level));
            _stats = new ItemStatCalculator(catalog);
        }

        /// <summary>Every line under the name.</summary>
        public List<TextLine> Describe(ItemInstance item)
        {
            var l = new List<TextLine>();
            GameDatabase db = _catalog.Db;
            switch (item.Kind)
            {
                case ItemKind.Equipment: Equipment(l, item); break;
                case ItemKind.Tonic: Tonic(l, db.Tonics.Get(item.DefinitionId), item); break;
                case ItemKind.Reagent:
                    ReagentDef r = db.Reagents.Get(item.DefinitionId);
                    Add(l, "Reagent", TextTone.Dim);
                    Add(l, r.Text);
                    Flavor(l, r.Flavor);
                    Add(l, "Right click, then click an item to use it on.", TextTone.Dim);
                    break;
                case ItemKind.Rite: Rite(l, db.Rites.Get(item.DefinitionId)); break;
                case ItemKind.Glyph: Glyph(l, db.Glyphs.Get(item.DefinitionId)); break;
                default: Add(l, "Quest item", TextTone.Dim); break;
            }
            return l;
        }

        /// <summary>What changes when the item is worn instead of what is in its slot (empty when it cannot be compared).</summary>
        public List<TextLine> Compare(ItemInstance item)
        {
            var l = new List<TextLine>();
            if (item == null || item.Kind != ItemKind.Equipment || !item.Identified) return l;
            EquipmentSlot? slot = _items.Equipment.DefaultSlotFor(item);
            if (slot == null || _items.Equipment.Get(slot.Value) == item) return l;
            ItemInstance worn = _items.Equipment.Get(slot.Value);
            ItemProperties a = _stats.Compute(worn), b = _stats.Compute(item);
            double before = DamagePerSecond(a.Weapon), after = DamagePerSecond(b.Weapon);
            if (Math.Abs(before - after) > 0.05)
                Add(l, "Weapon damage per second " + N(before) + " → " + N(after), after > before ? TextTone.Good : TextTone.Bad);
            var change = new Dictionary<string, double>(StringComparer.Ordinal);
            var order = new List<string>();
            foreach ((ItemProperties p, int sign) in new[] { (b, 1), (a, -1) })
                foreach (StatModifier m in p.Modifiers)
                {
                    string key = m.Stat + (m.Kind == ModifierKind.Flat ? "" : "%");
                    if (!change.TryGetValue(key, out double v)) order.Add(key);
                    change[key] = v + sign * m.Value;
                }
            foreach (string key in order)
            {
                double v = change[key];
                if (Math.Abs(v) < 0.005) continue;
                string stat = key.TrimEnd('%');
                bool better = v > 0 != Array.Exists(Reversed, stat.Contains);
                Add(l, _catalog.Db.Stats.Get(stat).Name + " " + (v > 0 ? "+" : "−") + N(Math.Abs(v)) + (key.EndsWith("%", StringComparison.Ordinal) || stat.EndsWith("_pct", StringComparison.Ordinal) ? "%" : ""),
                    better ? TextTone.Good : TextTone.Bad);
            }
            return l;
        }

        /// <summary>Average damage of a weapon per second, before the character's own bonuses.</summary>
        public static double DamagePerSecond(WeaponProperties w) =>
            w == null || w.IsSpellWeapon ? 0 : (w.MinDamage.Total + w.MaxDamage.Total) / 2 * w.AttacksPerSecond;

        private void Equipment(List<TextLine> l, ItemInstance item)
        {
            ItemBaseDef b = _catalog.GetBase(item);
            Add(l, Capital(b.ItemClass) + (b.Hands == 2 ? ", two hands" : ""), TextTone.Dim);
            ItemProperties p = _stats.Compute(item);
            WeaponProperties w = p.Weapon;
            if (w != null && !w.IsSpellWeapon)
            {
                foreach (DamageType t in (DamageType[])Enum.GetValues(typeof(DamageType)))
                    if (w.MaxDamage[t] > 0)
                        Add(l, t + " damage: " + N(Math.Round(w.MinDamage[t])) + "–" + N(Math.Round(w.MaxDamage[t])), t == DamageType.Eldritch ? TextTone.Eldritch : TextTone.Normal);
                Add(l, "Attacks per second: " + w.AttacksPerSecond.ToString("0.00", CultureInfo.InvariantCulture));
                Add(l, "Critical chance: " + N(w.CritChancePct) + "%");
                if (w.Chambers > 0) Add(l, "Rounds: " + w.Chambers + ", reload " + N(w.ReloadTimeS) + " s");
            }
            if (p.Armour > 0) Add(l, "Armour: " + N(p.Armour));
            if (p.Evasion > 0) Add(l, "Evasion: " + N(p.Evasion));
            if (p.Ward > 0) Add(l, "Ward: " + N(p.Ward));
            Requirements(l, item, b);
            List<ItemModLine> mods = _stats.GetModLines(item);
            ItemModOrigin? section = null;
            foreach (ItemModLine m in mods)
            {
                bool inherent = m.Origin == ItemModOrigin.Implicit || m.Origin == ItemModOrigin.HueImplicit;
                bool wasInherent = section == ItemModOrigin.Implicit || section == ItemModOrigin.HueImplicit;
                if (section == null || inherent != wasInherent) Divide(l);
                section = m.Origin;
                AffixDef affix = m.AffixId != null ? _catalog.Db.Affixes.Get(m.AffixId) : null;
                l.Add(new TextLine
                {
                    Text = m.Text,
                    Tone = m.Origin == ItemModOrigin.HueImplicit || (affix != null && affix.Eldritch) ? TextTone.Eldritch : inherent ? TextTone.Normal : TextTone.Bonus,
                    Detail = affix == null ? null : (affix.Type == "prefix" ? "prefix" : "suffix") + ", tier " + m.Tier,
                });
            }
            if (!item.Identified) { Divide(l); Add(l, "Unidentified. Use a Jeweller's Loupe or ask Mr. Pell.", TextTone.Bad); }
            UniqueDef u = _catalog.GetUnique(item);
            if (u != null && item.Identified) Flavor(l, u.Flavor);
            Divide(l);
            Add(l, "Item level " + item.ItemLevel, TextTone.Dim);
        }

        private void Requirements(List<TextLine> l, ItemInstance item, ItemBaseDef b)
        {
            var parts = new List<string>();
            if (b.LevelReq > 1) parts.Add("level " + b.LevelReq);
            foreach (string a in new[] { "str", "dex", "int" })
            {
                int need = ItemCatalog.AttrReq(b, a);
                if (need > 0) parts.Add(need + " " + _catalog.Db.Stats.Get(a).Name);
            }
            if (parts.Count == 0) return;
            EquipOutcome o = _items.Equipment.CheckRequirements(item, _level());
            Add(l, "Requires " + string.Join(", ", parts), o == EquipOutcome.LevelTooLow || o == EquipOutcome.AttributesTooLow ? TextTone.Bad : TextTone.Dim);
        }

        private void Tonic(List<TextLine> l, TonicBaseDef t, ItemInstance item)
        {
            Add(l, "Tonic", TextTone.Dim);
            TonicBaseRecover r = t.Recover;
            string over = t.DurationS > 0 ? " over " + N(t.DurationS) + " s" : "";
            if (r.LifePctOfMax > 0) Add(l, "Restores " + N(r.LifePctOfMax.Value) + "% of Life" + over);
            if (r.WillPctOfMax > 0) Add(l, "Restores " + N(r.WillPctOfMax.Value) + "% of Will" + over);
            if (r.Sanity > 0) Add(l, "Restores " + N(r.Sanity.Value) + " Sanity" + over);
            if (r.SanityInstant > 0) Add(l, "Restores " + N(r.SanityInstant.Value) + " Sanity at once");
            Add(l, "Uses " + t.ChargesPerUse + " of " + t.MaxCharges + " charges. Kills refill it.");
            if (t.SideEffect != null) Add(l, t.SideEffect.Text, TextTone.Bad);
            foreach (AffixRoll a in item.Affixes) Add(l, ItemStatCalculator.Format(_catalog.Db.TonicAffixes.Get(a.AffixId).Text, a.Values), TextTone.Bonus);
        }

        private void Rite(List<TextLine> l, RiteDef r)
        {
            Add(l, "Rite of the " + _catalog.Db.Classes.Get(r.ClassId).Name, TextTone.Dim);
            Add(l, string.Join(", ", r.Tags.ConvertAll(Words)), TextTone.Dim);
            Add(l, r.Description);
            Add(l, "Cost: " + (r.Use.CostWill > 0 ? N(r.Use.CostWill) + " Will" : r.Use.CostWillPerS > 0 ? N(r.Use.CostWillPerS.Value) + " Will per second" : "none")
                + (r.Use.CostSanity > 0 ? ", " + N(r.Use.CostSanity) + " Sanity" : ""));
            if (r.Use.CooldownS > 0) Add(l, "Cooldown: " + N(r.Use.CooldownS) + " s");
            if (r.UnlockLevel > 1) Add(l, "Requires level " + r.UnlockLevel, _level() < r.UnlockLevel ? TextTone.Bad : TextTone.Dim);
            if (r.Insight.Count > 0) Divide(l);
            foreach (RiteInsight i in r.Insight) Add(l, Capital(i.SanityState) + ": " + i.Text, TextTone.Eldritch);
        }

        private static void Glyph(List<TextLine> l, GlyphDef g)
        {
            Add(l, "Glyph, sits in a Rite's socket", TextTone.Dim);
            Add(l, g.EffectText);
            if (g.CostMultPct != 0) Add(l, "Cost: " + (g.CostMultPct > 0 ? "+" : "−") + N(Math.Abs(g.CostMultPct)) + "%", g.CostMultPct > 0 ? TextTone.Bad : TextTone.Good);
            Add(l, "Fits Rites with: " + string.Join(", ", g.AllowedTags.ConvertAll(Words)), TextTone.Dim);
        }

        private static void Add(List<TextLine> l, string text, TextTone tone = TextTone.Normal)
        {
            if (!string.IsNullOrEmpty(text)) l.Add(new TextLine { Text = text, Tone = tone });
        }

        private static void Divide(List<TextLine> l)
        {
            if (l.Count > 0 && l[l.Count - 1].Tone != TextTone.Divider) l.Add(new TextLine { Text = "", Tone = TextTone.Divider });
        }

        private static void Flavor(List<TextLine> l, string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            Divide(l);
            Add(l, text, TextTone.Flavor);
        }

        private static string N(double v) => v.ToString("0.##", CultureInfo.InvariantCulture);

        /// <summary>An id such as <c>ground_effect</c> as words.</summary>
        public static string Words(string id) => id.Replace('_', ' ');

        /// <summary>An id as words with a capital.</summary>
        public static string Capital(string id) => char.ToUpperInvariant(id[0]) + Words(id).Substring(1);
    }
}

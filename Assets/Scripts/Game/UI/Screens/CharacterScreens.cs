using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Attributes, pools, defences and what each number is made of (UI_SPEC 4.7).</summary>
    public sealed class CharacterScreen : UiScreen
    {
        private static readonly string[] Offence = { "accuracy", "attack_speed_pct", "cast_speed_pct", "crit_chance_pct", "crit_multiplier_pct", "damage_pct", "area_of_effect_pct" };
        private static readonly string[] Defence = { "armour", "evasion", "max_ward", "block_chance_pct", "life_regen_per_sec", "poise" };
        private static readonly string[] Mind = { "sanity_resistance_pct", "sanity_bonus_effect_pct", "sanity_regen_per_sec", "sanity_cost_pct" };
        private static readonly string[] Other = { "movement_speed_pct", "will_regen_pct", "cooldown_recovery_pct", "item_rarity_pct", "tonic_effect_pct" };
        private VisualElement _page;

        public override ScreenSide Side => ScreenSide.Left;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Character", 520);
            panel.AddToClassList("ds-left");
            root.Add(panel);
            var p = Session.Player;
            Ui.Label(panel, Session.CharacterName, "ds-heading", "ds-centre-text");
            Ui.Label(panel, Session.Db.Classes.Get(p.ClassId).Name + ", level " + p.Level, "ds-faint", "ds-centre-text");
            VisualElement attributes = Ui.Box(panel, "ds-spread", "ds-gap");
            foreach (string a in new[] { "str", "dex", "int" })
            {
                string id = a;
                VisualElement v = Ui.Box(attributes, "ds-grow");
                Ui.Label(v, p.Stats.GetInt(a).ToString(), "ds-heading", "ds-centre-text");
                Ui.Label(v, Session.Db.Stats.Get(a).Name, "ds-faint", "ds-centre-text");
                Owner.Hover(v, box => Explain(box, id));
            }
            Ui.Rule(panel);
            Pool(panel, "Life", p.Life);
            Pool(panel, "Will", p.Will);
            if (p.Ward.Max > 0) Pool(panel, "Ward", p.Ward);
            Pool(panel, "Sanity", p.Sanity);
            Ui.Rule(panel);
            VisualElement tabs = Ui.Box(panel);
            _page = Ui.Box(panel);
            _page.style.minHeight = 330;
            Ui.Tabs(tabs, new[] { "Offence", "Defence", "Sanity", "Other" }, Show);
        }

        private void Show(int tab)
        {
            Owner.HideTooltip();
            _page.Clear();
            foreach (string stat in tab == 0 ? Offence : tab == 1 ? Defence : tab == 2 ? Mind : Other)
                if (Session.Db.Stats.Contains(stat)) Row(stat);
            if (tab == 0)
                for (int i = 0; i < RitePanel.SlotCount; i++)
                {
                    RiteDef rite = Session.Skills.Panel.RiteAt(i);
                    if (rite == null) continue;
                    SkillInstance now = Session.Skills.Resolve(i);
                    double most = 0;
                    foreach (ResolvedPayload x in now.Payloads.Values) most = Math.Max(most, (x.DamageMin.Total + x.DamageMax.Total) / 2);
                    Line(rite.Name, most > 0 ? most.ToString("0") + " a hit" : "–");
                }
            if (tab == 1)
                foreach (string type in new[] { "fire", "cold", "lightning", "eldritch" })
                    Line(ItemDescriber.Capital(type) + " resistance", Session.Player.Stats.GetEffectiveResistance(type).ToString("0") + "%");
        }

        private static void Pool(VisualElement parent, string name, Resource r)
        {
            VisualElement row = Ui.Box(parent, "ds-spread");
            Ui.Label(row, name);
            Ui.Label(row, r.Current.ToString("0") + " / " + r.Max.ToString("0"));
        }

        private VisualElement Line(string name, string value)
        {
            VisualElement row = Ui.Box(_page, "ds-spread");
            Ui.Label(row, name);
            Ui.Label(row, value, "ds-right-text");
            return row;
        }

        private void Row(string stat)
        {
            string suffix = stat.EndsWith("_pct", StringComparison.Ordinal) ? "%" : "";
            Owner.Hover(Line(Session.Db.Stats.Get(stat).Name, Session.Player.Stats.Get(stat).ToString("0.##") + suffix), box => Explain(box, stat));
        }

        // Where a number comes from: base, then every bonus with its source.
        private void Explain(VisualElement box, string stat)
        {
            StatDef def = Session.Db.Stats.Get(stat);
            Ui.Label(box, def.Name, "ds-tooltip-name");
            Ui.Label(box, def.Description, "ds-faint", "ds-small");
            Ui.Rule(box);
            double b = Session.Player.Stats.GetBase(stat);
            if (Math.Abs(b) > 0.001) Ui.Label(box, "Base " + b.ToString("0.##"));
            foreach (StatModifier m in Session.Player.Stats.ModifiersOf(stat))
                Ui.Label(box, (m.Value >= 0 ? "+" : "−") + Math.Abs(m.Value).ToString("0.##") + (m.Kind == ModifierKind.Flat ? "" : "% " + m.Kind.ToString().ToLowerInvariant()) + "  " + SourceName(m.Source));
        }

        private string SourceName(string source)
        {
            foreach (var worn in Session.Items.Equipment.All())
                if (worn.Value.InstanceId == source) return Session.Catalog.DisplayName(worn.Value);
            int colon = source?.IndexOf(':') ?? -1;
            string node = colon >= 0 ? source.Substring(colon + 1) : source;
            if (node != null && Session.Db.Nodes.Contains(node)) return Session.Db.Nodes.Get(node).Name;
            return string.IsNullOrEmpty(source) ? "" : ItemDescriber.Capital(node);
        }
    }

    /// <summary>Six Rites with three sockets each, and the Rites and Glyphs carried (UI_SPEC 4.5).</summary>
    public sealed class RiteScreen : UiScreen
    {
        private ItemInstance _picked;
        private int _slot = -1;

        public override ScreenSide Side => ScreenSide.Left;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Rites", 860);
            panel.AddToClassList("ds-left");
            root.Add(panel);
            RitePanel rites = Session.Skills.Panel;
            bool locked = rites.SwapLocked;
            Ui.Label(panel, locked ? "You cannot change Rites while enemies are near."
                : _picked != null ? "Now click where it goes: " + Session.Catalog.DisplayName(_picked)
                : _slot >= 0 ? "Click another slot to swap." : "Click a Rite or Glyph below, then a slot or socket. Click two slots to swap them.",
                locked ? "ds-bad" : "ds-faint", "ds-centre-text");
            for (int i = 0; i < RitePanel.SlotCount; i++) SlotRow(panel, i, locked);
            Ui.Label(panel, "Carried", "ds-heading");
            ScrollView list = Ui.Scroll(panel, 250);
            int found = 0;
            foreach (GridPlacement p in Session.Items.Inventory.Items)
            {
                ItemInstance item = p.Item;
                if (item.Kind != ItemKind.Rite && item.Kind != ItemKind.Glyph) continue;
                found++;
                Button b = Ui.Button(list, "", () => { _picked = _picked == item ? null : item; _slot = -1; Rebuild(); }, "ds-list-button");
                b.name = "carried-" + item.DefinitionId;
                b.EnableInClassList("ds-on", _picked == item);
                b.SetEnabled(!locked);
                VisualElement row = Ui.Box(b, "ds-row");
                VisualElement tile = Ui.Box(row);
                tile.style.width = tile.style.height = 34;
                tile.style.marginRight = 12;
                tile.Add(Icon.For(item, Session.Db));
                Ui.Label(row, Session.Catalog.DisplayName(item)).style.color = Ui.RarityColor(item);
                b.RegisterCallback<PointerEnterEvent>(_ => Owner.ShowItem(b, item));
                b.RegisterCallback<PointerLeaveEvent>(_ => Owner.HideTooltip());
            }
            if (found == 0) Ui.Label(list, "You carry no spare Rites or Glyphs. Mr. Pell and Mr. Penhallow sell both.", "ds-faint");
        }

        private void SlotRow(VisualElement panel, int slot, bool locked)
        {
            RiteDef rite = Session.Skills.Panel.RiteAt(slot);
            VisualElement row = Ui.Box(panel, "ds-row");
            Ui.Label(row, Owner.Input.KeyName("rite_slot_" + (slot + 1)), "ds-faint").style.width = 64;
            Button b = Ui.Button(row, "", () => ClickSlot(slot), "ds-list-button", "ds-grow");
            b.name = "rite-slot-" + slot;
            b.EnableInClassList("ds-on", _slot == slot || (_picked != null && _picked.Kind == ItemKind.Rite));
            b.SetEnabled(!locked);
            VisualElement inside = Ui.Box(b, "ds-row");
            VisualElement tile = Ui.Box(inside);
            tile.style.width = tile.style.height = 40;
            tile.style.marginRight = 12;
            tile.Add(new Icon(Icon.Id(rite), Icon.ColorOf(rite)));
            Ui.Label(inside, rite != null ? rite.Name : "Empty", rite != null ? "ds-plain" : "ds-faint");
            if (rite != null)
            {
                SkillInstance now = Session.Skills.Resolve(slot);
                if (now.ActiveInsightTier > 0) Ui.Label(inside, "   Insight", "ds-hue", "ds-small");
                ItemInstance item = Session.Skills.Panel.RiteItemAt(slot);
                Owner.Hover(b, box =>
                {
                    Ui.Label(box, rite.Name, "ds-tooltip-name").style.color = Ui.RarityColor(item);
                    GameUi.Lines(box, Session.Describer.Describe(item));
                    Ui.Rule(box);
                    Hud.RiteNumbers(box, now);
                });
            }
            for (int k = 0; k < RitePanel.SocketCount; k++) Socket(row, slot, k, locked);
        }

        private void Socket(VisualElement row, int slot, int socket, bool locked)
        {
            GlyphDef glyph = Session.Skills.Panel.GlyphAt(slot, socket);
            var v = new VisualElement { name = "socket-" + slot + "-" + socket };
            v.AddToClassList("ds-slot");
            v.style.width = v.style.height = 50;
            v.style.marginLeft = 6;
            row.Add(v);
            bool active = Session.Skills.Panel.IsGlyphActive(slot, socket);
            if (glyph != null) v.Add(new Icon("glyph", active ? Ui.Rgb(0x8FC7B8) : Ui.Bad));
            if (_picked != null && _picked.Kind == ItemKind.Glyph)
                v.Border(Session.Skills.Panel.CanSetGlyph(slot, socket, _picked.DefinitionId) == RitePanelResult.Ok ? Ui.Good : Ui.LineDim);
            Owner.Hover(v, box =>
            {
                if (glyph == null) { Ui.Label(box, "Empty socket", "ds-faint"); return; }
                Ui.Label(box, glyph.Name, "ds-tooltip-name");
                GameUi.Lines(box, Session.Describer.Describe(Session.Skills.Panel.GlyphItemAt(slot, socket)));
                if (!active) Ui.Label(box, "It does nothing for this Rite.", "ds-bad");
                Ui.Label(box, "Click to take it out.", "ds-faint");
            });
            if (locked) return;
            v.RegisterCallback<PointerDownEvent>(_ =>
            {
                if (_picked != null && _picked.Kind == ItemKind.Glyph) Report(Session.SocketGlyph(slot, socket, _picked));
                else if (glyph != null && !Session.TakeGlyph(slot, socket)) Owner.Say("No room in the inventory");
                _picked = null;
                Rebuild();
            });
        }

        private void ClickSlot(int slot)
        {
            if (_picked != null)
            {
                if (_picked.Kind == ItemKind.Rite) Report(Session.SlotRite(slot, _picked));
                else Owner.Say("A Glyph goes into a socket");
                _picked = null;
            }
            else if (_slot < 0) _slot = slot;
            else
            {
                if (_slot != slot) Report(Session.Skills.Panel.SwapSlots(_slot, slot));
                _slot = -1;
            }
            Rebuild();
        }

        private void Report(RitePanelResult r)
        {
            switch (r)
            {
                case RitePanelResult.Ok: break;
                case RitePanelResult.WrongClass: Owner.Say("This Rite belongs to another calling"); break;
                case RitePanelResult.LevelTooLow: Owner.Say("Your level is too low for this Rite"); break;
                case RitePanelResult.GlyphIncompatible: Owner.Say("This Glyph does nothing for that Rite"); break;
                case RitePanelResult.GlyphDuplicate: Owner.Say("That Rite already has this Glyph"); break;
                case RitePanelResult.NoRite: Owner.Say("Put a Rite there first"); break;
                default: Owner.Say("Not possible: " + GameUi.Spaced(r.ToString())); break;
            }
        }
    }
}

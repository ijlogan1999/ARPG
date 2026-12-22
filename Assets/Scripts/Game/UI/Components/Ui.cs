using System;
using System.Collections.Generic;
using DrownedStar.Core.Items;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Small builders for the shared look (classes of Theme.uss) and the colours code has to draw with.</summary>
    public static class Ui
    {
        /// <summary>Plays a sound event of the UI; set by the scene that has sound.</summary>
        public static Action<string> Sound { get; set; }

        public static readonly Color Bg = Rgb(0x0E1A1C), Raised = Rgb(0x16262A), Line = Rgb(0x9A7B45), LineBright = Rgb(0xD9B26A), LineDim = Rgb(0x4E4230),
            Text = Rgb(0xD8CDB4), Dim = Rgb(0x8E8574), Title = Rgb(0xE9DDBE), Good = Rgb(0x8FBF8A), Bad = Rgb(0xD0644A), Hue = Rgb(0xC6FF3A), Safe = Rgb(0xE8A14A);

        /// <summary>A colour from 0xRRGGBB.</summary>
        public static Color Rgb(int hex) => new Color32((byte)(hex >> 16), (byte)(hex >> 8), (byte)hex, 255);

        /// <summary>Adds a label.</summary>
        public static Label Label(VisualElement parent, string text = "", params string[] classes)
        {
            var l = new Label(text) { pickingMode = PickingMode.Ignore, enableRichText = false };
            foreach (string c in classes) l.AddToClassList(c);
            parent.Add(l);
            return l;
        }

        /// <summary>Adds a button.</summary>
        public static Button Button(VisualElement parent, string text, Action onClick, params string[] classes)
        {
            var b = new Button(onClick) { text = text, enableRichText = false, focusable = false };
            b.AddToClassList("ds-button");
            foreach (string c in classes) b.AddToClassList(c);
            b.clicked += () => Sound?.Invoke("sfx_ui_click");
            b.RegisterCallback<PointerEnterEvent>(_ => { if (b.enabledInHierarchy) Sound?.Invoke("sfx_ui_hover"); });
            parent.Add(b);
            return b;
        }

        /// <summary>Adds an element that lets the mouse through.</summary>
        public static VisualElement Box(VisualElement parent, params string[] classes)
        {
            var v = new VisualElement { pickingMode = PickingMode.Ignore };
            foreach (string c in classes) v.AddToClassList(c);
            parent.Add(v);
            return v;
        }

        /// <summary>Adds a scrolling list of a fixed height.</summary>
        public static ScrollView Scroll(VisualElement parent, float height)
        {
            var s = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden, mouseWheelScrollSize = 400 };
            s.style.height = height;
            parent.Add(s);
            return s;
        }

        /// <summary>Adds a thin rule.</summary>
        public static void Rule(VisualElement parent) => Box(parent, "ds-rule");

        /// <summary>Shows or hides without leaving a gap.</summary>
        public static void Show(this VisualElement v, bool on) => v.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;

        /// <summary>True when shown.</summary>
        public static bool IsShown(this VisualElement v) => v.style.display != DisplayStyle.None;

        /// <summary>One colour for all four borders.</summary>
        public static void Border(this VisualElement v, Color c) =>
            v.style.borderLeftColor = v.style.borderRightColor = v.style.borderTopColor = v.style.borderBottomColor = c;

        /// <summary>A row of tabs; <paramref name="onPick"/> runs at once for the first.</summary>
        public static void Tabs(VisualElement parent, IReadOnlyList<string> names, Action<int> onPick, int first = 0)
        {
            VisualElement row = Box(parent, "ds-row");
            var buttons = new List<Button>();
            void Pick(int at)
            {
                for (int i = 0; i < buttons.Count; i++) buttons[i].EnableInClassList("ds-on", i == at);
                onPick(at);
            }
            for (int i = 0; i < names.Count; i++) { int at = i; buttons.Add(Button(row, names[i], () => Pick(at))); }
            Pick(first);
        }

        /// <summary>The class of a description line.</summary>
        public static string ClassOf(TextTone tone)
        {
            switch (tone)
            {
                case TextTone.Dim: return "ds-faint";
                case TextTone.Eldritch: return "ds-hue";
                case TextTone.Good: return "ds-good";
                case TextTone.Bad: return "ds-bad";
                case TextTone.Flavor: return "ds-flavor";
                default: return "ds-plain";
            }
        }

        /// <summary>Colour of an item's name (UI_SPEC 2.2).</summary>
        public static Color RarityColor(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.Reagent: return Rgb(0xC9A97A);
                case ItemKind.QuestItem: return Safe;
                case ItemKind.Rite: return Rgb(0x5FB0A0);
                case ItemKind.Glyph: return Rgb(0x8FC7B8);
            }
            switch (item.Rarity)
            {
                case RarityIds.Magic: return Rgb(0x6E9CFF);
                case RarityIds.Rare: return Rgb(0xF2D54A);
                case RarityIds.Unique: return Rgb(0x9BE35A);
                default: return Rgb(0xD8D4CC);
            }
        }

        /// <summary>A quieter tint of the rarity for borders.</summary>
        public static Color RarityBorder(ItemInstance item) => Color.Lerp(RarityColor(item), Bg, 0.4f);
    }

    /// <summary>A panel with the double deco rule, stepped corners and an optional title.</summary>
    public sealed class DecoPanel : VisualElement
    {
        /// <summary>Creates a panel; the title may be null.</summary>
        public DecoPanel(string title, float width = 0)
        {
            AddToClassList("ds-panel");
            if (width > 0) style.width = width;
            generateVisualContent += Draw;
            if (title == null) return;
            Ui.Label(this, title.ToUpperInvariant(), "ds-title");
            Add(new Star());
        }

        private void Draw(MeshGenerationContext ctx)
        {
            float w = resolvedStyle.width, h = resolvedStyle.height;
            if (w < 40 || h < 40) return;
            Stepped(ctx.painter2D, 3, w, h, Ui.Line);
            Stepped(ctx.painter2D, 8, w, h, Ui.LineDim);
        }

        private static void Stepped(Painter2D p, float inset, float w, float h, Color c)
        {
            const float s = 5;
            float l = inset, t = inset, r = w - inset, b = h - inset;
            p.strokeColor = c;
            p.lineWidth = 1;
            p.BeginPath();
            p.MoveTo(new Vector2(l + 3 * s, t));
            p.LineTo(new Vector2(r - 3 * s, t));
            for (int i = 0; i < 3; i++) { p.LineTo(new Vector2(r - (3 - i) * s, t + (i + 1) * s)); p.LineTo(new Vector2(r - (2 - i) * s, t + (i + 1) * s)); }
            p.LineTo(new Vector2(r, b - 3 * s));
            for (int i = 0; i < 3; i++) { p.LineTo(new Vector2(r - (i + 1) * s, b - (3 - i) * s)); p.LineTo(new Vector2(r - (i + 1) * s, b - (2 - i) * s)); }
            p.LineTo(new Vector2(l + 3 * s, b));
            for (int i = 0; i < 3; i++) { p.LineTo(new Vector2(l + (3 - i) * s, b - (i + 1) * s)); p.LineTo(new Vector2(l + (2 - i) * s, b - (i + 1) * s)); }
            p.LineTo(new Vector2(l, t + 3 * s));
            for (int i = 0; i < 3; i++) { p.LineTo(new Vector2(l + (i + 1) * s, t + (3 - i) * s)); p.LineTo(new Vector2(l + (i + 1) * s, t + (2 - i) * s)); }
            p.ClosePath();
            p.Stroke();
        }
    }

    /// <summary>The game's mark under a title: a rule with an eight-pointed star whose one ray is too long.</summary>
    public sealed class Star : VisualElement
    {
        public Star()
        {
            pickingMode = PickingMode.Ignore;
            style.height = 26;
            style.marginBottom = 8;
            generateVisualContent += ctx =>
            {
                Painter2D p = ctx.painter2D;
                float w = contentRect.width, y = contentRect.height / 2, x = w / 2;
                p.strokeColor = Ui.Line;
                p.lineWidth = 1;
                p.BeginPath();
                p.MoveTo(new Vector2(0, y)); p.LineTo(new Vector2(x - 20, y));
                p.MoveTo(new Vector2(x + 20, y)); p.LineTo(new Vector2(w, y));
                p.Stroke();
                p.strokeColor = Ui.LineBright;
                p.lineWidth = 1.5f;
                p.BeginPath();
                for (int i = 0; i < 8; i++)
                {
                    float a = i * Mathf.PI / 4 + 0.2f, len = i == 6 ? 13 : i % 2 == 0 ? 8 : 5;
                    p.MoveTo(new Vector2(x, y));
                    p.LineTo(new Vector2(x + Mathf.Cos(a) * len, y + Mathf.Sin(a) * len));
                }
                p.Stroke();
            };
        }
    }
}

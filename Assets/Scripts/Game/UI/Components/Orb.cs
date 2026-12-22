using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>A glass orb with liquid; what was just lost drains after a moment, so small hits stay readable.</summary>
    public sealed class Orb : VisualElement
    {
        private readonly Color _deep, _surface;
        private readonly Label _text;
        private float _value = 1, _ghost = 1, _wait, _flash, _second;

        /// <summary>Creates an orb.</summary>
        public Orb(Color deep, Color surface, float size = 150)
        {
            _deep = deep;
            _surface = surface;
            pickingMode = PickingMode.Ignore;
            style.width = style.height = size;
            generateVisualContent += Draw;
            _text = Ui.Label(this, "", "ds-layer", "ds-centre-text");
        }

        /// <summary>Lights the rim for a moment.</summary>
        public void Flash() => _flash = 0.4f;

        /// <summary>Shows a pool; <paramref name="second"/> is drawn as an arc around it (Ward), 0–1.</summary>
        public void Set(double current, double max, float second, float dt)
        {
            float v = max > 0 ? Mathf.Clamp01((float)(current / max)) : 0;
            if (v < _value - 0.001f) _wait = 0.6f;
            _wait -= dt;
            _ghost = v >= _ghost ? v : _wait <= 0 ? Mathf.MoveTowards(_ghost, v, dt * 0.6f) : _ghost;
            _flash = Mathf.Max(0, _flash - dt);
            _value = v;
            _second = Mathf.Clamp01(second);
            _text.text = current.ToString("0") + " / " + max.ToString("0");
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext ctx)
        {
            Painter2D p = ctx.painter2D;
            Vector2 c = contentRect.center;
            float r = contentRect.width / 2 - 8;
            Disc(p, c, r, new Color(0.03f, 0.05f, 0.06f, 0.92f));
            Fill(p, c, r - 2, _ghost, Color.Lerp(_surface, Color.white, 0.45f));
            Fill(p, c, r - 2, _value, _deep);
            Fill(p, c, (r - 2) * 0.86f, _value, new Color(_surface.r, _surface.g, _surface.b, 0.55f));
            p.strokeColor = _flash > 0 ? Ui.Bad : Ui.Line;
            p.lineWidth = 3;
            p.BeginPath(); p.Arc(c, r, 0, 360); p.Stroke();
            p.strokeColor = Ui.LineDim;
            p.lineWidth = 1;
            p.BeginPath(); p.Arc(c, r + 5, 0, 360); p.Stroke();
            if (_second <= 0) return;
            p.strokeColor = Ui.Rgb(0x9FD6D2);
            p.lineWidth = 4;
            p.BeginPath(); p.Arc(c, r + 5, -90, -90 + 360 * _second); p.Stroke();
        }

        private static void Disc(Painter2D p, Vector2 c, float r, Color color)
        {
            p.fillColor = color;
            p.BeginPath(); p.Arc(c, r, 0, 360); p.Fill();
        }

        // The part of a disc below a level.
        private static void Fill(Painter2D p, Vector2 c, float r, float level, Color color)
        {
            if (level <= 0.002f) return;
            if (level >= 0.998f) { Disc(p, c, r, color); return; }
            float a = Mathf.Asin(Mathf.Clamp(1 - 2 * level, -1, 1)) * Mathf.Rad2Deg; // the surface meets the glass here
            p.fillColor = color;
            p.BeginPath();
            p.Arc(c, r, a, 180 - a);
            p.ClosePath();
            p.Fill();
        }
    }

    /// <summary>One slot of the skill bar: picture, cost, key and the cooldown as a dark wedge.</summary>
    public sealed class SkillSlot : VisualElement
    {
        private readonly Icon _icon;
        private readonly Label _key, _cost, _time;
        private readonly VisualElement _shade;
        private float _cooldown;
        private double _longest;

        /// <summary>Creates a slot.</summary>
        public SkillSlot(float size = 58)
        {
            AddToClassList("ds-slot");
            style.width = style.height = size;
            style.marginLeft = style.marginRight = 3;
            _icon = new Icon("empty", Ui.LineDim);
            Add(_icon);
            _shade = Ui.Box(this, "ds-layer");
            _shade.generateVisualContent += DrawShade;
            _key = Corner(true);
            _cost = Corner(false);
            _time = Ui.Label(this, "", "ds-layer", "ds-centre-text");
            _time.style.fontSize = 22;
        }

        /// <summary>The key shown in the corner.</summary>
        public string Key { set => _key.text = value; }

        private Label Corner(bool top)
        {
            Label l = Ui.Label(this);
            l.style.position = Position.Absolute;
            l.style.fontSize = 13;
            l.style.backgroundColor = new Color(0.03f, 0.06f, 0.07f, 0.8f);
            l.style.paddingLeft = l.style.paddingRight = 2;
            if (top) { l.style.left = 0; l.style.top = 0; } else { l.style.right = 0; l.style.bottom = 0; }
            return l;
        }

        /// <summary>Shows a skill.</summary>
        public void Set(string icon, Color color, string cost, bool affordable, double cooldown, bool insight)
        {
            _icon.Set(icon, affordable ? color : Color.Lerp(color, Ui.Bg, 0.6f));
            _cost.text = cost;
            _cost.style.color = affordable ? Ui.Dim : Ui.Bad;
            _longest = cooldown <= 0 ? 0 : System.Math.Max(_longest, cooldown);
            float c = _longest > 0 ? (float)(cooldown / _longest) : 0;
            _time.text = cooldown > 1 ? cooldown.ToString("0") : "";
            this.Border(insight ? Ui.Hue : Ui.LineDim);
            if (Mathf.Approximately(c, _cooldown)) return;
            _cooldown = c;
            _shade.MarkDirtyRepaint();
        }

        private void DrawShade(MeshGenerationContext ctx)
        {
            if (_cooldown <= 0) return;
            Rect r = _shade.contentRect;
            Painter2D p = ctx.painter2D;
            p.fillColor = new Color(0.02f, 0.04f, 0.05f, 0.78f);
            p.BeginPath();
            p.MoveTo(r.center);
            p.Arc(r.center, r.width / 2, -90, -90 + 360 * _cooldown);
            p.ClosePath();
            p.Fill();
        }
    }

    /// <summary>A flat bar with a fill, a ghost of what was lost and marks.</summary>
    public sealed class Bar : VisualElement
    {
        private readonly VisualElement _fill, _ghost;
        private float _shown = -1, _wait; // below 0: nothing was shown yet

        /// <summary>Creates a bar.</summary>
        public Bar(float width, float height, Color color)
        {
            pickingMode = PickingMode.Ignore;
            style.width = width;
            style.height = height;
            style.backgroundColor = new Color(0.03f, 0.05f, 0.06f, 0.9f);
            style.borderLeftWidth = style.borderRightWidth = style.borderTopWidth = style.borderBottomWidth = 1;
            this.Border(Ui.LineDim);
            _ghost = Part(Ui.Title);
            _fill = Part(color);
        }

        /// <summary>Colour of the fill.</summary>
        public Color Color { set => _fill.style.backgroundColor = value; }

        private VisualElement Part(Color c)
        {
            VisualElement v = Ui.Box(this);
            v.style.position = Position.Absolute;
            v.style.left = 0; v.style.top = 0; v.style.bottom = 0;
            v.style.backgroundColor = c;
            return v;
        }

        /// <summary>Adds an engraved mark.</summary>
        public void Mark(float at)
        {
            VisualElement v = Part(Ui.LineBright);
            v.style.left = Length.Percent(at * 100);
            v.style.width = 1;
        }

        /// <summary>Shows a share, 0–1.</summary>
        public void Set(float v, float dt)
        {
            v = Mathf.Clamp01(v);
            if (v >= _shown) { _shown = v; _wait = 0.4f; }
            else if ((_wait -= dt) <= 0) _shown = Mathf.MoveTowards(_shown, v, dt * 0.8f);
            _fill.style.width = Length.Percent(v * 100);
            _ghost.style.width = Length.Percent(_shown * 100);
        }
    }
}

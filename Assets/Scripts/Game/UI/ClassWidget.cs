using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Skills;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>The class resource, drawn (CLASSES.md): ink pips of the Scholar, the Gunfighter's cylinder, the Zealot's ring of candles.</summary>
    public sealed class ClassWidget : VisualElement
    {
        private const float Size = 132, CandleStep = 10;
        private static readonly Color Back = new Color32(0x0E, 0x1A, 0x1D, 225), Empty = new Color32(0x2A, 0x38, 0x3A, 255), Rim = new Color32(0x9A, 0x7B, 0x45, 255),
            Hue = new Color32(0xC6, 0xFF, 0x3A, 255), Brass = new Color32(0xD9, 0xB2, 0x5E, 255), Flame = new Color32(0xFF, 0xB4, 0x4A, 255), Wax = new Color32(0xD8, 0xCD, 0xB4, 255);
        private readonly SkillRuntime _skills;
        private readonly Label _count;
        private int _shown = -1;

        /// <summary>Creates the widget for a class.</summary>
        public ClassWidget(SkillRuntime skills)
        {
            _skills = skills;
            name = "class-widget";
            pickingMode = PickingMode.Ignore;
            style.width = Size;
            style.height = Size;
            _count = new Label { pickingMode = PickingMode.Ignore };
            _count.style.position = Position.Absolute;
            _count.style.left = 0; _count.style.right = 0; _count.style.top = Size / 2 - 14;
            _count.style.unityTextAlign = TextAnchor.MiddleCenter;
            _count.style.fontSize = 20;
            Add(_count);
            generateVisualContent += Draw;
        }

        /// <summary>Redraws when the resource changed.</summary>
        public void Refresh()
        {
            int state;
            if (_skills.Marginalia != null)
            {
                state = _skills.Marginalia.Stacks * 100 + _skills.Marginalia.MaxStacks;
                _count.text = _skills.Marginalia.Stacks + "/" + _skills.Marginalia.MaxStacks;
            }
            else if (_skills.Fervour != null)
            {
                state = (int)(_skills.Fervour.Value * 2);
                _count.text = _skills.Fervour.Value.ToString("0");
            }
            else if (_skills.Chambers != null)
            {
                FirearmChambers c = _skills.Chambers;
                state = c.Rounds * 1000 + c.Capacity + (c.IsReloading ? 500000 + (int)(c.ReloadRemaining * 60) * 1000000 % 1000000000 : 0);
                _count.text = c.IsReloading ? "..." : c.Rounds.ToString();
            }
            else state = 0;
            if (state == _shown) return;
            _shown = state;
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext context)
        {
            Painter2D p = context.painter2D;
            var centre = new Vector2(Size / 2, Size / 2);
            Dot(p, centre, Size / 2 - 1, Back, Rim, 2);
            if (_skills.Marginalia != null) DrawPips(p, centre);
            else if (_skills.Fervour != null) DrawCandles(p, centre);
            else if (_skills.Chambers != null) DrawCylinder(p, centre);
        }

        private void DrawPips(Painter2D p, Vector2 centre)
        {
            const int most = 6;
            for (int i = 0; i < most; i++)
            {
                Vector2 at = centre + Around(i, most) * 44;
                bool lit = i < _skills.Marginalia.Stacks, open = i < _skills.Marginalia.MaxStacks;
                if (lit) // an ink blot: one big drop and three small ones
                {
                    Dot(p, at, 11, Hue, Hue, 0);
                    for (int k = 0; k < 3; k++) Dot(p, at + Around(k * 2 + i, 6) * 12, 3.2f, Hue, Hue, 0);
                }
                else Dot(p, at, open ? 9 : 4, Empty, open ? Rim : Empty, open ? 1.5f : 0);
            }
        }

        private void DrawCylinder(Painter2D p, Vector2 centre)
        {
            FirearmChambers c = _skills.Chambers;
            int many = Mathf.Max(1, c.Capacity);
            float dot = many <= 8 ? 14 : 5;
            for (int i = 0; i < many; i++)
            {
                bool loaded = i < c.Rounds, marked = c.ActiveInscription != null && i < c.InscribedCount; // the last rounds left are the Inscribed ones
                Dot(p, centre + Around(i, many) * 42, dot, loaded ? marked ? Hue : Brass : Empty, Rim, 1.5f);
            }
            if (!c.IsReloading) return;
            float done = 1 - (float)(c.ReloadRemaining / System.Math.Max(1e-3, c.ReloadTimeS));
            p.strokeColor = Wax;
            p.lineWidth = 5;
            p.BeginPath();
            p.Arc(centre, Size / 2 - 4, -90, -90 + 360 * Mathf.Clamp01(done));
            p.Stroke();
        }

        private void DrawCandles(Painter2D p, Vector2 centre)
        {
            Fervour f = _skills.Fervour;
            int many = Mathf.CeilToInt((float)f.Max / CandleStep), ready = Mathf.CeilToInt((float)f.TestifyMinimum / CandleStep);
            for (int i = 0; i < many; i++)
            {
                Vector2 out_ = Around(i, many), at = centre + out_ * 40;
                bool lit = f.Value >= (i + 1) * CandleStep;
                p.strokeColor = i < ready ? Wax : Rim;
                p.lineWidth = 7;
                p.BeginPath();
                p.MoveTo(at - out_ * 8);
                p.LineTo(at + out_ * 5);
                p.Stroke();
                if (lit) Dot(p, at + out_ * 12, 6, Flame, Flame, 0);
            }
        }

        // Clockwise from the top.
        private static Vector2 Around(int i, int of)
        {
            float a = Mathf.PI * 2 * i / of;
            return new Vector2(Mathf.Sin(a), -Mathf.Cos(a));
        }

        private static void Dot(Painter2D p, Vector2 at, float radius, Color fill, Color line, float width)
        {
            p.fillColor = fill;
            p.BeginPath();
            p.Arc(at, radius, 0, 360);
            p.ClosePath();
            p.Fill();
            if (width <= 0) return;
            p.strokeColor = line;
            p.lineWidth = width;
            p.Stroke();
        }
    }
}

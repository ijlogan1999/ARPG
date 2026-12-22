using System.Collections.Generic;
using System.Globalization;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// Line icons drawn in code from tiny paths on a 0–100 field: M x y, L x y, C x y r (circle), Z (close).
    /// They stand in until rendered thumbnails of every item exist.
    /// </summary>
    public sealed class Icon : VisualElement
    {
        private static readonly Dictionary<string, string> Paths = new Dictionary<string, string>
        {
            ["revolver"] = "M 8 34 L 62 34 L 62 46 L 8 46 Z M 62 30 L 82 30 L 82 52 L 92 82 L 76 86 L 68 54 L 62 54 Z C 58 47 9 M 62 60 L 72 66",
            ["shotgun"] = "M 4 40 L 60 40 M 4 47 L 60 47 M 4 40 L 4 47 M 60 36 L 74 38 L 96 58 L 92 70 L 70 54 L 60 52 Z M 62 56 L 68 62",
            ["tommy_gun"] = "M 4 42 L 30 42 M 30 36 L 70 36 L 70 50 L 30 50 Z M 70 42 L 96 48 L 94 62 L 70 50 C 44 62 12 M 62 50 L 68 72 L 60 72 L 55 50",
            ["rifle"] = "M 2 44 L 58 44 M 58 40 L 74 42 L 98 54 L 96 66 L 70 52 L 40 50 L 40 44 M 60 52 L 66 58",
            ["ritual_dagger"] = "M 50 6 L 58 24 L 53 60 L 47 60 L 42 24 Z M 34 60 L 66 60 M 47 60 L 47 84 L 53 84 L 53 60 C 50 90 5",
            ["walking_cane"] = "M 46 24 L 46 94 M 52 24 L 52 94 M 46 94 L 52 94 M 46 24 L 40 10 L 58 10 L 52 24",
            ["sceptre"] = "M 47 34 L 47 94 L 53 94 L 53 34 C 50 22 13 M 50 4 L 50 40 M 34 22 L 66 22",
            ["brass_knuckles"] = "C 22 42 10 C 40 36 10 C 59 36 10 C 77 42 10 M 16 54 L 30 70 L 68 70 L 84 54",
            ["cudgel"] = "M 44 94 L 40 20 L 46 8 L 56 8 L 62 20 L 56 94 Z M 42 34 L 60 34 M 42 46 L 59 46",
            ["maul"] = "M 26 8 L 74 8 L 74 36 L 26 36 Z M 46 36 L 46 94 L 54 94 L 54 36 M 34 8 L 34 36 M 66 8 L 66 36",
            ["tome"] = "M 18 12 L 78 12 L 78 82 L 18 82 Z M 18 82 L 24 90 L 82 90 L 82 18 L 78 12 M 28 12 L 28 82 C 53 44 12 M 53 32 L 53 56",
            ["lantern"] = "M 32 30 L 68 30 L 74 84 L 26 84 Z M 38 30 L 42 18 L 58 18 L 62 30 C 50 10 7 M 50 46 L 57 62 L 50 72 L 43 62 Z",
            ["hatch_shield"] = "C 50 50 38 C 50 50 28 C 50 50 8 M 50 58 L 50 78 M 58 50 L 78 50 M 50 42 L 50 22 M 42 50 L 22 50",
            ["reliquary"] = "M 22 42 L 50 14 L 78 42 L 78 86 L 22 86 Z M 22 42 L 78 42 M 50 50 L 50 76 M 40 60 L 60 60",
            ["bandolier"] = "M 14 14 L 28 8 L 88 78 L 76 90 Z M 28 30 L 40 20 M 42 46 L 54 36 M 56 62 L 68 52",
            ["head_armour"] = "M 26 54 L 30 22 L 50 26 L 70 22 L 74 54 M 6 60 L 26 54 L 74 54 L 94 60 L 74 68 L 26 68 Z M 28 44 L 72 44",
            ["body_armour"] = "M 30 10 L 44 10 L 50 22 L 56 10 L 70 10 L 92 28 L 82 44 L 74 38 L 74 92 L 26 92 L 26 38 L 18 44 L 8 28 Z M 50 22 L 50 92",
            ["hands_armour"] = "M 28 92 L 28 56 L 14 42 L 20 34 L 32 44 L 32 14 L 42 14 L 44 40 L 48 8 L 58 10 L 56 40 L 66 16 L 74 20 L 68 60 L 68 92 Z M 28 78 L 68 78",
            ["feet_armour"] = "M 30 8 L 58 8 L 58 56 L 88 72 L 90 86 L 28 86 Z M 28 78 L 90 78 M 32 22 L 58 22",
            ["belt"] = "M 4 38 L 96 38 L 96 60 L 4 60 Z M 38 30 L 62 30 L 62 68 L 38 68 Z M 46 49 L 72 49",
            ["amulet"] = "M 20 8 L 50 54 L 80 8 C 50 70 16 C 50 70 6",
            ["ring"] = "C 50 60 26 C 50 60 19 M 40 34 L 50 14 L 60 34 Z",
            ["charm"] = "C 50 22 8 M 50 30 L 50 44 M 50 44 L 74 62 L 64 90 L 36 90 L 26 62 Z M 40 66 L 60 66",
            ["tonic"] = "M 40 8 L 60 8 L 60 28 L 74 46 L 74 92 L 26 92 L 26 46 L 40 28 Z M 26 60 L 74 60 M 38 16 L 62 16",
            ["reagent"] = "M 36 14 L 64 14 L 60 34 L 82 82 L 74 92 L 26 92 L 18 82 L 40 34 Z M 28 66 L 72 66 C 44 78 4 C 58 74 3",
            ["glyph"] = "M 50 8 L 88 50 L 50 92 L 12 50 Z M 50 28 L 50 72 M 36 42 L 64 58",
            ["quest_item"] = "M 14 26 L 86 26 L 86 78 L 14 78 Z M 14 26 L 50 56 L 86 26",
            ["projectile"] = "M 10 80 L 66 34 M 26 88 L 74 48 C 78 24 13 M 78 5 L 78 0 M 97 24 L 100 24",
            ["area"] = "C 50 50 12 C 50 50 26 C 50 50 41",
            ["curse"] = "M 8 50 L 30 28 L 70 28 L 92 50 L 70 72 L 30 72 Z C 50 50 14 C 50 50 4 M 50 72 L 50 94",
            ["dash"] = "M 8 34 L 50 34 M 20 50 L 62 50 M 8 66 L 50 66 M 58 22 L 90 50 L 58 78",
            ["summon"] = "C 50 30 16 M 24 92 L 30 58 L 70 58 L 76 92 M 44 28 L 46 32 M 54 32 L 56 28 M 30 58 L 14 78 M 70 58 L 86 78",
            ["buff"] = "M 50 8 L 84 22 L 80 62 L 50 92 L 20 62 L 16 22 Z M 50 30 L 50 66 M 34 46 L 66 46",
            ["channel"] = "M 8 50 L 26 50 L 34 22 L 46 80 L 58 22 L 68 74 L 76 50 L 92 50",
            ["ground_effect"] = "M 6 70 L 26 58 L 74 58 L 94 70 L 74 86 L 26 86 Z M 30 48 L 36 26 M 50 48 L 50 14 M 70 48 L 64 26",
            ["trap"] = "M 8 78 L 92 78 M 18 78 L 26 48 M 82 78 L 74 48 M 26 48 L 74 48 M 32 48 L 38 34 L 44 48 L 50 34 L 56 48 L 62 34 L 68 48",
            ["melee_arc"] = "M 14 78 L 18 46 L 38 22 L 66 14 L 90 24 M 26 82 L 32 54 L 48 38 L 70 32 M 90 24 L 74 8 M 90 24 L 72 38",
            ["totem"] = "M 36 92 L 36 40 L 64 40 L 64 92 Z M 28 40 L 72 40 L 50 8 Z C 50 58 6 M 40 76 L 60 76",
            ["empty"] = "C 50 50 20",
        };

        private readonly float _line;
        private string _id;
        private Color _color;

        /// <summary>Creates an icon that fills its parent.</summary>
        public Icon(string id, Color color, float line = 2)
        {
            _id = id;
            _color = color;
            _line = line;
            pickingMode = PickingMode.Ignore;
            AddToClassList("ds-layer");
            generateVisualContent += Draw;
        }

        /// <summary>Changes the picture.</summary>
        public void Set(string id, Color color)
        {
            if (id == _id && color == _color) return;
            _id = id;
            _color = color;
            MarkDirtyRepaint();
        }

        /// <summary>Icon of an item.</summary>
        public static Icon For(ItemInstance item, GameDatabase db)
        {
            string id;
            switch (item.Kind)
            {
                case ItemKind.Equipment: id = db.ItemBases.Get(item.DefinitionId).ItemClass; break;
                case ItemKind.Tonic: id = "tonic"; break;
                case ItemKind.Reagent: id = "reagent"; break;
                case ItemKind.Rite: return new Icon(Id(db.Rites.Get(item.DefinitionId)), ColorOf(db.Rites.Get(item.DefinitionId)));
                case ItemKind.Glyph: id = "glyph"; break;
                default: id = "quest_item"; break;
            }
            return new Icon(id, Ui.RarityColor(item));
        }

        /// <summary>Picture of a Rite: what it does.</summary>
        public static string Id(RiteDef rite) => rite == null ? "empty" : rite.Behaviours[0].Type;

        /// <summary>Colour of a Rite: what it deals.</summary>
        public static Color ColorOf(RiteDef rite)
        {
            if (rite == null) return Ui.LineDim;
            switch (rite.DamageTypes.Count > 0 ? rite.DamageTypes[rite.DamageTypes.Count - 1] : "")
            {
                case "eldritch": return Ui.Rgb(0xB9DF4C);
                case "fire": return Ui.Rgb(0xE8803A);
                case "cold": return Ui.Rgb(0x8FC4D8);
                case "lightning": return Ui.Rgb(0xE8E07A);
                case "physical": return Ui.Rgb(0xD8CDB4);
                default: return Ui.Rgb(0xC79AD0);
            }
        }

        private void Draw(MeshGenerationContext ctx)
        {
            if (!Paths.TryGetValue(_id, out string path)) path = Paths["empty"];
            Rect r = contentRect;
            float scale = Mathf.Min(r.width, r.height) * 0.0082f; // a small margin inside the field
            var origin = new Vector2(r.center.x - 50 * scale, r.center.y - 50 * scale);
            Painter2D p = ctx.painter2D;
            p.strokeColor = _color;
            p.lineWidth = _line;
            p.lineJoin = LineJoin.Round;
            p.lineCap = LineCap.Round;
            p.BeginPath();
            string[] t = path.Split(' ');
            float F(int i) => float.Parse(t[i], CultureInfo.InvariantCulture);
            for (int i = 0; i < t.Length;)
                switch (t[i])
                {
                    case "M": p.MoveTo(origin + new Vector2(F(i + 1), F(i + 2)) * scale); i += 3; break;
                    case "L": p.LineTo(origin + new Vector2(F(i + 1), F(i + 2)) * scale); i += 3; break;
                    case "C":
                        Vector2 c = origin + new Vector2(F(i + 1), F(i + 2)) * scale;
                        p.MoveTo(c + Vector2.right * F(i + 3) * scale);
                        p.Arc(c, F(i + 3) * scale, 0, 360);
                        i += 4;
                        break;
                    default: p.ClosePath(); i++; break;
                }
            p.Stroke();
        }
    }
}

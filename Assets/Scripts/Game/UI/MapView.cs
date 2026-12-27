using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// The map of the submap around the player (UI_SPEC 4.10): seen ground, ways out, waystones, lamps, people and the goal.
    /// It is turned like the camera, so up on the map is up on the screen. The minimap and the large map are both this.
    /// </summary>
    public sealed class MapView : VisualElement
    {
        private const int CellPixels = 4;
        private static readonly Color32 Ground = new Color32(0x5C, 0x5A, 0x4C, 255), Road = new Color32(0x86, 0x7C, 0x62, 255), Wet = new Color32(0x3D, 0x5A, 0x60, 255),
            Deep = new Color32(0x1B, 0x33, 0x3C, 255), Wall = new Color32(0xB9, 0xA2, 0x6E, 255), Clear = new Color32(0, 0, 0, 0);

        private readonly GameSession _s;
        private readonly bool _names;
        private readonly VisualElement _sheet, _marks;
        private readonly List<Label> _labels = new List<Label>();
        private readonly List<Mark> _shown = new List<Mark>();
        private Texture2D _picture;
        private readonly Color32[] _cell = new Color32[CellPixels * CellPixels];
        private byte[] _painted;
        private ZoneMap _map;
        private int _version = -1, _used;
        private readonly List<Rect> _taken = new List<Rect>();
        private Vector3 _player, _facing, _focus;

        private enum Shape { Exit, Stairs, Waystone, Lamp, Person, Side, Goal }
        private struct Mark { public Shape Shape; public Vector2 At; public bool Dim; }

        /// <summary>Creates a map; <paramref name="names"/> writes names beside the marks.</summary>
        public MapView(GameSession session, bool names)
        {
            _s = session;
            _names = names;
            pickingMode = PickingMode.Ignore;
            style.overflow = Overflow.Hidden;
            _sheet = Ui.Box(this);
            _sheet.style.position = Position.Absolute;
            _sheet.style.rotate = new Rotate(-45);
            _marks = Ui.Box(this, "ds-layer");
            _marks.generateVisualContent += Draw;
            RegisterCallback<DetachFromPanelEvent>(_ => { if (_picture != null) Object.Destroy(_picture); _picture = null; _version = -1; });
        }

        /// <summary>Panel units per metre.</summary>
        public float Scale { get; set; } = 1.6f;
        /// <summary>The way to the main goal, or null.</summary>
        public GuidePoint Goal { get; set; }
        /// <summary>The ways to the goals of side quests.</summary>
        public IReadOnlyList<GuidePoint> Side { get; set; }

        /// <summary>Follows the player.</summary>
        public void Refresh(ZoneMap map, Vector3 player, Vector3 facing)
        {
            _player = player;
            _facing = facing;
            // The large map stands still when all of it fits.
            float across = (map.Width + map.Height) * map.CellSize * Scale * 0.70711f;
            _focus = _names && across <= Mathf.Min(layout.width, layout.height) * 1.02f ? new Vector3(map.Width * map.CellSize / 2, 0, map.OffsetZ + map.Height * map.CellSize / 2) : player;
            if (_picture == null || _map == null || _map.Id != map.Id || _version != _s.World.Explored.Version) Paint(map);
            float w = map.Width * map.CellSize * Scale, h = map.Height * map.CellSize * Scale;
            Vector2 middle = OnMap(new Vector3(map.Width * map.CellSize / 2, 0, map.OffsetZ + map.Height * map.CellSize / 2));
            _sheet.style.width = w;
            _sheet.style.height = h;
            _sheet.style.left = middle.x - w / 2;
            _sheet.style.top = middle.y - h / 2;
            Collect();
            _marks.MarkDirtyRepaint();
        }

        // East is up right and north is up left, as the camera sees them.
        private Vector2 OnMap(Vector3 at)
        {
            float x = at.x - _focus.x, z = at.z - _focus.z, k = Scale * 0.70711f;
            return new Vector2(layout.width / 2 + (x - z) * k, layout.height / 2 - (x + z) * k);
        }

        // ------------------------------------------------------------------ the ground

        // Only the cells that changed since the last time are painted: all of a large area at once takes as long as several frames.
        private void Paint(ZoneMap map)
        {
            bool other = _picture == null || _map == null || _map.Id != map.Id;
            _map = map;
            _version = _s.World.Explored.Version;
            int w = map.Width * CellPixels, h = map.Height * CellPixels, cells = map.Width * map.Height;
            if (other)
            {
                if (_picture != null) Object.Destroy(_picture);
                _picture = new Texture2D(w, h, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
                _picture.SetPixels32(new Color32[w * h]);
                _painted = new byte[(cells + 7) / 8];
                _sheet.style.backgroundImage = Background.FromTexture2D(_picture);
            }
            byte[] seen = _s.World.Explored.Seen(map);
            bool changed = other;
            for (int b = 0; b < _painted.Length; b++)
            {
                byte now = seen != null && b < seen.Length ? seen[b] : (byte)0;
                int differs = now ^ _painted[b];
                if (differs == 0) continue;
                for (int bit = 0; bit < 8 && b * 8 + bit < cells; bit++)
                    if ((differs & (1 << bit)) != 0) PaintCell(map, (b * 8 + bit) % map.Width, (b * 8 + bit) / map.Width, (now & (1 << bit)) != 0);
                _painted[b] = now;
                changed = true;
            }
            if (changed) _picture.Apply();
        }

        private void PaintCell(ZoneMap map, int c, int r, bool seen)
        {
            char s = map[c, r];
            bool open = seen && map.IsWalkable(c, r);
            Color32 fill = !seen ? Clear : s == '~' ? Deep : !open ? Clear : s == ',' ? Wet : ":=<>Wv^+".IndexOf(s) >= 0 ? Road : Ground;
            // A line where the ground ends.
            bool west = open && Shut(map, c - 1, r), east = open && Shut(map, c + 1, r), south = open && Shut(map, c, r + 1), north = open && Shut(map, c, r - 1);
            for (int y = 0; y < CellPixels; y++)
                for (int x = 0; x < CellPixels; x++)
                    _cell[y * CellPixels + x] = (x == 0 && west) || (x == CellPixels - 1 && east) || (y == 0 && south) || (y == CellPixels - 1 && north) ? Wall : fill;
            _picture.SetPixels32(c * CellPixels, (map.Height - 1 - r) * CellPixels, CellPixels, CellPixels, _cell);
        }

        private static bool Shut(ZoneMap map, int c, int r) => map[c, r] != '~' && !map.IsWalkable(c, r);

        // ------------------------------------------------------------------ the marks

        private void Collect()
        {
            _shown.Clear();
            _taken.Clear();
            _used = 0;
            ZoneDef z = _map.Zone;
            foreach (ZoneExit e in z.Exits)
            {
                bool shut = _s.World.WhyClosed(z.Id, e.To) != null;
                Put(Shape.Exit, e.Submap, e.PosM, shut ? e.Label + " (closed)" : e.Label, shut);
            }
            foreach (ZoneEntrance e in z.Entrances) if (e.From != null) Put(Shape.Exit, e.Submap, e.PosM, "To " + _s.Db.Zones.Get(e.From).Name);
            foreach (ZoneStair s in z.Stairs) Put(Shape.Stairs, s.Submap, s.PosM, s.Dir == "up" ? "Stairs up" : "Stairs down", !_s.IsStairOpen(s));
            foreach (var w in z.Waypoints) Put(Shape.Waystone, w.Submap, w.PosM, "Waystone", !_s.World.HasWaypoint(w.Id));
            foreach (ZoneHaven h in z.Havens) Put(Shape.Lamp, h.Submap, h.PosM, null, !_s.World.IsHavenLit(h.Id));
            foreach (ZoneHubNpc n in z.HubNpcs) Put(Shape.Person, n.Submap, n.PosM, _s.Db.Npcs.Get(n.Npc).Name);
            if (Side != null) foreach (GuidePoint p in Side) Aim(Shape.Side, p);
            if (Goal != null) Aim(Shape.Goal, Goal);
            for (int i = _used; i < _labels.Count; i++) _labels[i].Show(false);
        }

        private void Put(Shape shape, string submap, Vec2 pos, string name, bool dim = false)
        {
            if (submap != _map.Id) return;
            Position3 p = ZoneMap.Place(_map.Zone, submap, pos);
            (int c, int r) = _map.CellAt(p);
            if (!_s.World.Explored.IsSeen(_map, c, r)) return;
            var m = new Mark { Shape = shape, At = OnMap(p.ToUnity()), Dim = dim };
            _shown.Add(m);
            if (_names && name != null) Name(name, m.At);
        }

        // Goals are never hidden: outside the picture they wait at its edge.
        private void Aim(Shape shape, GuidePoint p)
        {
            Vector2 at = OnMap(p.Position.ToUnity()), middle = layout.size / 2, d = at - middle;
            float over = Mathf.Max(Mathf.Abs(d.x) / Mathf.Max(1, middle.x - 12), Mathf.Abs(d.y) / Mathf.Max(1, middle.y - 12));
            if (over > 1) at = middle + d / over;
            _shown.Add(new Mark { Shape = shape, At = at });
        }

        private void Name(string text, Vector2 at)
        {
            if (_used == _labels.Count)
            {
                Label made = Ui.Label(this, "", "ds-small", "ds-backed");
                made.style.position = Position.Absolute;
                _labels.Add(made);
            }
            Label l = _labels[_used++];
            l.text = text;
            // Below the names that are already there.
            var r = new Rect(at.x + 14, at.y - 12, text.Length * 8.5f, 21);
            for (int i = 0; i < _taken.Count; i++) if (_taken[i].Overlaps(r)) { r.y = _taken[i].yMax + 1; i = -1; }
            _taken.Add(r);
            l.style.left = r.x;
            l.style.top = r.y;
            l.Show(true);
        }

        private void Draw(MeshGenerationContext ctx)
        {
            Painter2D p = ctx.painter2D;
            float size = _names ? 1.4f : 1;
            foreach (Mark m in _shown)
            {
                Vector2 a = m.At;
                switch (m.Shape)
                {
                    case Shape.Exit: Poly(p, m.Dim ? Ui.Dim : Ui.Title, a, size, new Vector2(-6, -5), new Vector2(1, -5), new Vector2(7, 0), new Vector2(1, 5), new Vector2(-6, 5)); break;
                    case Shape.Stairs: Poly(p, m.Dim ? Ui.Dim : Ui.Title, a, size, new Vector2(-6, 6), new Vector2(-6, 2), new Vector2(-2, 2), new Vector2(-2, -2), new Vector2(2, -2), new Vector2(2, -6), new Vector2(6, -6), new Vector2(6, 6)); break;
                    case Shape.Waystone: Poly(p, m.Dim ? Ui.Dim : Ui.Rgb(0x7FC4D6), a, size, new Vector2(0, -8), new Vector2(4, 6), new Vector2(-4, 6)); break;
                    case Shape.Lamp: Dot(p, m.Dim ? Ui.Dim : Ui.Safe, a, 4 * size); break;
                    case Shape.Person: Dot(p, Ui.Text, a, 3 * size); break;
                    default: Diamond(p, m.Shape == Shape.Goal ? Ui.LineBright : Ui.Rgb(0xB8C4C0), a, (m.Shape == Shape.Goal ? 8 : 6) * size); break;
                }
            }
            // The player: an arrow that points where they look.
            Vector2 ahead = new Vector2(_facing.x - _facing.z, -(_facing.x + _facing.z)).normalized;
            var side = new Vector2(-ahead.y, ahead.x);
            Poly(p, Color.white, OnMap(_player), size, ahead * 9, side * 5 - ahead * 5, -ahead * 2, -side * 5 - ahead * 5);
        }

        /// <summary>The sign of a goal, also used in the world.</summary>
        public static void Diamond(Painter2D p, Color c, Vector2 at, float r) =>
            Poly(p, c, at, 1, new Vector2(0, -r), new Vector2(r * 0.75f, 0), new Vector2(0, r), new Vector2(-r * 0.75f, 0));

        /// <summary>A filled shape with a dark rim.</summary>
        public static void Poly(Painter2D p, Color c, Vector2 at, float size, params Vector2[] corners)
        {
            p.BeginPath();
            p.MoveTo(at + corners[0] * size);
            for (int i = 1; i < corners.Length; i++) p.LineTo(at + corners[i] * size);
            p.ClosePath();
            Finish(p, c);
        }

        private static void Dot(Painter2D p, Color c, Vector2 at, float r)
        {
            p.BeginPath();
            p.Arc(at, r, 0, 360);
            p.ClosePath();
            Finish(p, c);
        }

        private static void Finish(Painter2D p, Color c)
        {
            p.fillColor = c;
            p.strokeColor = new Color(0, 0, 0, 0.85f);
            p.lineWidth = 1.5f;
            p.Fill();
            p.Stroke();
        }
    }
}

using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>The chart of waystones (UI_SPEC 4.11). It opens at a waystone; a click on a known one travels there.</summary>
    public sealed class WaypointScreen : UiScreen
    {
        private const float Width = 1080, Height = 520, CardWidth = 250, CardHeight = 64;

        // Where the zones lie on the chart, 0-1 from the upper left: the town in the middle, the sea in the east.
        private static readonly Dictionary<string, Vector2> Places = new Dictionary<string, Vector2>
        {
            { "z00a_museum_ruin", new Vector2(0.02f, 0.74f) }, { "z00m_museum", new Vector2(0.02f, 0.74f) },
            { "z01_rail_cut", new Vector2(0.02f, 0.38f) }, { "z01b_tide_marsh", new Vector2(0.18f, 0.56f) }, { "z00_marrow_harbor", new Vector2(0.34f, 0.38f) },
            { "z02_saltworks", new Vector2(0.62f, 0.62f) }, { "z02b_lighthouse", new Vector2(0.36f, 0.86f) },
            { "z03_hollow_fields", new Vector2(0.2f, 0.04f) }, { "z04_st_brine", new Vector2(0.62f, 0.2f) }, { "z05_cistern", new Vector2(0.76f, 0.02f) },
        };

        private readonly string _here;

        /// <summary>Opens the chart at a waystone.</summary>
        public WaypointScreen(string here) { _here = here; }

        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Waystones", Width + 80);
            root.Add(panel);
            Ui.Label(panel, "You will wake at this stone. Choose another to travel there.", "ds-faint", "ds-centre-text");
            VisualElement chart = Ui.Box(panel, "ds-gap");
            chart.style.width = Width;
            chart.style.height = Height;
            chart.style.alignSelf = Align.Center;
            chart.generateVisualContent += DrawRoads;
            foreach (ZoneDef z in Session.Db.Zones)
                for (int i = 0; i < z.Waypoints.Count; i++) Stone(chart, z, i);
            Ui.Button(panel, "Close", Close, "ds-gap");
        }

        private static Vector2 At(string zone, int stone = 0) =>
            new Vector2(Places[zone].x * Width, Mathf.Min(Places[zone].y * Height + stone * (CardHeight + 6), Height - CardHeight));

        private void Stone(VisualElement chart, ZoneDef zone, int index)
        {
            var w = zone.Waypoints[index];
            bool known = Session.World.HasWaypoint(w.Id), built = GameBootstrap.HasScene(zone.Id);
            Button b = Ui.Button(chart, known ? (NameOf(w.Id) == zone.Name ? "" : NameOf(w.Id) + "\n") + zone.Name + (built ? "" : " (not built yet)") : "???", () => { if (Owner.Host.TravelTo(w.Id)) Close(); });
            b.name = "stone-" + w.Id;
            Vector2 at = At(zone.Id, index);
            b.style.position = Position.Absolute;
            b.style.left = at.x;
            b.style.top = at.y;
            b.style.width = CardWidth;
            b.style.height = CardHeight;
            b.style.marginLeft = b.style.marginTop = b.style.marginRight = b.style.marginBottom = 0;
            b.style.fontSize = 15;
            b.style.whiteSpace = WhiteSpace.Normal;
            b.SetEnabled(known && built && w.Id != _here);
            if (w.Id != _here) return;
            b.Border(Ui.Safe);
            b.style.color = Ui.Safe;
            b.style.opacity = 1;
        }

        // "wp_ridge_road" is Ridge Road: the ids are the only names waystones have.
        private static string NameOf(string id) =>
            System.Globalization.CultureInfo.InvariantCulture.TextInfo.ToTitleCase(id.Substring("wp_".Length).Replace('_', ' '));

        private void DrawRoads(MeshGenerationContext ctx)
        {
            Painter2D p = ctx.painter2D;
            p.strokeColor = Ui.LineDim;
            p.lineWidth = 2;
            var middle = new Vector2(CardWidth / 2, CardHeight / 2);
            foreach (ZoneDef z in Session.Db.Zones)
                foreach (ZoneExit e in z.Exits)
                {
                    p.BeginPath();
                    p.MoveTo(At(z.Id) + middle);
                    p.LineTo(At(e.To) + middle);
                    p.Stroke();
                }
        }
    }

    /// <summary>The large map of the area (UI_SPEC 4.10). The world goes on behind it.</summary>
    public sealed class AreaMapScreen : UiScreen
    {
        private const float Width = 1400, Height = 690;
        private MapView _map;

        protected override void Build(VisualElement root)
        {
            root.style.backgroundColor = new Color(0.02f, 0.04f, 0.05f, 0.85f);
            Wayfinder way = Owner.Hud.Wayfinder;
            ZoneMap m = way.CurrentMap;
            Ui.Label(root, m.Zone.Name.ToUpperInvariant(), "ds-title").style.fontSize = 34;
            Ui.Label(root, way.Goal != null ? way.Goal.Text + "  " + way.Way(way.Goal) : "", "ds-amber").name = "map-goal";
            root.Add(_map = new MapView(Session, true));
            _map.style.width = Width;
            _map.style.height = Height;
            _map.Scale = Mathf.Min(Height / ((m.Width + m.Height) * m.CellSize * 0.70711f), 5);
            Ui.Label(root, "Gold diamond: your goal.   Pale diamond: side quest.   White arrow: you.   [" + Owner.Input.KeyName("map_overlay") + "] closes the map.", "ds-small", "ds-faint");
        }

        public override void Tick()
        {
            float turn = Player.GameInput.Wheel();
            if (turn != 0) _map.Scale = Mathf.Clamp(_map.Scale * (turn > 0 ? 1.15f : 0.87f), 1.4f, 8);
            Owner.Hud.Wayfinder.Fill(_map);
        }
    }
}

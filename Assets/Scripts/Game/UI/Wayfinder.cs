using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using DrownedStar.Game.Util;
using DrownedStar.Game.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Shows where to go: the arrow or marker of the current goal, the signs of exits and stairs, and the minimap.</summary>
    public sealed class Wayfinder
    {
        /// <summary>Edge of the minimap in panel units.</summary>
        public const float MapSize = 210;
        private const float SignRange = 24, ThinkEvery = 0.25f;
        // Room for the arrow between the parts of the HUD.
        private const float Left = 130, Right = 390, Top = 130, Bottom = 330;
        private static readonly float[] Zooms = { 0.9f, 1.3f, 1.8f, 2.6f };

        private readonly GameUi _ui;
        private readonly GameSession _s;
        private readonly ObjectiveGuide _guide;
        private readonly VisualElement _world, _arrow, _frame;
        private readonly Label _arrowText, _place;
        private readonly MapView _mini;
        private readonly Dictionary<Interactable, Label> _signs = new Dictionary<Interactable, Label>();
        private ZoneMap[] _maps;
        private Vector2 _pointing;
        private float _thinkIn;
        private int _zoom = 2;
        private static readonly Unity.Profiling.ProfilerMarker GuideTime = new("Ui.Guide"), MapTime = new("Ui.Map");

        /// <summary>Builds it: signs and arrow in the layer over the world, the minimap in the fixed one.</summary>
        public Wayfinder(GameUi ui, VisualElement world, VisualElement hud)
        {
            _ui = ui;
            _s = ui.Session;
            _world = world;
            _guide = new ObjectiveGuide(_s);
            _arrow = Ui.Box(world);
            _arrow.name = "goal";
            _arrow.style.position = Position.Absolute;
            _arrow.style.width = _arrow.style.height = 44;
            _arrow.generateVisualContent += DrawArrow;
            _arrowText = Ui.Label(world, "", "ds-small", "ds-backed", "ds-amber");
            _arrowText.style.position = Position.Absolute;
            _arrowText.style.translate = new Translate(Length.Percent(-50), 0);

            _frame = Ui.Box(hud);
            _frame.name = "minimap";
            _frame.style.position = Position.Absolute;
            _frame.style.right = 24;
            _frame.style.top = 24;
            _frame.style.width = _frame.style.height = MapSize;
            _frame.style.backgroundColor = new Color(0.03f, 0.06f, 0.07f, 0.72f);
            _frame.style.borderLeftWidth = _frame.style.borderRightWidth = _frame.style.borderTopWidth = _frame.style.borderBottomWidth = 2;
            _frame.Border(Ui.Line);
            _frame.Add(_mini = new MapView(_s, false));
            _mini.AddToClassList("ds-layer");
            _place = Ui.Label(hud, "", "ds-small", "ds-backed");
            _place.style.position = Position.Absolute;
            _place.style.right = 24;
            _place.style.top = 24 + MapSize + 2;
        }

        /// <summary>The next step of the main story, or null.</summary>
        public GuidePoint Goal { get; private set; }
        /// <summary>The next steps of side quests.</summary>
        public IReadOnlyList<GuidePoint> Side { get; private set; } = new List<GuidePoint>();
        /// <summary>True when the scene is a zone and has a map.</summary>
        public bool HasMap => _s.World.CurrentZone != null && !_ui.Host.IsTestLevel;

        /// <summary>Which way and how far, in words: "Road into town, 12 m".</summary>
        public string Way(GuidePoint p)
        {
            string way = p.Via ?? p.Place;
            return (way != null ? way + ", " : "") + Metres(p) + (way == null ? " away" : "") + (p.Blocked != null ? ". " + p.Blocked : "");
        }

        private string Metres(GuidePoint p) => ZoneMap.Distance(p.Position, _s.Player.Position).ToString("0") + " m";

        /// <summary>The submap the player is on.</summary>
        public ZoneMap CurrentMap
        {
            get
            {
                ZoneDef z = _s.Db.Zones.Get(_s.World.CurrentZone);
                if (_maps == null || _maps[0].Zone != z)
                {
                    _maps = new ZoneMap[z.Submaps.Count];
                    for (int i = 0; i < _maps.Length; i++) _maps[i] = new ZoneMap(_s.Db, z, i);
                }
                return _maps[Mathf.Clamp((int)(_s.Player.Position.Z / ZoneMap.SubmapSpacing), 0, _maps.Length - 1)];
            }
        }

        /// <summary>Brings a map up to date.</summary>
        public void Fill(MapView view)
        {
            view.Goal = Goal;
            view.Side = Side;
            view.Refresh(CurrentMap, _s.Player.Position.ToUnity(), _ui.Host.PlayerFacing);
        }

        /// <summary>Moves everything. Call once per frame; returns true when the goal was looked up again, as after a quest changed.</summary>
        public bool Tick(bool questChanged)
        {
            _frame.Show(HasMap);
            _place.Show(HasMap);
            if (!HasMap) { _arrow.Show(false); _arrowText.Show(false); return false; }
            bool thought = (_thinkIn -= Time.deltaTime) <= 0 || questChanged;
            if (thought)
            {
                _thinkIn = ThinkEvery;
                using (GuideTime.Auto()) { Goal = _guide.Main(); Side = _guide.Side(); }
                // One knows one's way around town.
                _s.World.Explored.Reveal(CurrentMap, _s.Player.Position, _s.World.IsInTown ? double.PositiveInfinity : ExploredMap.RevealRadius);
                _place.text = CurrentMap.Zone.Name + "   [" + _ui.Input.KeyName("map_overlay") + "] Map";
            }
            if (_ui.Input.Pressed("minimap_zoom_in")) _zoom = Mathf.Min(_zoom + 1, Zooms.Length - 1);
            if (_ui.Input.Pressed("minimap_zoom_out")) _zoom = Mathf.Max(_zoom - 1, 0);
            _mini.Scale = Zooms[_zoom];
            using (MapTime.Auto()) Fill(_mini);
            Camera cam = _ui.Host.WorldCamera;
            PointAtGoal(cam);
            Signs(cam);
            return thought;
        }

        // ------------------------------------------------------------------ the goal

        private void PointAtGoal(Camera cam)
        {
            bool show = Goal != null && _ui.Settings.Accessibility.ObjectiveArrow && _s.Boss == null && _ui.OpenCount == 0 && ZoneMap.Distance(Goal.Position, _s.Player.Position) > 2.5;
            _arrow.Show(show);
            _arrowText.Show(show);
            if (!show) return;
            Vector2 size = _world.layout.size;
            Vector3 goal = Goal.Position.ToUnity();
            bool ahead = _ui.ToPanel(cam, goal + Vector3.up * 2.6f, out Vector2 at);
            var room = Rect.MinMaxRect(Left, Top, size.x - Right, size.y - Bottom);
            if (ahead && room.Contains(at)) _pointing = Vector2.zero;
            else
            {
                // From the player toward it, as far as there is room.
                Vector3 to = goal - _s.Player.Position.ToUnity();
                _pointing = new Vector2(to.x - to.z, -(to.x + to.z)).normalized;
                _ui.ToPanel(cam, _s.Player.Position.ToUnity() + Vector3.up, out Vector2 from);
                from = new Vector2(Mathf.Clamp(from.x, room.xMin + 1, room.xMax - 1), Mathf.Clamp(from.y, room.yMin + 1, room.yMax - 1));
                float wide = (_pointing.x > 0 ? room.xMax - from.x : from.x - room.xMin) / Mathf.Max(0.001f, Mathf.Abs(_pointing.x));
                float high = (_pointing.y > 0 ? room.yMax - from.y : from.y - room.yMin) / Mathf.Max(0.001f, Mathf.Abs(_pointing.y));
                at = from + _pointing * Mathf.Min(wide, high);
            }
            _arrow.style.left = at.x - 22;
            _arrow.style.top = at.y - 22;
            _arrowText.text = (Goal.Via != null ? Goal.Via + "  " : "") + Metres(Goal);
            _arrowText.style.left = at.x;
            _arrowText.style.top = at.y + 24;
            _arrow.MarkDirtyRepaint();
        }

        private void DrawArrow(MeshGenerationContext ctx)
        {
            var middle = new Vector2(22, 22);
            if (_pointing == Vector2.zero) { MapView.Diamond(ctx.painter2D, Ui.LineBright, middle, 15); return; }
            var side = new Vector2(-_pointing.y, _pointing.x);
            MapView.Poly(ctx.painter2D, Ui.LineBright, middle, 1, _pointing * 20, side * 13 - _pointing * 11, -_pointing * 4, -side * 13 - _pointing * 11);
        }

        // ------------------------------------------------------------------ exits and stairs

        private void Signs(Camera cam)
        {
            foreach (Interactable i in _ui.Host.Ways)
            {
                if (!_signs.TryGetValue(i, out Label l))
                {
                    _signs[i] = l = Ui.Label(_world, "", "ds-world-label", "ds-centre-text");
                    l.style.position = Position.Absolute;
                    l.style.translate = new Translate(Length.Percent(-50), Length.Percent(-100));
                    l.style.color = Ui.Title;
                    l.Border(Ui.Line);
                }
                Vector3 at = i.transform.position;
                bool seen = _ui.ToPanel(cam, at + Vector3.up * 1.6f, out Vector2 on);
                bool show = seen && _ui.OpenCount == 0 && Vector3.Distance(at, _s.Player.Position.ToUnity()) < SignRange;
                l.Show(show);
                if (!show) continue;
                string shut = _ui.Host.WhyClosed(i);
                l.text = i.Label + (shut != null ? "\n" + shut : "");
                l.style.opacity = shut != null ? 0.75f : 1;
                l.style.left = on.x;
                l.style.top = on.y;
            }
        }
    }
}

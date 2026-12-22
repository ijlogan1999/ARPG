using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Progression;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// The passive tree as a star chart (UI_SPEC 4.6). Drag to pan, wheel to zoom. A click plans the way to a star; Apply
    /// spends the points. A right click gives a point back where that is allowed.
    /// </summary>
    public sealed class ConstellationScreen : UiScreen
    {
        private readonly HashSet<string> _planned = new HashSet<string>();
        private readonly HashSet<string> _path = new HashSet<string>();
        private readonly Dictionary<string, VisualElement> _stars = new Dictionary<string, VisualElement>();
        private VisualElement _view, _chart, _lines;
        private Label _points;
        private Button _apply, _undo;
        private string _search = "";
        private Vector2 _pan, _dragFrom, _panFrom;
        private float _zoom = 1.1f;
        private bool _dragging, _placed;

        public override bool Pauses => true;
        private ConstellationAllocator Tree => Session.Constellation;

        /// <summary>The element of a star (for tests).</summary>
        public VisualElement StarElement(string node) => _stars[node];

        protected override void Build(VisualElement root)
        {
            root.style.backgroundColor = Ui.Rgb(0x0A0F18);
            _view = new VisualElement { name = "sky" };
            _view.AddToClassList("ds-layer");
            _view.style.overflow = Overflow.Hidden;
            _view.generateVisualContent += DrawSky;
            root.Add(_view);
            _chart = Ui.Box(_view);
            _chart.style.position = Position.Absolute;
            _chart.style.transformOrigin = new TransformOrigin(0, 0);
            _lines = Ui.Box(_chart);
            _lines.style.position = Position.Absolute;
            _lines.generateVisualContent += DrawLines;
            foreach (ConstellationNodeDef n in Session.Db.ConstellationData.Nodes) _stars[n.Id] = Star(n);
            _view.RegisterCallback<PointerDownEvent>(e => { _dragging = true; _dragFrom = e.position; _panFrom = _pan; _view.CapturePointer(e.pointerId); });
            _view.RegisterCallback<PointerMoveEvent>(e => { if (_dragging) { _pan = _panFrom + (Vector2)e.position - _dragFrom; Move(); } });
            _view.RegisterCallback<PointerUpEvent>(e => { _dragging = false; _view.ReleasePointer(e.pointerId); });
            _view.RegisterCallback<WheelEvent>(Zoom);
            _view.RegisterCallback<GeometryChangedEvent>(_ => { if (!_placed) Centre(); });

            VisualElement head = Ui.Box(root);
            head.style.position = Position.Absolute;
            head.style.top = 24; head.style.left = 0; head.style.right = 0;
            head.style.alignItems = Align.Center;
            Ui.Label(head, "THE CONSTELLATION", "ds-title");
            _points = Ui.Label(head, "", "ds-amber");
            VisualElement row = Ui.Box(head, "ds-row", "ds-gap");
            _apply = Ui.Button(row, "Apply", Apply);
            _undo = Ui.Button(row, "Undo", () => { _planned.Clear(); Refresh(); });
            var search = new TextField { maxLength = 30 };
            search.AddToClassList("ds-field");
            search.style.width = 220;
            search.textEdition.placeholder = "Search";
            search.RegisterValueChangedCallback(e => { _search = e.newValue; Refresh(); });
            row.Add(search);
            Ui.Button(row, "Close", Close);
            Label legend = Ui.Label(root, Tree.CanRespec ? "Drag: move   Wheel: zoom   Click: plan   Right click: take a point back"
                : "Drag: move   Wheel: zoom   Click: plan   Points can be taken back in town", "ds-faint", "ds-small");
            legend.style.position = Position.Absolute;
            legend.style.bottom = 20;
            Refresh();
        }

        private VisualElement Star(ConstellationNodeDef n)
        {
            float size = n.Type == "keystone" ? 48 : n.Type == "notable" ? 34 : n.Type == "start" ? 54 : 20;
            var v = new VisualElement { name = n.Id };
            v.style.position = Position.Absolute;
            v.style.left = (float)n.X - size / 2;
            v.style.top = (float)n.Y - size / 2;
            v.style.width = v.style.height = size;
            v.generateVisualContent += ctx => DrawStar(ctx, n);
            _chart.Add(v);
            v.RegisterCallback<PointerEnterEvent>(_ => { ShowPath(n.Id); Owner.ShowTooltip(v, box => Tip(box, n)); });
            v.RegisterCallback<PointerLeaveEvent>(_ => { ShowPath(null); Owner.HideTooltip(); });
            v.RegisterCallback<PointerDownEvent>(e =>
            {
                e.StopPropagation();
                if (e.button == 1) GiveBack(n.Id); else if (e.button == 0) Plan(n.Id);
                ShowPath(n.Id);
                Owner.ShowTooltip(v, box => Tip(box, n)); // it says something else now
            });
            return v;
        }

        // ------------------------------------------------------------------ planning

        private List<string> WayTo(string node)
        {
            var way = new List<string>();
            if (Tree.IsAllocated(node) || _planned.Contains(node)) return way;
            foreach (string id in Tree.PathTo(node) ?? way) if (!Tree.IsAllocated(id) && !_planned.Contains(id)) way.Add(id);
            // A plan may already lead closer than the stars that are taken.
            var from = new Dictionary<string, string>();
            var open = new Queue<string>();
            foreach (string p in _planned) { from[p] = null; open.Enqueue(p); }
            while (open.Count > 0)
            {
                string at = open.Dequeue();
                if (at == node) break;
                foreach (string next in Session.Db.Constellation.Neighbours(at))
                    if (!from.ContainsKey(next) && !Tree.IsAllocated(next) && !Tree.IsBlocked(next)) { from[next] = at; open.Enqueue(next); }
            }
            if (!from.ContainsKey(node)) return way;
            var shorter = new List<string>();
            for (string at = node; at != null && !_planned.Contains(at); at = from[at]) shorter.Add(at);
            return way.Count == 0 || shorter.Count < way.Count ? shorter : way;
        }

        private void Plan(string node)
        {
            if (_planned.Contains(node)) { _planned.Clear(); Refresh(); return; }
            List<string> way = WayTo(node);
            if (way.Count == 0) return;
            if (_planned.Count + way.Count > Tree.PointsAvailable) { Owner.Say("That needs " + way.Count + (way.Count == 1 ? " more point" : " more points")); return; }
            _planned.UnionWith(way);
            Refresh();
        }

        private void Apply()
        {
            bool any = true;
            while (any)
            {
                any = false;
                foreach (string id in new List<string>(_planned)) if (Tree.TryAllocate(id)) { _planned.Remove(id); any = true; Ui.Sound?.Invoke("sfx_ui_passive_allocate"); }
            }
            _planned.Clear();
            Refresh();
        }

        private void GiveBack(string node)
        {
            if (!Tree.IsAllocated(node)) return;
            if (!Tree.CanRespec) Owner.Say("You can take points back in town");
            else if (!Tree.TryRefund(node)) Owner.Say("Other stars depend on this one");
            Refresh();
        }

        private void ShowPath(string node)
        {
            _path.Clear();
            if (node != null) _path.UnionWith(WayTo(node));
            _lines.MarkDirtyRepaint();
        }

        private void Refresh()
        {
            _points.text = (Tree.PointsAvailable - _planned.Count) + " to spend, " + Tree.PointsSpent + " of " + Tree.PointsTotal + " used" + (_planned.Count > 0 ? ", " + _planned.Count + " planned" : "");
            _apply.SetEnabled(_planned.Count > 0);
            _undo.SetEnabled(_planned.Count > 0);
            foreach (VisualElement v in _stars.Values) v.MarkDirtyRepaint();
            _lines.MarkDirtyRepaint();
        }

        private void Tip(VisualElement box, ConstellationNodeDef n)
        {
            Ui.Label(box, n.Name, "ds-tooltip-name");
            Ui.Label(box, n.Description);
            if (n.Type == "keystone") Ui.Label(box, "Changes how you play.", "ds-bad");
            if (Tree.IsBlocked(n.Id)) Ui.Label(box, "The start of another calling.", "ds-faint");
            else if (Tree.IsAllocated(n.Id)) Ui.Label(box, "Taken", "ds-good");
            else if (_planned.Contains(n.Id)) Ui.Label(box, "Planned", "ds-amber");
            else
            {
                int need = WayTo(n.Id).Count;
                Ui.Label(box, "Needs " + need + (need == 1 ? " point" : " points"), "ds-faint");
            }
        }

        // ------------------------------------------------------------------ view

        private void Centre()
        {
            float w = _view.contentRect.width, h = _view.contentRect.height;
            if (float.IsNaN(w) || w <= 0) return;
            _placed = true;
            ConstellationNodeDef start = Session.Db.Nodes.Get(Tree.StartNode);
            // The way inwards from the start should be in view, so look a little towards the centre.
            _pan = new Vector2(w / 2, h / 2) - new Vector2((float)start.X, (float)start.Y) * 0.75f * _zoom;
            Move();
        }

        private void Move()
        {
            _chart.style.translate = new Translate(_pan.x, _pan.y);
            _chart.style.scale = new Scale(new Vector3(_zoom, _zoom, 1));
        }

        private void Zoom(WheelEvent e)
        {
            float before = _zoom;
            _zoom = Mathf.Clamp(_zoom * (e.delta.y > 0 ? 0.88f : 1 / 0.88f), 0.45f, 2.5f);
            Vector2 at = e.localMousePosition;
            _pan = at - (at - _pan) * (_zoom / before);
            Move();
            e.StopPropagation();
        }

        private static void DrawSky(MeshGenerationContext ctx)
        {
            Rect r = ctx.visualElement.contentRect;
            Painter2D p = ctx.painter2D;
            var random = new System.Random(1928);
            for (int i = 0; i < 260; i++)
            {
                float b = 0.1f + 0.35f * (float)random.NextDouble();
                p.fillColor = new Color(0.8f, 0.85f, 0.95f, b);
                p.BeginPath();
                p.Arc(new Vector2((float)random.NextDouble() * r.width, (float)random.NextDouble() * r.height), 0.6f + (float)random.NextDouble(), 0, 360);
                p.Fill();
            }
        }

        private bool Lit(string id) => Tree.IsAllocated(id);

        private void DrawLines(MeshGenerationContext ctx)
        {
            Painter2D p = ctx.painter2D;
            foreach (ConstellationEdge e in Session.Db.ConstellationData.Edges)
            {
                ConstellationNodeDef a = Session.Db.Nodes.Get(e.From), b = Session.Db.Nodes.Get(e.To);
                bool lit = Lit(e.From) && Lit(e.To);
                bool Way(string id) => _path.Contains(id) || _planned.Contains(id);
                bool way = !lit && (Way(e.From) || Lit(e.From)) && (Way(e.To) || Lit(e.To));
                p.strokeColor = lit ? Ui.LineBright : way ? Ui.Safe : Ui.Rgb(0x33405A);
                p.lineWidth = lit ? 3 : way ? 2.5f : 1.4f;
                p.BeginPath();
                p.MoveTo(new Vector2((float)a.X, (float)a.Y));
                p.LineTo(new Vector2((float)b.X, (float)b.Y));
                p.Stroke();
            }
        }

        private void DrawStar(MeshGenerationContext ctx, ConstellationNodeDef n)
        {
            Painter2D p = ctx.painter2D;
            Rect r = ctx.visualElement.contentRect;
            Vector2 c = r.center;
            float size = r.width / 2 - 2;
            bool lit = Lit(n.Id), planned = _planned.Contains(n.Id), next = Tree.IsReachable(n.Id), blocked = Tree.IsBlocked(n.Id);
            Color color = lit ? Ui.Title : planned ? Ui.Safe : blocked ? Ui.Rgb(0x2A3142) : next ? Ui.Rgb(0xB9C6DC) : Ui.Rgb(0x5A5F6E);
            p.strokeColor = color;
            p.fillColor = lit || planned ? color : Ui.Rgb(0x121A28);
            p.lineWidth = next || lit ? 2 : 1.5f;
            if (_search.Length > 1 && (n.Name + " " + n.Description).IndexOf(_search, StringComparison.OrdinalIgnoreCase) >= 0)
            {
                p.strokeColor = Ui.Hue;
                p.lineWidth = 3;
            }
            p.BeginPath();
            if (n.Type == "minor") p.Arc(c, size * 0.8f, 0, 360);
            else
            {
                int rays = n.Type == "notable" ? 4 : 8;
                for (int i = 0; i < rays * 2; i++)
                {
                    float a = Mathf.PI * i / rays - Mathf.PI / 2, d = i % 2 == 0 ? size : size * (n.Type == "notable" ? 0.45f : 0.68f);
                    var at = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * d;
                    if (i == 0) p.MoveTo(at); else p.LineTo(at);
                }
                p.ClosePath();
            }
            p.Fill();
            p.Stroke();
            if (n.Type != "keystone") return;
            p.strokeColor = lit ? Ui.LineBright : Ui.LineDim;
            p.lineWidth = 2;
            p.BeginPath(); p.Arc(c, size, 0, 360); p.Stroke();
        }
    }
}

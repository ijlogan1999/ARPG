using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Game.Items;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Enemy life bars, damage numbers and the names of items on the ground (UI_SPEC 4.1, 4.9).</summary>
    public sealed class WorldOverlay
    {
        private const int MaxNumbers = 40;
        private const float LabelSeconds = 8;
        private readonly GameUi _ui;
        private readonly VisualElement _layer;
        private readonly Dictionary<Monster, EnemyBar> _bars = new Dictionary<Monster, EnemyBar>();
        private readonly List<Monster> _gone = new List<Monster>();
        private readonly List<Number> _numbers = new List<Number>();
        private readonly Dictionary<LootView, Label> _labels = new Dictionary<LootView, Label>();
        private readonly List<LootView> _picked = new List<LootView>();
        private readonly List<Rect> _taken = new List<Rect>();

        private sealed class EnemyBar { public VisualElement Root; public Bar Bar; public float SeenUntil; }
        private sealed class Number { public Label Label; public Vector3 At; public float Age, Drift; }

        /// <summary>Creates the layer.</summary>
        public WorldOverlay(GameUi ui, VisualElement layer)
        {
            _ui = ui;
            _layer = layer;
        }

        /// <summary>Items lying on the ground.</summary>
        public IReadOnlyList<LootView> Loot { get; set; } = new List<LootView>();
        /// <summary>True while every label is wanted.</summary>
        public bool ShowAllLabels { get; set; }

        /// <summary>Shows a hit on an enemy.</summary>
        public void OnHit(Monster m, DamageResult r)
        {
            if (!_bars.TryGetValue(m, out EnemyBar bar)) _bars[m] = bar = CreateBar(m);
            bar.SeenUntil = Time.time + 6;
            if (r.IsDot || (r.TotalTaken < 0.5 && !r.Evaded)) return;
            if (_numbers.Count >= MaxNumbers) { _numbers[0].Label.RemoveFromHierarchy(); _numbers.RemoveAt(0); }
            Label l = Ui.Label(_layer, r.Evaded ? "miss" : r.TotalTaken.ToString("0") + (r.IsCrit ? "!" : ""), "ds-number");
            l.style.width = 80;
            l.style.fontSize = r.IsCrit ? 30 : 20;
            l.style.color = r.Evaded ? Ui.Dim : r.Damage.Eldritch > r.TotalTaken / 2 ? Ui.Hue : r.IsCrit ? Ui.LineBright : Ui.Title;
            _numbers.Add(new Number { Label = l, At = m.Position.ToUnity() + Vector3.up * 1.9f, Drift = Random.Range(-26f, 26f) });
        }

        private EnemyBar CreateBar(Monster m)
        {
            var b = new EnemyBar { Root = Ui.Box(_layer), Bar = new Bar(76, 7, Ui.Rgb(0xB03434)) };
            b.Root.style.position = Position.Absolute;
            b.Root.style.alignItems = Align.Center;
            b.Root.style.translate = new Translate(Length.Percent(-50), Length.Percent(-100));
            if (m.Rarity != MonsterRarity.Normal)
                Ui.Label(b.Root, m.Enemy.Name, "ds-small").style.color = m.Rarity == MonsterRarity.Magic ? Ui.Rgb(0x6E9CFF) : Ui.Rgb(0xF2D54A);
            b.Root.Add(b.Bar);
            return b;
        }

        /// <summary>Moves everything; returns the boss that is being fought, or null.</summary>
        public AiAgent Tick(float dt)
        {
            Camera cam = _ui.Host.WorldCamera;
            _gone.Clear();
            Monster big = null;
            foreach (KeyValuePair<Monster, EnemyBar> e in _bars)
            {
                Monster m = e.Key;
                if (!m.IsAlive || Time.time > e.Value.SeenUntil) { _gone.Add(m); continue; }
                bool boss = m.Rarity >= MonsterRarity.Unique;
                if (boss) big = m;
                bool seen = _ui.ToPanel(cam, m.Position.ToUnity() + Vector3.up * 2.2f, out Vector2 at) && !boss;
                e.Value.Root.Show(seen);
                e.Value.Root.style.left = at.x;
                e.Value.Root.style.top = at.y;
                e.Value.Bar.Set((float)(m.Life.Current / m.Life.Max), dt);
            }
            foreach (Monster m in _gone) { _bars[m].Root.RemoveFromHierarchy(); _bars.Remove(m); }
            TickNumbers(cam, dt);
            TickLabels(cam);
            if (big != null)
                foreach (AiAgent a in _ui.Session.Director.Agents) if (a.Monster == big) return a;
            // The great skeleton is announced when it wakes, not when it is first hit.
            AiAgent awake = _ui.Session.Boss;
            return awake?.Behaviour is GreatSkeletonBehaviour && _ui.Session.Player.IsAlive ? awake : null;
        }

        private void TickNumbers(Camera cam, float dt)
        {
            for (int i = _numbers.Count - 1; i >= 0; i--)
            {
                Number n = _numbers[i];
                n.Age += dt;
                if (n.Age > 0.8f) { n.Label.RemoveFromHierarchy(); _numbers.RemoveAt(i); continue; }
                n.Label.Show(_ui.ToPanel(cam, n.At, out Vector2 at));
                n.Label.style.left = at.x + n.Drift * (1 + n.Age) - 40;
                n.Label.style.top = at.y - 90 * n.Age;
                n.Label.style.opacity = 1 - Mathf.Max(0, n.Age - 0.4f) / 0.4f;
            }
        }

        private void TickLabels(Camera cam)
        {
            _picked.Clear();
            foreach (LootView l in _labels.Keys) if (l == null || l.Taken) _picked.Add(l);
            foreach (LootView l in _picked) { _labels[l].RemoveFromHierarchy(); _labels.Remove(l); }
            _taken.Clear();
            foreach (LootView l in Loot)
            {
                bool plain = l.Item.Kind == ItemKind.Equipment && RarityIds.Rank(l.Item.Rarity) < RarityIds.Rank(RarityIds.Rare);
                bool show = ShowAllLabels || !plain || l.Age < LabelSeconds;
                if (!_labels.TryGetValue(l, out Label label))
                {
                    if (!show) continue;
                    _labels[l] = label = Ui.Label(_layer, l.Label, "ds-world-label");
                    label.style.color = Ui.RarityColor(l.Item);
                    label.Border(Ui.RarityBorder(l.Item));
                }
                show &= _ui.ToPanel(cam, l.transform.position + Vector3.up * 0.4f, out Vector2 at);
                label.Show(show);
                if (!show) continue;
                float w = label.resolvedStyle.width, h = label.resolvedStyle.height;
                if (float.IsNaN(w)) continue;
                var r = new Rect(at.x - w / 2, at.y - h, w, h);
                for (int tries = 0; tries < 12; tries++)
                {
                    int hit = _taken.FindIndex(t => t.Overlaps(r));
                    if (hit < 0) break;
                    r.y = _taken[hit].yMin - h - 1; // names that would cover each other stack upwards
                }
                _taken.Add(r);
                label.style.left = r.x;
                label.style.top = r.y;
            }
        }
    }
}

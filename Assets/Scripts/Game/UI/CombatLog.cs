using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Session;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>The last things that happened, newest at the bottom. Damage over time is left out: it would push out the rest.</summary>
    public sealed class CombatLog : VisualElement, IDisposable
    {
        private const int Most = 14;
        private readonly GameSession _s;
        private readonly List<IDisposable> _subscriptions = new List<IDisposable>();

        /// <summary>Starts listening; hidden at first.</summary>
        public CombatLog(GameSession session)
        {
            _s = session;
            name = "combat-log";
            AddToClassList("ds-backed");
            pickingMode = PickingMode.Ignore;
            style.width = 430;
            style.minHeight = 40;
            _subscriptions.Add(_s.Bus.Subscribe<OnDamageDealt>(e => OnDamage(e.Result)));
            _subscriptions.Add(_s.Bus.Subscribe<OnEntityKilled>(e => { if (e.Victim is Monster m) Add(Name(m) + (e.IsHallucination ? " was never there" : " dies"), Ui.Safe); }));
            _subscriptions.Add(_s.Bus.Subscribe<OnItemPickedUp>(e => Add("Picked up: " + _s.Catalog.DisplayName(e.Item), Ui.RarityColor(e.Item))));
            _subscriptions.Add(_s.Bus.Subscribe<OnLevelUp>(e => Add("Level " + e.NewLevel, Ui.Title)));
            this.Show(false);
        }

        private static string Name(Monster m) => m.Enemy.Name;

        private void OnDamage(DamageResult r)
        {
            if (r.IsDot) return;
            bool mine = ReferenceEquals(r.Target, _s.Player);
            string foe = r.Source is Monster by ? Name(by) : "Something";
            if (mine)
            {
                if (r.Ignored) Add("You roll through a blow of " + foe, Ui.Line);
                else if (r.Evaded) Add("You evade " + foe, Ui.Line);
                else if (r.Blocked) Add("You block " + foe, Ui.Line);
                else if (r.TotalTaken > 0) Add(foe + " hits you for " + r.TotalTaken.ToString("0") + Kind(r.Damage) + (r.WardAbsorbed >= 1 ? ", Ward takes " + r.WardAbsorbed.ToString("0") : ""), Ui.Bad);
            }
            else if (r.Target is Monster m && !r.Ignored && r.TotalTaken > 0)
                Add((ReferenceEquals(r.Source, _s.Player) ? "You hit " : "Your ally hits ") + Name(m) + " for " + r.TotalTaken.ToString("0") + Kind(r.Damage) + (r.IsCrit ? ", critical" : ""), r.IsCrit ? Ui.Title : Ui.LineBright);
        }

        // The element that did most of it.
        private static string Kind(DamageByType d)
        {
            double half = d.Total / 2;
            return d.Fire > half ? " fire" : d.Cold > half ? " cold" : d.Lightning > half ? " lightning" : d.Eldritch > half ? " eldritch" : "";
        }

        private void Add(string text, Color color)
        {
            Label l;
            if (childCount >= Most) { l = (Label)this[0]; l.RemoveFromHierarchy(); l.text = text; Add(l); }
            else l = Ui.Label(this, text, "ds-small");
            l.pickingMode = PickingMode.Ignore;
            l.style.color = color;
        }

        /// <summary>Stops listening.</summary>
        public void Dispose()
        {
            foreach (IDisposable s in _subscriptions) s.Dispose();
        }
    }
}

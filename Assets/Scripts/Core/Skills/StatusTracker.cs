using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// Applies <see cref="StatusApplication"/>s as timed <see cref="StatModifier"/> bundles on target stat sheets
    /// (buffs, curses, marks, roots) and removes them when they expire. Re-applying the same status refreshes it
    /// (recast refreshes, SKILLS 5.2). One player curse per target: a new curse replaces the old one. Bosses take curse
    /// effects at <see cref="BossCursePotency"/> (numeric values scaled, flags unchanged); bosses and uniques use a
    /// status's substitute modifiers when it has them (Undertow root → slow). Modifier source = status id.
    /// </summary>
    public sealed class StatusTracker
    {
        /// <summary>Curse potency on bosses (SKILLS 5.2: 50 %).</summary>
        public const double BossCursePotency = 0.5;

        private sealed class Entry
        {
            public StatCollection Target;
            public StatusApplication App;
            public double Remaining;
        }

        private readonly List<Entry> _entries = new List<Entry>();

        /// <summary>Number of live statuses (all targets).</summary>
        public int Count => _entries.Count;

        /// <summary>
        /// Applies a status to a target. <paramref name="rarity"/> drives boss potency and substitute modifiers.
        /// Returns the modifiers actually added (empty when the status has none).
        /// </summary>
        public List<StatModifier> Apply(StatCollection target, StatusApplication app, MonsterRarity rarity = MonsterRarity.Normal)
        {
            if (target == null) throw new ArgumentNullException(nameof(target));
            if (app == null) throw new ArgumentNullException(nameof(app));
            Remove(target, app.StatusId);
            if (app.IsCurse)
                for (int i = _entries.Count - 1; i >= 0; i--)
                    if (_entries[i].Target == target && _entries[i].App.IsCurse) RemoveAt(i);

            bool bossOrUnique = rarity == MonsterRarity.Boss || rarity == MonsterRarity.Unique;
            List<StatModifier> source = bossOrUnique && app.SubstituteMods.Count > 0 ? app.SubstituteMods : app.Mods;
            double potency = app.IsCurse && rarity == MonsterRarity.Boss ? BossCursePotency : 1.0;
            var added = new List<StatModifier>(source.Count);
            foreach (StatModifier m in source)
            {
                StatModifier mod = m;
                bool isFlag = target.Registry.TryGet(m.Stat, out StatDefinition def) && def.Kind == StatKind.Flag;
                if (potency != 1.0 && !isFlag)
                    mod = new StatModifier(m.Stat, m.Kind, m.Value * potency, app.StatusId, m.TagsRequired, m.Condition, m.Priority);
                else if (m.Source != app.StatusId)
                    mod = new StatModifier(m.Stat, m.Kind, m.Value, app.StatusId, m.TagsRequired, m.Condition, m.Priority);
                target.AddModifier(mod);
                added.Add(mod);
            }
            _entries.Add(new Entry { Target = target, App = app, Remaining = app.DurationS > 0 ? app.DurationS : double.PositiveInfinity });
            return added;
        }

        /// <summary>True when the status is live on the target.</summary>
        public bool IsActive(StatCollection target, string statusId) => IndexOf(target, statusId) >= 0;

        /// <summary>Seconds left (0 when not active; +∞ for permanent statuses).</summary>
        public double Remaining(StatCollection target, string statusId)
        {
            int i = IndexOf(target, statusId);
            return i >= 0 ? _entries[i].Remaining : 0;
        }

        /// <summary>Number of targets carrying a status (Dead Man's Mark keeps 1).</summary>
        public int TargetsWith(string statusId)
        {
            int n = 0;
            foreach (Entry e in _entries) if (e.App.StatusId == statusId) n++;
            return n;
        }

        /// <summary>Removes a status early (broken buff, cleanse, target died). Returns true when it was live.</summary>
        public bool Remove(StatCollection target, string statusId)
        {
            int i = IndexOf(target, statusId);
            if (i < 0) return false;
            RemoveAt(i);
            return true;
        }

        /// <summary>The statuses on a target, oldest first (a copy).</summary>
        public List<StatusApplication> On(StatCollection target)
        {
            var list = new List<StatusApplication>();
            foreach (Entry e in _entries) if (e.Target == target) list.Add(e.App);
            return list;
        }

        /// <summary>Removes every status from a target (death, despawn).</summary>
        public void RemoveAll(StatCollection target)
        {
            for (int i = _entries.Count - 1; i >= 0; i--) if (_entries[i].Target == target) RemoveAt(i);
        }

        /// <summary>Removes the oldest holder of a status when more than <paramref name="maxTargets"/> carry it.</summary>
        public void EnforceMaxTargets(string statusId, int maxTargets)
        {
            if (maxTargets <= 0) return;
            while (TargetsWith(statusId) > maxTargets)
                for (int i = 0; i < _entries.Count; i++)
                    if (_entries[i].App.StatusId == statusId) { RemoveAt(i); break; }
        }

        /// <summary>Advances timers and removes expired statuses.</summary>
        public void Tick(double dt)
        {
            for (int i = _entries.Count - 1; i >= 0; i--)
            {
                _entries[i].Remaining -= dt;
                if (_entries[i].Remaining <= 0) RemoveAt(i);
            }
        }

        private int IndexOf(StatCollection target, string statusId)
        {
            for (int i = 0; i < _entries.Count; i++)
                if (_entries[i].Target == target && _entries[i].App.StatusId == statusId) return i;
            return -1;
        }

        private void RemoveAt(int i)
        {
            Entry e = _entries[i];
            e.Target.RemoveModifiersFromSource(e.App.StatusId);
            _entries.RemoveAt(i);
        }
    }
}

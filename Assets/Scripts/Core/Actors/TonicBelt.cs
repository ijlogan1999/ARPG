using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Actors
{
    /// <summary>Outcome of pressing a tonic key.</summary>
    public enum TonicUseResult
    {
        /// <summary>Drunk.</summary>
        Ok,
        /// <summary>Slot empty.</summary>
        NoTonic,
        /// <summary>Not enough charges.</summary>
        NotEnoughCharges,
        /// <summary>Used less than 0.5 s ago.</summary>
        TooSoon,
        /// <summary>Dead or input locked.</summary>
        CannotAct,
    }

    /// <summary>One tonic slot: a base type and its charges.</summary>
    public sealed class TonicSlot
    {
        internal double SinceUse = double.MaxValue / 4;

        /// <summary>Creates a slot holding <paramref name="tonic"/> (full).</summary>
        public TonicSlot(TonicBaseDef tonic)
        {
            Tonic = tonic;
            Charges = tonic != null ? tonic.MaxCharges + MaxChargesBonus : 0;
        }

        /// <summary>The base type, or null when empty.</summary>
        public TonicBaseDef Tonic { get; internal set; }

        private double _charges;

        /// <summary>Current charges, clamped to [0, <see cref="MaxCharges"/>] (fractional charges accumulate from <c>tonic_charges_gained_pct</c>). Settable for saves.</summary>
        public double Charges
        {
            get => _charges;
            set => _charges = Math.Max(0, Math.Min(MaxCharges, value));
        }

        /// <summary>Extra max charges from item affixes (set by the Items layer).</summary>
        public int MaxChargesBonus { get; set; }

        /// <summary>Maximum charges.</summary>
        public double MaxCharges => Tonic != null ? Tonic.MaxCharges + MaxChargesBonus : 0;

        /// <summary>Charges per use.</summary>
        public int ChargesPerUse => Tonic?.ChargesPerUse ?? 0;

        /// <summary>Full uses available.</summary>
        public int Uses => ChargesPerUse > 0 ? (int)Math.Floor(Charges / ChargesPerUse + 1e-9) : 0;
    }

    /// <summary>
    /// The two tonic slots (MECHANICS 8, tonics.json): charges, 0.5 s gap per tonic, concurrent recovery
    /// instances, charges on kill by rarity (× tonic_charges_gained_pct, both slots), refill at havens and on
    /// respawn, tonic_effect_pct / tonic_recovery_speed_pct, Life-tonic instant sanity and Laudanum's side effect.
    /// </summary>
    public sealed class TonicBelt
    {
        private readonly GameDatabase _db;
        private readonly Character _owner;
        private readonly TonicSlot[] _slots;
        private readonly List<Recovery> _active = new List<Recovery>();
        private readonly Dictionary<string, double> _sideEffects = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly List<string> _expired = new List<string>();

        private sealed class Recovery
        {
            public double LifePerSec, WillPerSec, SanityPerSec, Remaining;
        }

        /// <summary>Creates the belt with the default loadout (smallest life tonic + Laudanum).</summary>
        public TonicBelt(GameDatabase db, Character owner)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _owner = owner ?? throw new ArgumentNullException(nameof(owner));
            _slots = new TonicSlot[(int)db.Constants.Tonics.Slots];
            TonicBaseDef life = null;
            foreach (TonicBaseDef t in db.Tonics)
                if (t.Kind == "life" && (life == null || t.DropLevel < life.DropLevel)) life = t;
            TonicBaseDef sanity = db.Tonics.TryGet(db.Constants.Tonics.SanityTonicBase, out TonicBaseDef s) ? s : null;
            for (int i = 0; i < _slots.Length; i++) _slots[i] = new TonicSlot(i == 0 ? life : i == 1 ? sanity : null);
        }

        /// <summary>The slots (index 0 = key 1).</summary>
        public IReadOnlyList<TonicSlot> Slots => _slots;

        /// <summary>Recovery instances currently running.</summary>
        public int ActiveRecoveries => _active.Count;

        /// <summary>Puts a tonic base in a slot (full charges), or empties it with null.</summary>
        public void Equip(int slot, TonicBaseDef tonic)
        {
            _slots[slot].Tonic = tonic;
            _slots[slot].Charges = _slots[slot].MaxCharges;
        }

        /// <summary>Drinks the tonic in <paramref name="slot"/>.</summary>
        public TonicUseResult TryUse(int slot)
        {
            if (slot < 0 || slot >= _slots.Length) throw new ArgumentOutOfRangeException(nameof(slot));
            TonicSlot s = _slots[slot];
            if (s.Tonic == null) return TonicUseResult.NoTonic;
            if (!_owner.IsAlive || _owner.IsInputLocked) return TonicUseResult.CannotAct;
            if (s.SinceUse < _db.Constants.Tonics.UseGap) return TonicUseResult.TooSoon;
            if (s.Charges + 1e-9 < s.ChargesPerUse) return TonicUseResult.NotEnoughCharges;
            s.Charges -= s.ChargesPerUse;
            s.SinceUse = 0;

            StatCollection st = _owner.Stats;
            double effect = Math.Max(0, 1 + st.Get("tonic_effect_pct") / 100.0);
            double duration = s.Tonic.DurationS / Math.Max(0.01, 1 + st.Get("tonic_recovery_speed_pct") / 100.0);
            TonicBaseRecover r = s.Tonic.Recover;
            double life = (r.LifePctOfMax ?? 0) / 100.0 * _owner.Life.Max * effect;
            double will = (r.WillPctOfMax ?? 0) / 100.0 * _owner.Will.Max * effect;
            double sanity = (r.Sanity ?? 0) * effect;
            if (duration <= 0)
            {
                _owner.HealLife(life);
                _owner.Will.Add(will);
                _owner.SanitySystem?.Restore(sanity, 100, "tonic");
            }
            else if (life > 0 || will > 0 || sanity > 0)
                _active.Add(new Recovery { LifePerSec = life / duration, WillPerSec = will / duration, SanityPerSec = sanity / duration, Remaining = duration });

            if (r.SanityInstant.HasValue && r.SanityInstant.Value > 0) _owner.SanitySystem?.Restore(r.SanityInstant.Value * effect, 100, "tonic");

            if (s.Tonic.SideEffect != null && s.Tonic.SideEffect.Mods.Count > 0)
            {
                string source = "status_tonic_" + s.Tonic.Id;
                st.RemoveModifiersFromSource(source);
                foreach (StatMod m in s.Tonic.SideEffect.Mods) st.AddModifier(StatModifier.FromData(m, source));
                _sideEffects[source] = s.Tonic.SideEffect.DurationS;
            }
            return TonicUseResult.Ok;
        }

        /// <summary>Advances recovery instances, side effects and use gaps.</summary>
        public void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            foreach (TonicSlot s in _slots) s.SinceUse += deltaSeconds;
            for (int i = _active.Count - 1; i >= 0; i--)
            {
                Recovery r = _active[i];
                double dt = Math.Min(deltaSeconds, r.Remaining);
                r.Remaining -= deltaSeconds;
                if (_owner.IsAlive)
                {
                    if (r.LifePerSec > 0) _owner.HealLife(r.LifePerSec * dt);
                    if (r.WillPerSec > 0) _owner.Will.Add(r.WillPerSec * dt);
                    if (r.SanityPerSec > 0) _owner.SanitySystem?.Restore(r.SanityPerSec * dt, 100, "tonic");
                }
                if (r.Remaining <= 1e-9) _active.RemoveAt(i);
            }
            if (_sideEffects.Count > 0)
            {
                _expired.Clear();
                foreach (string key in new List<string>(_sideEffects.Keys))
                {
                    double left = _sideEffects[key] - deltaSeconds;
                    if (left <= 1e-9) _expired.Add(key);
                    else _sideEffects[key] = left;
                }
                foreach (string key in _expired) { _sideEffects.Remove(key); _owner.Stats.RemoveModifiersFromSource(key); }
            }
        }

        /// <summary>Charges a kill grants before <c>tonic_charges_gained_pct</c> (rarity, Unseen 2, hallucination 0).</summary>
        public double ChargesForKill(MonsterRarity rarity, bool isUnseen, bool isHallucination)
        {
            var t = _db.Constants.Tonics;
            if (isHallucination) return t.HallucinationKillCharges;
            if (isUnseen) return t.UnseenKillCharges;
            var c = t.ChargesOnKill;
            switch (rarity)
            {
                case MonsterRarity.Normal: return c.Normal;
                case MonsterRarity.Magic: return c.Magic;
                case MonsterRarity.Rare: return c.Rare;
                case MonsterRarity.Unique: return c.Unique;
                default: return c.Boss;
            }
        }

        /// <summary>Grants kill charges to both tonics.</summary>
        public void OnKill(MonsterRarity rarity, bool isUnseen, bool isHallucination) => AddCharges(ChargesForKill(rarity, isUnseen, isHallucination));

        /// <summary>Boss phase change: +10 charges to both tonics.</summary>
        public void OnBossPhaseChange() => AddCharges(_db.Constants.Tonics.BossPhaseChangeCharges);

        /// <summary>Adds charges (× (1 + tonic_charges_gained_pct/100)) to every tonic, capped at max.</summary>
        public void AddCharges(double raw)
        {
            if (raw <= 0) return;
            double amount = raw * Math.Max(0, 1 + _owner.Stats.Get("tonic_charges_gained_pct") / 100.0);
            foreach (TonicSlot s in _slots)
                if (s.Tonic != null) s.Charges = Math.Min(s.MaxCharges, s.Charges + amount);
        }

        /// <summary>Fills every tonic (safe haven, respawn).</summary>
        public void RefillAll()
        {
            foreach (TonicSlot s in _slots) s.Charges = s.MaxCharges;
        }

        /// <summary>Stops running recoveries and side effects (respawn).</summary>
        public void ClearEffects()
        {
            _active.Clear();
            foreach (string key in _sideEffects.Keys) _owner.Stats.RemoveModifiersFromSource(key);
            _sideEffects.Clear();
        }
    }
}

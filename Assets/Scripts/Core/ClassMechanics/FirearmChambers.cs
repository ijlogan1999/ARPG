using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.ClassMechanics
{
    /// <summary>One firearm use's rounds (for the HUD cylinder and the hit).</summary>
    public sealed class ShotInfo
    {
        /// <summary>Rounds consumed by this use.</summary>
        public int RoundsFired;
        /// <summary>Rounds left after it.</summary>
        public int RoundsLeft;
        /// <summary>The shot used an Inscribed round (Gunfighter: one of the last N rounds).</summary>
        public bool Inscribed;
        /// <summary>The shot fired the last round of the cylinder/magazine (Dead Man's Hand: guaranteed crit).</summary>
        public bool LastRound;
        /// <summary>Active Inscription id when <see cref="Inscribed"/>, else null.</summary>
        public string InscriptionId;
        /// <summary>Sanity the Inscription costs for this shot (Star-Metal: 1), already paid by the runtime.</summary>
        public double SanityCost;
    }

    /// <summary>
    /// Chambers and Inscribed Rounds (CLASSES 2, <c>classes.json gunfighter.signature</c>). Rounds per firearm from
    /// the item base (<c>chambers</c>, +<c>chamber_count_flat</c>, ×5 for Tommy Guns), reload time from the base
    /// (÷ (1 + <c>reload_speed_pct</c>/100)), −30 % move speed while reloading, auto-reload when attacking empty, manual
    /// reload (class action). Gunfighter only: dodge-reload (+2/+1/+8/+1 rounds, +<c>reload_on_dodge_flat</c>, ×4 for
    /// Tommy Guns; cancels a running reload, keeping loaded rounds) and Inscribed Rounds (last N rounds of every
    /// cylinder: +40 % more damage, 50 % converted to the Inscription's element, its effect; unlock levels 1/4/8/11).
    /// Chambers and reload apply to every class that wields a firearm (D60).
    /// </summary>
    public sealed class FirearmChambers
    {
        /// <summary>Modifier source for the reload move-speed penalty.</summary>
        public const string ReloadModifierSource = "class:chambers:reload";
        /// <summary>Phosphor light pool radius (m) — CLASSES.md text; not in classes.json.</summary>
        public const double PhosphorLightRadiusM = 2.0;
        /// <summary>Phosphor light pool duration (s) — CLASSES.md text; not in classes.json.</summary>
        public const double PhosphorLightDurationS = 3.0;

        private readonly ClassSignature _sig;
        private readonly StatCollection _stats;
        private WeaponProfile _weapon;
        private double _reloadRemaining;

        /// <summary>Creates the mechanic. <paramref name="isGunfighter"/> enables dodge-reload and Inscribed Rounds.</summary>
        public FirearmChambers(ClassSignature chambersSignature, StatCollection ownerStats, bool isGunfighter)
        {
            _sig = chambersSignature ?? throw new ArgumentNullException(nameof(chambersSignature));
            if (_sig.Id != "chambers") throw new ArgumentException("signature '" + _sig.Id + "' is not chambers");
            _stats = ownerStats ?? throw new ArgumentNullException(nameof(ownerStats));
            IsGunfighter = isGunfighter;
            if (isGunfighter && _sig.Inscriptions.Count > 0) ActiveInscription = _sig.Inscriptions[0].Id;
        }

        /// <summary>Creates the mechanic from the database (the rules live on the <c>gunfighter</c> class).</summary>
        public static FirearmChambers FromDatabase(GameDatabase db, StatCollection ownerStats, string classId) =>
            new FirearmChambers(db.Classes.Get("gunfighter").Signature, ownerStats, classId == "gunfighter");

        /// <summary>Dodge-reload and Inscribed Rounds are on.</summary>
        public bool IsGunfighter { get; }

        /// <summary>Equipped firearm, or null.</summary>
        public WeaponProfile Weapon => _weapon;

        /// <summary>Rounds loaded.</summary>
        public int Rounds { get; private set; }

        /// <summary>True while reloading.</summary>
        public bool IsReloading => _reloadRemaining > 0;

        /// <summary>Seconds of reload left.</summary>
        public double ReloadRemaining => _reloadRemaining;

        /// <summary>Attacking with an empty firearm starts a reload.</summary>
        public bool AutoReloadWhenEmpty => _sig.AutoReloadWhenEmpty ?? true;

        /// <summary>Active Inscription id (Gunfighter), or null.</summary>
        public string ActiveInscription { get; private set; }

        private bool IsTommy => _weapon != null && _weapon.ItemClass == "tommy_gun";

        /// <summary>Cylinder/magazine size: base chambers + <c>chamber_count_flat</c> (×5 for Tommy Guns). 0 without a firearm.</summary>
        public int Capacity
        {
            get
            {
                if (_weapon == null || !_weapon.IsFirearm) return 0;
                int add = _stats.GetInt("chamber_count_flat") * (IsTommy ? 5 : 1);
                return Math.Max(1, (int)Math.Round(_weapon.Chambers) + add);
            }
        }

        /// <summary>Reload time (s): base ÷ (1 + <c>reload_speed_pct</c>/100).</summary>
        public double ReloadTimeS => _weapon == null ? 0 : _weapon.ReloadTimeS / Math.Max(0.2, 1 + _stats.Get("reload_speed_pct") / 100.0);

        /// <summary>Inscribed rounds per cylinder: base 1 + <c>inscribed_rounds_flat</c> (Gunfighter only).</summary>
        public int InscribedCount => IsGunfighter ? (int)(_sig.InscribedRoundsBase ?? 1) + _stats.GetInt("inscribed_rounds_flat") : 0;

        /// <summary>Equips a weapon (null or a non-firearm clears). A new firearm starts fully loaded.</summary>
        public void Equip(WeaponProfile weapon)
        {
            CancelReload();
            _weapon = weapon != null && weapon.IsFirearm ? weapon : null;
            Rounds = Capacity;
        }

        /// <summary>Starts a reload (manual class action or auto). False when full, already reloading or no firearm.</summary>
        public bool StartReload()
        {
            if (_weapon == null || IsReloading || Rounds >= Capacity) return false;
            _reloadRemaining = Math.Max(1e-6, ReloadTimeS);
            _stats.RemoveModifiersFromSource(ReloadModifierSource);
            _stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, _sig.ReloadMoveSpeedPct ?? -30, ReloadModifierSource));
            return true;
        }

        /// <summary>Advances a running reload; completes it (full cylinder) when done.</summary>
        public void Tick(double dt)
        {
            if (_reloadRemaining <= 0 || dt <= 0) return;
            _reloadRemaining -= dt;
            if (_reloadRemaining <= 0)
            {
                Rounds = Capacity;
                CancelReload();
            }
        }

        /// <summary>True when <paramref name="rounds"/> can be fired now.</summary>
        public bool CanFire(int rounds) => _weapon != null && !IsReloading && Rounds >= Math.Max(1, rounds);

        /// <summary>
        /// Consumes rounds for a firearm Rite use. Returns null (and starts an auto-reload when empty) if it cannot
        /// fire. Inscribed when the first round fired is among the last <see cref="InscribedCount"/>.
        /// </summary>
        public ShotInfo TryFire(int rounds)
        {
            rounds = Math.Max(1, rounds);
            if (!CanFire(rounds))
            {
                if (_weapon != null && !IsReloading && AutoReloadWhenEmpty && Rounds < rounds) StartReload();
                return null;
            }
            int before = Rounds;
            Rounds -= rounds;
            var shot = new ShotInfo { RoundsFired = rounds, RoundsLeft = Rounds, LastRound = Rounds == 0 };
            if (IsGunfighter && ActiveInscription != null && before <= InscribedCount)
            {
                shot.Inscribed = true;
                shot.InscriptionId = ActiveInscription;
                shot.SanityCost = Inscription(ActiveInscription).SanityCostPerShot;
            }
            return shot;
        }

        /// <summary>A dodge roll: Gunfighter dodge-reload (rounds by item class + <c>reload_on_dodge_flat</c>, ×4 Tommy). Cancels a running reload, keeping loaded rounds.</summary>
        public int OnDodge()
        {
            if (!IsGunfighter || _weapon == null) return 0;
            int add = 0;
            foreach (ClassSignatureDodgeReloadRound r in _sig.DodgeReloadRounds)
                if (r.ItemClass == _weapon.ItemClass) add = (int)r.Rounds;
            add += _stats.GetInt("reload_on_dodge_flat") * (IsTommy ? 4 : 1);
            CancelReload();
            int before = Rounds;
            Rounds = Math.Min(Capacity, Rounds + add);
            return Rounds - before;
        }

        /// <summary>Inscription definition by id (throws on unknown ids).</summary>
        public ClassSignatureInscription Inscription(string id)
        {
            foreach (ClassSignatureInscription i in _sig.Inscriptions) if (i.Id == id) return i;
            throw new KeyNotFoundException("unknown inscription '" + id + "'");
        }

        /// <summary>Inscriptions unlocked at a character level.</summary>
        public List<ClassSignatureInscription> UnlockedInscriptions(int characterLevel)
        {
            var list = new List<ClassSignatureInscription>();
            foreach (ClassSignatureInscription i in _sig.Inscriptions) if (characterLevel >= i.UnlockLevel) list.Add(i);
            return list;
        }

        /// <summary>Chooses the active Inscription: Gunfighter only, unlocked at <paramref name="characterLevel"/>, out of combat.</summary>
        public bool SetInscription(string id, int characterLevel, bool inCombat)
        {
            if (!IsGunfighter || inCombat) return false;
            ClassSignatureInscription ins = Inscription(id);
            if (characterLevel < ins.UnlockLevel) return false;
            ActiveInscription = id;
            return true;
        }

        /// <summary>
        /// Applies an Inscribed round to a hit: +<c>more_damage_pct</c> (40) more damage, <c>conversion_pct</c> (50)
        /// of every earlier damage type converted to the element, the Inscription's ailment chances, and its other
        /// mods as conditional mods.
        /// </summary>
        public void ApplyInscribed(HitTemplate hit, ShotInfo shot)
        {
            if (hit == null || shot == null || !shot.Inscribed) return;
            ClassSignatureInscription ins = Inscription(shot.InscriptionId);
            hit.Inscribed = true;
            hit.MoreMultiplier *= 1 + _sig.InscribedBonus.MoreDamagePct / 100.0;
            DamageType element = GameIds.ParseDamageType(ins.Element);
            foreach (DamageType t in GameIds.DamageTypes)
                if (t != element) hit.Conversions.Add(new DamageConversion(t, element, _sig.InscribedBonus.ConversionPct));
            foreach (StatMod m in ins.Mods)
            {
                if (m.Stat.EndsWith("_chance_pct", StringComparison.Ordinal))
                {
                    string ailment = m.Stat.Substring(0, m.Stat.Length - "_chance_pct".Length);
                    hit.AilmentChancePct[(int)GameIds.ParseAilment(ailment)] += m.Value;
                }
                else hit.ConditionalMods.Add(StatModifier.FromData(m, ins.Id));
            }
        }

        private void CancelReload()
        {
            _reloadRemaining = 0;
            _stats.RemoveModifiersFromSource(ReloadModifierSource);
        }
    }
}

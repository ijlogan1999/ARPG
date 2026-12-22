using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.ClassMechanics
{
    /// <summary>Outcome of <see cref="Fervour.TryTestify"/>: what the presentation layer spawns and the caller applies.</summary>
    public sealed class TestifyResult
    {
        /// <summary>Fervour consumed.</summary>
        public double FervourConsumed;
        /// <summary>Slam radius (m).</summary>
        public double RadiusM;
        /// <summary>Damage as % of main-hand damage (150 + 1 per Fervour above 60).</summary>
        public double DamagePctOfMainHand;
        /// <summary>Stun on normal/magic enemies (s).</summary>
        public double StunS;
        /// <summary>Poise damage on heavy enemies and bosses instead of the stun.</summary>
        public double HeavyPoiseDamage;
        /// <summary>Sanity the caller restores through the sanity system (1 per 10 Fervour consumed).</summary>
        public double SanityRestore;
        /// <summary>Cast time (s); interruptible only by stagger.</summary>
        public double CastTimeS;
    }

    /// <summary>
    /// The Zealot's Fervour and Sanity Shield (CLASSES 3, <c>classes.json zealot.signature</c>): 0–100; +4 per melee
    /// hit (max +12 per attack), +8 per kill, +1 per 2 % of max Life lost to hits, all × (1 + <c>fervour_gain_pct</c>);
    /// after 4 s without hitting or being hit, −8 per second; +2 % melee damage per 10 Fervour (on the owner's sheet,
    /// <see cref="ModifierSource"/>); while ≥ 4 Fervour, sanity loss is paid from Fervour first at 4 Fervour per
    /// Sanity (÷ (1 + <c>fervour_sanity_absorb_pct</c>)); Testify at ≥ 60 consumes all of it.
    /// </summary>
    public sealed class Fervour
    {
        /// <summary>Modifier source for the melee damage bonus.</summary>
        public const string ModifierSource = "class:zealot:fervour";

        private readonly ClassSignature _sig;
        private readonly StatCollection _stats;
        private double _idle;
        private double _testifyCooldown;
        private int _appliedSteps = -1;

        /// <summary>Creates the mechanic for an owner's stat sheet.</summary>
        public Fervour(ClassSignature signature, StatCollection ownerStats)
        {
            _sig = signature ?? throw new ArgumentNullException(nameof(signature));
            if (_sig.Id != "fervour" || _sig.Gain == null || _sig.Testify == null) throw new ArgumentException("signature '" + _sig.Id + "' is not fervour");
            _stats = ownerStats ?? throw new ArgumentNullException(nameof(ownerStats));
            Refresh();
        }

        /// <summary>Creates the mechanic from the database's <c>zealot</c> class.</summary>
        public static Fervour FromDatabase(GameDatabase db, StatCollection ownerStats) =>
            new Fervour(db.Classes.Get("zealot").Signature, ownerStats);

        /// <summary>Current Fervour.</summary>
        public double Value { get; private set; }

        /// <summary>Maximum (100).</summary>
        public double Max => _sig.Max ?? 100;

        /// <summary>Fervour that Testify needs.</summary>
        public double TestifyMinimum => _sig.Testify.MinFervour;

        /// <summary>Seconds of Testify cooldown left.</summary>
        public double TestifyCooldownRemaining => _testifyCooldown;

        /// <summary>Gain multiplier: 1 + <c>fervour_gain_pct</c>/100.</summary>
        public double GainMultiplier => Math.Max(0, 1 + _stats.Get("fervour_gain_pct") / 100.0);

        /// <summary>Fervour spent per 1 Sanity absorbed: 4 ÷ (1 + <c>fervour_sanity_absorb_pct</c>/100).</summary>
        public double FervourPerSanity => _sig.SanityShield.FervourPerSanityAbsorbed / Math.Max(0.01, 1 + _stats.Get("fervour_sanity_absorb_pct") / 100.0);

        /// <summary>One melee attack hit <paramref name="targetsHit"/> enemies: +4 each, at most +12 per attack.</summary>
        public double OnMeleeAttackHit(int targetsHit)
        {
            if (targetsHit <= 0) return 0;
            _idle = 0;
            double raw = Math.Min(_sig.Gain.PerMeleeHit * targetsHit, _sig.Gain.PerMeleeHitCapPerAttack);
            return Add(raw * GainMultiplier);
        }

        /// <summary>The Zealot killed an enemy: +8.</summary>
        public double OnKill() => Add(_sig.Gain.PerKill * GainMultiplier);

        /// <summary>A hit took <paramref name="lifeLost"/> Life: +1 per 2 % of max Life. Also resets the decay delay.</summary>
        public double OnHitTaken(double lifeLost, double maxLife)
        {
            _idle = 0;
            if (lifeLost <= 0 || maxLife <= 0) return 0;
            double pct = lifeLost / maxLife * 100.0;
            return Add(pct / 2.0 * _sig.Gain.Per2pctMaxLifeTaken * GainMultiplier);
        }

        /// <summary>Adds Fervour directly (Brace: +10 per hit taken, not scaled), clamped to 0..Max. Returns the change.</summary>
        public double Add(double amount)
        {
            double before = Value;
            Value = Math.Max(0, Math.Min(Max, Value + amount));
            Refresh();
            return Value - before;
        }

        /// <summary>Advances decay (after 4 s idle, −8/s) and the Testify cooldown.</summary>
        public void Tick(double dt)
        {
            if (dt <= 0) return;
            _testifyCooldown = Math.Max(0, _testifyCooldown - dt);
            double delay = _sig.Decay.DelayS;
            double before = _idle;
            _idle += dt;
            if (_idle > delay && Value > 0)
            {
                double decaying = _idle - Math.Max(before, delay);
                Add(-_sig.Decay.PerS * decaying);
            }
        }

        /// <summary>
        /// Sanity Shield: pays a sanity loss from Fervour while Fervour ≥ 4, at <see cref="FervourPerSanity"/> each.
        /// Returns the sanity still to lose. Call after <c>sanity_resistance_pct</c>; skip for scripted drains and
        /// the Breakdown reset (<paramref name="bypass"/>).
        /// </summary>
        public double AbsorbSanityLoss(double sanityLoss, bool bypass = false)
        {
            if (bypass || sanityLoss <= 0 || Value < _sig.SanityShield.MinFervourToAbsorb) return Math.Max(0, sanityLoss);
            double per = FervourPerSanity;
            double absorbed = Math.Min(sanityLoss, Value / per);
            Add(-absorbed * per);
            return sanityLoss - absorbed;
        }

        /// <summary>Testify (class action): needs ≥ 60 Fervour and no cooldown; consumes all Fervour.</summary>
        public TestifyResult TryTestify()
        {
            ClassSignatureTestify t = _sig.Testify;
            if (_testifyCooldown > 0 || Value < t.MinFervour) return null;
            double f = Value;
            var r = new TestifyResult
            {
                FervourConsumed = f,
                RadiusM = t.RadiusM,
                DamagePctOfMainHand = t.DamagePctOfMainHand + t.ExtraDamagePctPerFervourOver60 * Math.Max(0, f - t.MinFervour),
                StunS = t.StunS,
                HeavyPoiseDamage = t.HeavyEnemyPoiseDamage,
                SanityRestore = Math.Floor(f / 10.0 + 1e-9) * t.SanityRestoredPer10Fervour,
                CastTimeS = t.CastTimeS,
            };
            _testifyCooldown = t.CooldownS;
            Add(-f);
            return r;
        }

        private void Refresh()
        {
            int steps = (int)Math.Floor(Value / 10.0 + 1e-9);
            if (steps == _appliedSteps) return;
            _appliedSteps = steps;
            _stats.RemoveModifiersFromSource(ModifierSource);
            if (steps <= 0) return;
            foreach (StatMod m in _sig.Per10Fervour)
                _stats.AddModifier(new StatModifier(m.Stat, ModifierKinds.Parse(m.Kind), m.Value * steps, ModifierSource));
        }
    }
}

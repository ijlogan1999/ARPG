using System;

namespace DrownedStar.Core.Entities
{
    /// <summary>
    /// A depletable pool: Life, Will, Ward or Sanity. Floats per MECHANICS (Life is a float; the UI shows
    /// <c>ceil</c> while alive). <see cref="SetMax"/> keeps the current fraction when the maximum changes
    /// (MECHANICS 1.2 step 5). Raises <see cref="Changed"/> on every change.
    /// </summary>
    public sealed class Resource
    {
        /// <summary>Current value, 0..<see cref="Max"/>.</summary>
        public double Current { get; private set; }

        /// <summary>Maximum value (from the owner's stat sheet).</summary>
        public double Max { get; private set; }

        /// <summary>A floor <see cref="Current"/> cannot go below (e.g. Numb keeps sanity ≥ 1). Default 0.</summary>
        public double Floor { get; set; }

        /// <summary>Raised with (old, new) current value after a change.</summary>
        public event Action<double, double> Changed;

        /// <summary>Creates a full pool.</summary>
        public Resource(double max)
        {
            if (max < 0) throw new ArgumentOutOfRangeException(nameof(max));
            Max = max;
            Current = max;
        }

        /// <summary>Creates a pool with an explicit current value.</summary>
        public Resource(double max, double current) : this(max)
        {
            Set(current);
        }

        /// <summary>Current / Max (0 when Max is 0).</summary>
        public double Fraction => Max > 0 ? Current / Max : 0.0;

        /// <summary>True at or below zero.</summary>
        public bool IsEmpty => Current <= 0.0;

        /// <summary>True at the maximum.</summary>
        public bool IsFull => Current >= Max;

        /// <summary>Changes the maximum. With <paramref name="preserveRatio"/> the current value keeps its fraction.</summary>
        public void SetMax(double newMax, bool preserveRatio = true)
        {
            if (newMax < 0) newMax = 0;
            double fraction = Fraction;
            bool wasFull = Max <= 0 || IsFull;
            Max = newMax;
            Set(preserveRatio ? (wasFull ? newMax : fraction * newMax) : Math.Min(Current, newMax));
        }

        /// <summary>Sets the current value, clamped to [<see cref="Floor"/>, Max].</summary>
        public void Set(double value)
        {
            double old = Current;
            double lo = Math.Min(Floor, Max);
            Current = Math.Max(lo, Math.Min(Max, value));
            if (old != Current) Changed?.Invoke(old, Current);
        }

        /// <summary>Adds (positive) or removes (negative) an amount; returns the amount actually applied.</summary>
        public double Add(double amount)
        {
            double old = Current;
            Set(Current + amount);
            return Current - old;
        }

        /// <summary>Spends <paramref name="amount"/> if available; returns false (and changes nothing) otherwise.</summary>
        public bool TrySpend(double amount)
        {
            if (amount > Current) return false;
            Add(-amount);
            return true;
        }

        /// <summary>Fills to the maximum.</summary>
        public void Fill() => Set(Max);
    }
}

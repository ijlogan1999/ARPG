using System;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Combat
{
    /// <summary>Damage split across the five damage types. Value type; operations return new instances.</summary>
    public struct DamageByType
    {
        /// <summary>Physical.</summary>
        public double Physical;
        /// <summary>Fire.</summary>
        public double Fire;
        /// <summary>Cold.</summary>
        public double Cold;
        /// <summary>Lightning.</summary>
        public double Lightning;
        /// <summary>Eldritch.</summary>
        public double Eldritch;

        /// <summary>Gets or sets one type.</summary>
        public double this[DamageType type]
        {
            get
            {
                switch (type)
                {
                    case DamageType.Physical: return Physical;
                    case DamageType.Fire: return Fire;
                    case DamageType.Cold: return Cold;
                    case DamageType.Lightning: return Lightning;
                    case DamageType.Eldritch: return Eldritch;
                    default: throw new ArgumentOutOfRangeException(nameof(type));
                }
            }
            set
            {
                switch (type)
                {
                    case DamageType.Physical: Physical = value; break;
                    case DamageType.Fire: Fire = value; break;
                    case DamageType.Cold: Cold = value; break;
                    case DamageType.Lightning: Lightning = value; break;
                    case DamageType.Eldritch: Eldritch = value; break;
                    default: throw new ArgumentOutOfRangeException(nameof(type));
                }
            }
        }

        /// <summary>Sum of all types.</summary>
        public double Total => Physical + Fire + Cold + Lightning + Eldritch;

        /// <summary>Every type multiplied by <paramref name="factor"/>.</summary>
        public DamageByType Scaled(double factor) => new DamageByType
        {
            Physical = Physical * factor, Fire = Fire * factor, Cold = Cold * factor,
            Lightning = Lightning * factor, Eldritch = Eldritch * factor,
        };

        /// <summary>A split with a single type.</summary>
        public static DamageByType Of(DamageType type, double amount)
        {
            var d = new DamageByType();
            d[type] = amount;
            return d;
        }

        /// <inheritdoc/>
        public override string ToString() =>
            "phys " + Physical + ", fire " + Fire + ", cold " + Cold + ", light " + Lightning + ", eld " + Eldritch;
    }
}

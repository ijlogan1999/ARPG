using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;

namespace DrownedStar.Core.Session
{
    /// <summary>Ground shape of a Rite area.</summary>
    public enum RiteShape
    {
        /// <summary>A disc of <see cref="RiteArea.Reach"/> radius.</summary>
        Circle,
        /// <summary>A sector of <see cref="RiteArea.Reach"/> length and <see cref="RiteArea.AngleDeg"/>.</summary>
        Cone,
        /// <summary>A strip of <see cref="RiteArea.Reach"/> length and <see cref="RiteArea.WidthM"/>, starting at the centre.</summary>
        Line,
    }

    /// <summary>Something a Rite put into the level. Views follow it until <see cref="Done"/>.</summary>
    public abstract class RiteObject
    {
        /// <summary>The use that created it.</summary>
        public SkillActivation Activation { get; internal set; }
        /// <summary>The spawn it plays.</summary>
        public SpawnRequest Spawn { get; internal set; }
        /// <summary>Ground position.</summary>
        public Position3 Position { get; internal set; }
        /// <summary>Finished: remove the view.</summary>
        public bool Done { get; internal set; }
        /// <summary>Rite id.</summary>
        public string RiteId => Activation.RiteId;
    }

    /// <summary>A projectile in flight: straight, returning or lobbed.</summary>
    public sealed class RiteProjectile : RiteObject
    {
        /// <summary>Flight direction (unit, ground plane).</summary>
        public Position3 Direction { get; internal set; }
        /// <summary>Height above the ground (lobs follow an arc).</summary>
        public double Height { get; internal set; } = StraightHeight;
        /// <summary>True on the way back to the thrower.</summary>
        public bool Returning { get; internal set; }

        internal const double StraightHeight = 1.1;
        internal double Travelled, FlightLeft, FlightTotal, More = 1;
        internal int PierceLeft, ChainLeft;
        internal Position3 From, To;
        internal HashSet<AiAgent> Touched = new HashSet<AiAgent>();
        internal Volley Volley;
    }

    /// <summary>What the projectiles of one volley share: who was hit, and how often.</summary>
    internal sealed class Volley
    {
        internal readonly Dictionary<AiAgent, int> Hits = new Dictionary<AiAgent, int>();
    }

    /// <summary>An area that strikes once after its delay.</summary>
    public sealed class RiteArea : RiteObject
    {
        /// <summary>Shape.</summary>
        public RiteShape Shape { get; internal set; }
        /// <summary>Direction of cones and lines (unit).</summary>
        public Position3 Forward { get; internal set; }
        /// <summary>Radius or length (m).</summary>
        public double Reach { get; internal set; }
        /// <summary>Cone angle (degrees).</summary>
        public double AngleDeg { get; internal set; }
        /// <summary>Line width (m).</summary>
        public double WidthM { get; internal set; }
        /// <summary>Delay between placing and striking (s).</summary>
        public double DelayS { get; internal set; }
        /// <summary>Seconds until it strikes.</summary>
        public double Remaining { get; internal set; }

        internal double More = 1;
        internal bool Contains(Position3 point, double bodyRadius)
        {
            double d = AiMath.Dist(Position, point);
            if (Shape == RiteShape.Line)
                return AiMath.DistToSegment(point, Position, AiMath.Offset(Position, Forward, Reach)) <= WidthM / 2 + bodyRadius;
            if (d > Reach + bodyRadius) return false;
            return Shape == RiteShape.Circle || d < 0.1 || AiMath.AngleBetween(Forward, AiMath.Dir(Position, point)) <= AngleDeg / 2;
        }
    }

    /// <summary>Lasting ground: damages, chills or withers what stands in it.</summary>
    public sealed class RiteZone : RiteObject
    {
        /// <summary>Radius (m).</summary>
        public double Radius { get; internal set; }
        /// <summary>Seconds left.</summary>
        public double Remaining { get; internal set; }

        internal double TickS, NextTick, SeekMps;
        internal string Ailment;
        internal bool Offspring, Pulled;
    }

    /// <summary>A barrage: strikes fall inside an area for some seconds.</summary>
    public sealed class RiteBarrage : RiteObject
    {
        /// <summary>Radius (m).</summary>
        public double Radius { get; internal set; }
        /// <summary>Seconds left.</summary>
        public double Remaining { get; internal set; }

        internal double Interval, NextStrike;
        internal int StrikesLeft;
    }

    /// <summary>A thrown trap: flies, arms, waits and detonates.</summary>
    public sealed class RiteTrap : RiteObject
    {
        /// <summary>Seconds until it is armed (flight included).</summary>
        public double ArmLeft { get; internal set; }
        /// <summary>Seconds left once armed.</summary>
        public double Remaining { get; internal set; }
        /// <summary>Trigger radius (m).</summary>
        public double TriggerRadius { get; internal set; }

        internal double Fuse = -1, More = 1;
    }

    /// <summary>Light left by an Inscribed shot; the Unseen avoid it.</summary>
    public sealed class RiteLight : RiteObject
    {
        /// <summary>Radius (m).</summary>
        public double Radius { get; internal set; }
        /// <summary>Seconds left.</summary>
        public double Remaining { get; internal set; }
    }

    /// <summary>A movement Rite in progress: whoever moves the player's body applies <see cref="Velocity"/>.</summary>
    public sealed class RiteDash : RiteObject
    {
        /// <summary>Destination.</summary>
        public Position3 Target { get; internal set; }
        /// <summary>Duration (s).</summary>
        public double DurationS { get; internal set; }
        /// <summary>Seconds left.</summary>
        public double Remaining { get; internal set; }
        /// <summary>Velocity on the ground plane (m/s).</summary>
        public Position3 Velocity { get; internal set; }
        /// <summary>True for a leap: melee attacks miss, and the body flies over low obstacles.</summary>
        public bool Airborne { get; internal set; }
    }

    /// <summary>A Rite hit on a monster, for hit stop, shake, damage numbers and sounds.</summary>
    public readonly struct MonsterHitInfo
    {
        /// <summary>Who was hit.</summary>
        public readonly AiAgent Target;
        /// <summary>The template that hit.</summary>
        public readonly HitTemplate Template;
        /// <summary>The outcome.</summary>
        public readonly DrownedStar.Core.Combat.DamageResult Result;

        /// <summary>Creates the record.</summary>
        public MonsterHitInfo(AiAgent target, HitTemplate template, in DrownedStar.Core.Combat.DamageResult result)
        {
            Target = target; Template = template; Result = result;
        }
    }
}

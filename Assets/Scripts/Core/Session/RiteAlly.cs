using System;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    /// <summary>
    /// The body of a servitor or a totem: Life, armour and the owner's <c>minion_*</c> stats on its own stat sheet
    /// (MECHANICS: minions do not share the owner's other stats). Ordinary damage target for enemies.
    /// </summary>
    public sealed class RiteAlly : CombatActor
    {
        private static readonly string[] Inherited = { "minion_damage_pct", "minion_attack_speed_pct" };

        internal RiteAlly(GameDatabase db, StatRegistry registry, string id, Character owner, SkillActivation activation, SpawnRequest spawn,
            RiteMinion minion, HitTemplate hit)
            : base(db, id, Team.Player, owner.Level, Sheet(registry, owner, spawn.Behaviour.SummonLife, minion?.Armour ?? 0))
        {
            Activation = activation;
            Spawn = spawn;
            Minion = minion;
            Hit = hit;
        }

        /// <summary>The use that summoned it.</summary>
        public SkillActivation Activation { get; }
        /// <summary>The spawn it plays.</summary>
        public SpawnRequest Spawn { get; }
        /// <summary>Servitor data, or null for a totem.</summary>
        public RiteMinion Minion { get; }
        /// <summary>True for a planted totem (never moves).</summary>
        public bool IsTotem => Minion == null;
        /// <summary>Seconds left (totems), infinite for servitors.</summary>
        public double Remaining { get; internal set; } = double.PositiveInfinity;
        /// <summary>Gone: dead, expired or replaced.</summary>
        public bool Done { get; internal set; }
        /// <summary>Where it wants to walk.</summary>
        public Position3 MoveTarget { get; internal set; }
        /// <summary>Walking speed this step (0 = stand).</summary>
        public double MoveSpeed { get; internal set; }
        /// <summary>Point it faces.</summary>
        public Position3 FacePoint { get; internal set; }
        /// <summary>Raised when it strikes (servitor hit or totem pulse).</summary>
        public event Action Struck;
        /// <summary>Raised when it was put somewhere else at once (too far from its owner).</summary>
        public event Action Teleported;

        internal HitTemplate Hit;
        internal double NextAttack, NextTaunt;
        internal void RaiseStruck() => Struck?.Invoke();
        internal void RaiseTeleported() => Teleported?.Invoke();

        /// <inheritdoc/>
        public override MonsterRarity Rarity => MonsterRarity.Normal;
        /// <inheritdoc/>
        public override bool IsPlayer => false;
        /// <inheritdoc/>
        public override bool IsStaggered => false;
        /// <inheritdoc/>
        public override double AilmentThreshold => Math.Max(1, Life.Max);
        /// <inheritdoc/>
        public override double Accuracy => 0;

        /// <inheritdoc/>
        protected override void AddStagger(double amount) { }
        /// <inheritdoc/>
        protected override void TickStagger(double deltaSeconds) { }

        private static StatCollection Sheet(StatRegistry registry, Character owner, double life, double armour)
        {
            var stats = new StatCollection(registry, new CombatConditionSource(new ConditionState()));
            stats.SetBase("max_life", Math.Max(1, life));
            stats.SetBase("max_ward", 0);
            stats.SetBase("armour", armour);
            foreach (string id in Inherited) stats.SetBase(id, owner.Stats.Get(id));
            return stats;
        }
    }
}

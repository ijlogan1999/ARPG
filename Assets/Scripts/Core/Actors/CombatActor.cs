using System;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Actors
{
    /// <summary>
    /// Shared runtime for the player and monsters: stat sheet, Life/Will/Ward pools kept in sync with
    /// <c>max_*</c> stats, regeneration (MECHANICS 4), Ward recharge delay, stagger build-up, death, and the
    /// <see cref="ICombatActor"/> facts the pipeline reads. Advance with <see cref="Tick"/>.
    /// </summary>
    public abstract class CombatActor : ICombatActor
    {
        /// <summary>Loaded data.</summary>
        protected readonly GameDatabase Db;
        /// <summary>Shorthand for <c>constants.json</c>.</summary>
        protected readonly ConstantsFile C;

        /// <summary>Creates the actor and binds <paramref name="stats"/> to a <see cref="CombatConditionSource"/>.</summary>
        protected CombatActor(GameDatabase db, string entityId, Team team, int level, StatCollection stats)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            C = db.Constants;
            if (string.IsNullOrEmpty(entityId)) throw new ArgumentException("entity id required", nameof(entityId));
            EntityId = entityId;
            Team = team;
            Level = Math.Max(1, level);
            Stats = stats ?? throw new ArgumentNullException(nameof(stats));
            ConditionSource = stats.Conditions as CombatConditionSource;
            if (ConditionSource == null)
            {
                ConditionSource = new CombatConditionSource(stats.Conditions as ConditionState ?? new ConditionState());
                stats.Conditions = ConditionSource;
            }
            Life = new Resource(Math.Max(0, stats.Get("max_life")));
            Will = new Resource(Math.Max(0, stats.Get("max_will")));
            Ward = new Resource(Math.Max(0, stats.Get("max_ward")));
            IsAlive = true;
            UpdateLifeConditions();
        }

        // ================================================================== IEntity

        /// <inheritdoc/>
        public string EntityId { get; }
        /// <inheritdoc/>
        public Team Team { get; }
        /// <inheritdoc/>
        public int Level { get; protected set; }
        /// <inheritdoc/>
        public StatCollection Stats { get; }
        /// <inheritdoc/>
        public Resource Life { get; }
        /// <inheritdoc/>
        public Resource Will { get; }
        /// <inheritdoc/>
        public Resource Ward { get; }
        /// <inheritdoc/>
        public virtual Resource Sanity => null;
        /// <inheritdoc/>
        public Position3 Position { get; private set; }

        /// <summary>Written by the Unity adapter each frame.</summary>
        public void SetPosition(Position3 position) => Position = position;

        // ================================================================== IDamageable / ICombatant

        /// <inheritdoc/>
        public bool IsAlive { get; protected set; }
        /// <inheritdoc/>
        public virtual bool IsInvulnerable => false;
        /// <inheritdoc/>
        public abstract MonsterRarity Rarity { get; }
        /// <inheritdoc/>
        public double EvasionEntropy { get; set; }
        /// <inheritdoc/>
        public ConditionState Conditions => ConditionSource.Self;
        /// <summary>The stat sheet's condition source (own conditions + current target's).</summary>
        public CombatConditionSource ConditionSource { get; }

        /// <inheritdoc/>
        public IEntity Owner => this;
        /// <inheritdoc/>
        public StatCollection SourceStats => Stats;
        /// <inheritdoc/>
        public virtual string SourceId => EntityId;

        // ================================================================== ICombatActor

        /// <inheritdoc/>
        public abstract bool IsPlayer { get; }
        /// <inheritdoc/>
        public abstract bool IsStaggered { get; }
        /// <inheritdoc/>
        public abstract double AilmentThreshold { get; }
        /// <inheritdoc/>
        public abstract double Accuracy { get; }
        /// <inheritdoc/>
        public virtual bool IsHallucination => false;
        /// <inheritdoc/>
        public virtual bool IsUnseen => false;
        /// <inheritdoc/>
        public virtual string EnemyId => null;
        /// <inheritdoc/>
        public virtual void OnDealtDamage(in DamageResult result) { }

        // ================================================================== timers

        /// <summary>Seconds since this actor last took damage (Ward recharge delay).</summary>
        public double TimeSinceDamageTaken { get; protected set; } = double.MaxValue / 4;

        /// <summary>Current stagger build-up.</summary>
        public double StaggerBuildup { get; protected set; }

        /// <summary>Raised once when the actor dies, with the killing result.</summary>
        public event Action<CombatActor, DamageResult> Died;

        /// <summary>Ward recharge delay in seconds: <c>4 × (1 + ward_recharge_delay_pct/100)</c>.</summary>
        public double WardRechargeDelay => C.PlayerBase.WardRechargeDelay * Math.Max(0, 1 + Stats.Get("ward_recharge_delay_pct") / 100.0);

        /// <summary>Copies <c>max_life</c>, <c>max_will</c>, <c>max_ward</c> into the pools (ratio-preserving).</summary>
        public void SyncPools()
        {
            double l = Math.Max(0, Stats.Get("max_life")), w = Math.Max(0, Stats.Get("max_will")), wa = Math.Max(0, Stats.Get("max_ward"));
            if (Life.Max != l) Life.SetMax(l);
            if (Will.Max != w) Will.SetMax(w);
            if (Ward.Max != wa) Ward.SetMax(wa);
        }

        /// <summary>Multiplier for all Life recovery: <c>1 + life_recovery_pct/100</c>.</summary>
        public double LifeRecoveryMultiplier => Math.Max(0, 1 + Stats.Get("life_recovery_pct") / 100.0);

        /// <summary>Heals Life (× life recovery). Returns the amount healed.</summary>
        public double HealLife(double amount) => IsAlive && amount > 0 ? Life.Add(amount * LifeRecoveryMultiplier) : 0;

        // ================================================================== damage

        /// <inheritdoc/>
        public virtual void ApplyDamage(in DamageResult result)
        {
            if (!IsAlive) return;
            if (result.TotalTaken > 0 || result.WardAbsorbed > 0) TimeSinceDamageTaken = 0;
            if (result.WardAbsorbed > 0) Ward.Add(-result.WardAbsorbed);
            if (result.LifeLost > 0) Life.Add(-result.LifeLost);
            if (result.StaggerBuildup > 0) AddStagger(result.StaggerBuildup);
            UpdateLifeConditions();
            if (result.Killed || (Life.Current <= 0 && result.LifeLost > 0)) Die(result);
        }

        /// <summary>Adds stagger build-up (rules differ for players and monsters).</summary>
        protected abstract void AddStagger(double amount);

        /// <summary>Kills the actor (idempotent).</summary>
        public void Die(in DamageResult killingBlow)
        {
            if (!IsAlive) return;
            IsAlive = false;
            Life.Set(0);
            OnDied(killingBlow);
            Died?.Invoke(this, killingBlow);
        }

        /// <summary>Hook for subclasses when the actor dies.</summary>
        protected virtual void OnDied(in DamageResult killingBlow) { }

        // ================================================================== tick

        /// <summary>Advances regeneration, Ward recharge and stagger. Call once per simulation step.</summary>
        public virtual void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            SyncPools();
            TimeSinceDamageTaken += deltaSeconds;
            if (!IsAlive) return;

            double maxLife = Life.Max;
            double lifeRegen = Stats.Get("life_regen_per_sec") + maxLife * Stats.Get("life_regen_pct") / 100.0 + ExtraLifeRegenPerSecond();
            if (lifeRegen > 0 && !Life.IsFull) HealLife(lifeRegen * deltaSeconds);

            double willRegen = Will.Max * Stats.Get("will_regen_pct") / 100.0 * Math.Max(0, 1 + Stats.Get("will_regen_rate_pct") / 100.0)
                               + ExtraWillRegenPerSecond();
            if (willRegen > 0 && !Will.IsFull) Will.Add(willRegen * deltaSeconds);

            double wardTime = Math.Min(deltaSeconds, TimeSinceDamageTaken - WardRechargeDelay);
            if (Ward.Max > 0 && !Ward.IsFull && wardTime > 0)
            {
                double rate = Ward.Max * C.PlayerBase.WardRechargePctPerSec / 100.0 * Math.Max(0, 1 + Stats.Get("ward_recharge_rate_pct") / 100.0);
                Ward.Add(rate * wardTime);
            }

            TickStagger(deltaSeconds);
            UpdateLifeConditions();
        }

        /// <summary>Additional Life regen per second, averaged over the current step (e.g. the player's out-of-combat regen).</summary>
        protected virtual double ExtraLifeRegenPerSecond() => 0;

        /// <summary>Additional Will regen per second.</summary>
        protected virtual double ExtraWillRegenPerSecond() => 0;

        /// <summary>Advances stagger state.</summary>
        protected abstract void TickStagger(double deltaSeconds);

        /// <summary>Switches <c>full_life</c> and <c>low_life</c> (≤ 35 %).</summary>
        protected void UpdateLifeConditions()
        {
            Conditions.Set(ConditionIds.FullLife, IsAlive && Life.Max > 0 && Life.IsFull);
            Conditions.Set(ConditionIds.LowLife, IsAlive && Life.Max > 0 && Life.Fraction <= 0.35);
        }

        /// <summary>Restores full pools and clears stagger (respawn or monster reset).</summary>
        protected void RestoreFull()
        {
            SyncPools();
            IsAlive = true;
            Life.Fill();
            Will.Fill();
            Ward.Fill();
            StaggerBuildup = 0;
            TimeSinceDamageTaken = double.MaxValue / 4;
            UpdateLifeConditions();
        }

        /// <inheritdoc/>
        public override string ToString() => GetType().Name + "(" + EntityId + ", L" + Level + ", life " + Life.Current.ToString("0.##") + "/" + Life.Max + ")";
    }
}

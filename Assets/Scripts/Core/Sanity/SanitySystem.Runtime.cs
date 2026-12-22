using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Sanity
{
    /// <summary>What the world reports about the player's surroundings each frame (volumes and combat state).</summary>
    public struct SanityEnvironment
    {
        /// <summary>Inside a lit safe haven (+10/s to 100, no hallucination rolls).</summary>
        public bool InSafeHaven;
        /// <summary>Inside street lamplight (+1/s, only up to 75).</summary>
        public bool InLamplight;
        /// <summary>Inside a Colour-touched <c>hue_zone</c> volume (−1/s).</summary>
        public bool InHueZone;
        /// <summary>Inside a <c>deep_darkness</c> volume (−0.5/s unless in any light).</summary>
        public bool InDeepDarkness;
        /// <summary>In a combat zone (hallucinations roll only there).</summary>
        public bool InCombatZone;
        /// <summary>Extra involuntary drain per second from auras (e.g. monster <c>sanity_loss_aura_per_sec</c>), before resistance.</summary>
        public double AuraDrainPerSecond;
    }

    /// <summary>Post-process weights for the VFX layer (MECHANICS 5.8), already scaled by accessibility settings.</summary>
    public struct DistortionWeights
    {
        /// <summary>Distortion level 0–3.</summary>
        public int Level;
        /// <summary>Vignette weight.</summary>
        public double Vignette;
        /// <summary>Chromatic aberration weight (capped at 0.15 with reduce-flashing).</summary>
        public double Chromatic;
        /// <summary>Film grain weight.</summary>
        public double Grain;
        /// <summary>Screen wave weight.</summary>
        public double Wave;
        /// <summary>Hue flashes enabled (level 3 and not reduce-flashing).</summary>
        public bool HueFlash;
        /// <summary>Min seconds between Hue flashes.</summary>
        public double HueFlashMinInterval;
        /// <summary>Max seconds between Hue flashes.</summary>
        public double HueFlashMaxInterval;
    }

    /// <summary>
    /// The player's sanity over time (MECHANICS section 5, D26, D27). Owns drains (Eldritch damage via the
    /// pipeline, horror sight with its 6-per-5 s cap, forbidden reading once per pickup, skill costs, Dread, Hue
    /// zones, darkness, auras), restores (havens, lamplight cap 75, tonics, kills, regen, level up, respawn),
    /// threshold changes (conditions + modifiers + <see cref="OnSanityThresholdChanged"/>), the hallucination
    /// scheduler, Unseen enable flags, Breakdown (3 s loss of control, enemies deal 50 % less) and its Shattered and
    /// Numb after-effects, and the read-only distortion values for VFX.
    /// </summary>
    public sealed class SanitySystem : ISanitySystem, ISaveable
    {
        /// <summary>Modifier source for Breakdown effects.</summary>
        public const string BreakdownSource = "status_breakdown";
        /// <summary>Modifier source for Shattered effects.</summary>
        public const string ShatteredSource = "status_shattered";

        private readonly ConstantsSanity _c;
        private readonly ICombatant _player;
        private readonly IEventBus _bus;
        private readonly Resource _sanity;
        private readonly StatCollection _stats;
        private readonly List<(double time, double amount)> _horror = new List<(double, double)>();
        private readonly HashSet<string> _sightedInstances = new HashSet<string>(StringComparer.Ordinal);
        private readonly HashSet<string> _loreRead = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<HallucinationSpawnRequest> _spawnRequests = new List<HallucinationSpawnRequest>();
        private double _time;
        private double _breakdownLeft, _shatteredLeft, _numbLeft;
        private double _modsBonusEffect = double.NaN;
        private bool _modsShattered;
        private bool _suppressEvents;
        private double _distortionIntensity;

        /// <summary>Creates the system over the player's sanity pool, stat sheet and conditions.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="player">The player (must have a non-null <see cref="IEntity.Sanity"/>).</param>
        /// <param name="bus">Event bus (may be null in tests).</param>
        /// <param name="rng">Random stream for hallucination rolls.</param>
        /// <param name="ailments">Ailment system for Dread drain and Breakdown clearing (may be null).</param>
        public SanitySystem(GameDatabase db, ICombatant player, IEventBus bus, IRandom rng, IAilmentSystem ailments = null)
        {
            if (db == null) throw new ArgumentNullException(nameof(db));
            _player = player ?? throw new ArgumentNullException(nameof(player));
            _sanity = player.Sanity ?? throw new ArgumentException("Player '" + player.EntityId + "' has no Sanity pool.");
            _stats = player.Stats;
            _c = db.Constants.Sanity;
            _bus = bus;
            Ailments = ailments;
            Rules = new SanityRules(db);
            Hallucinations = new HallucinationScheduler(Rules, _c.Hallucinations, rng ?? throw new ArgumentNullException(nameof(rng)));
            _distortionIntensity = _c.Accessibility.DistortionIntensity.Default;
            ReduceFlashing = _c.Accessibility.ReduceFlashing;
            State = Rules.StateFor(_sanity.Current);
            SanityRules.ApplyConditions(player.Conditions, State);
            RefreshThresholdModifiers();
            _sanity.Changed += OnSanityResourceChanged;
        }

        // ================================================================== state

        /// <summary>Threshold rules (data rows).</summary>
        public SanityRules Rules { get; }

        /// <summary>Hallucination spawn scheduler.</summary>
        public HallucinationScheduler Hallucinations { get; }

        /// <summary>Ailment system used for Dread (may be null).</summary>
        public IAilmentSystem Ailments { get; set; }

        /// <summary>Current surroundings (set by the world every frame).</summary>
        public SanityEnvironment Environment { get; set; }

        /// <inheritdoc/>
        public SanityState State { get; private set; }

        /// <summary>Current sanity value.</summary>
        public double Value => _sanity.Current;

        /// <inheritdoc/>
        public int InsightLevel => InBreakdown || IsShattered ? 0 : Rules.InsightLevel(State);

        /// <summary>Insight flag (<c>insight_level ≥ 1</c>).</summary>
        public bool HasInsight => InsightLevel >= 1;

        /// <inheritdoc/>
        public bool InBreakdown { get; private set; }

        /// <summary>Input is locked (Breakdown). The Unity layer ignores movement/skill input while true.</summary>
        public bool IsInputLocked => InBreakdown;

        /// <summary>Seconds of Breakdown left.</summary>
        public double BreakdownRemaining => _breakdownLeft;

        /// <summary>Shattered after-effect active (less damage, slower, bonuses and Insight suppressed, half restoration).</summary>
        public bool IsShattered => _shatteredLeft > 0;

        /// <summary>Seconds of Shattered left.</summary>
        public double ShatteredRemaining => _shatteredLeft;

        /// <summary>Numb after-effect active (sanity cannot drop below 1).</summary>
        public bool IsNumb => _numbLeft > 0;

        /// <summary>Seconds of Numb left.</summary>
        public double NumbRemaining => _numbLeft;

        /// <summary>Breakdowns suffered (saved, statistics).</summary>
        public int BreakdownCount { get; private set; }

        /// <summary>Whispers per minute for the UI at the current state.</summary>
        public double WhispersPerMinute => Rules.Row(State).WhispersPerMin;

        /// <summary>Hallucination spawn requests not yet taken by the world.</summary>
        public int PendingSpawnRequests => _spawnRequests.Count;

        /// <summary>Moves pending spawn requests into <paramref name="into"/>; returns how many.</summary>
        public int TakeSpawnRequests(List<HallucinationSpawnRequest> into)
        {
            int n = _spawnRequests.Count;
            into?.AddRange(_spawnRequests);
            _spawnRequests.Clear();
            return n;
        }

        // ================================================================== Unseen

        /// <summary>True when Unseen of the given threshold may be active (state at or below it). Breakdown counts as below all.</summary>
        public bool IsUnseenEnabled(SanityState minThreshold) => UnseenFadeRule.SanityAllows(State, minThreshold);

        /// <summary>True when Unseen spawners with the given threshold id (or the default, <c>fractured</c>) may activate.</summary>
        public bool IsUnseenEnabled(string minThresholdId = null) =>
            IsUnseenEnabled(GameIds.ParseSanityState(string.IsNullOrEmpty(minThresholdId) ? _c.Unseen.DefaultMinThreshold : minThresholdId));

        /// <summary>Creates the D27 fade rule for one Unseen.</summary>
        public UnseenFadeRule CreateUnseenFadeRule(string minThresholdId = null) =>
            new UnseenFadeRule(_c.Unseen, GameIds.ParseSanityState(string.IsNullOrEmpty(minThresholdId) ? _c.Unseen.DefaultMinThreshold : minThresholdId));

        // ================================================================== distortion (read-only for VFX)

        /// <summary>Distortion level 0–3 (Breakdown is 3).</summary>
        public int DistortionLevel => (int)Math.Round(Rules.Row(State).DistortionLevel);

        /// <summary>Accessibility <c>distortion_intensity</c> 0–1 (only scales visuals and audio; never the mechanic).</summary>
        public double DistortionIntensity
        {
            get => _distortionIntensity;
            set => _distortionIntensity = Math.Max(_c.Accessibility.DistortionIntensity.Min, Math.Min(_c.Accessibility.DistortionIntensity.Max, value));
        }

        /// <summary>Accessibility <c>reduce_flashing</c>: disables Hue flashes and caps chromatic at 0.15.</summary>
        public bool ReduceFlashing { get; set; }

        /// <summary>Overall distortion scalar 0–1 for the VFX layer: <c>level / 3 × distortion_intensity</c>.</summary>
        public double DistortionScalar => DistortionLevel / 3.0 * _distortionIntensity;

        /// <summary>Post-process weights for the current level, scaled by the accessibility settings.</summary>
        public DistortionWeights GetDistortionWeights()
        {
            int level = DistortionLevel;
            ConstantsSanityDistortionLevel row = null;
            foreach (ConstantsSanityDistortionLevel r in _c.DistortionLevels) if ((int)Math.Round(r.Level) == level) row = r;
            if (row == null) throw new InvalidOperationException("constants.json sanity.distortion_levels: no row for level " + level);
            double k = _distortionIntensity;
            var w = new DistortionWeights
            {
                Level = level,
                Vignette = row.Vignette * k,
                Chromatic = row.Chromatic * k,
                Grain = row.Grain * k,
                Wave = row.Wave * k,
                HueFlash = row.HueFlashInterval != null && row.HueFlashInterval.Count >= 2 && !ReduceFlashing && k > 0,
            };
            if (ReduceFlashing) w.Chromatic = Math.Min(w.Chromatic, 0.15);
            if (w.HueFlash) { w.HueFlashMinInterval = row.HueFlashInterval[0]; w.HueFlashMaxInterval = row.HueFlashInterval[1]; }
            return w;
        }

        // ================================================================== drains

        /// <summary>Effective sanity resistance in percent (stat, capped at 75).</summary>
        public double Resistance => Math.Min(_stats.Get("sanity_resistance_pct"), _c.ResistanceCapPct);

        /// <inheritdoc/>
        public double Lose(double amount, string reason) => Lose(amount, reason, true);

        /// <summary>
        /// Involuntary loss. With <paramref name="applyResistance"/> it is reduced by <see cref="Resistance"/>;
        /// pass false when the amount was already resisted (the DamagePipeline's Eldritch loss). Ignored during
        /// Breakdown. Returns the amount actually lost (Numb keeps sanity ≥ 1).
        /// </summary>
        public double Lose(double amount, string reason, bool applyResistance)
        {
            if (amount <= 0 || InBreakdown || !_player.IsAlive) return 0;
            if (applyResistance) amount *= 1 - Resistance / 100.0;
            return Drain(amount, reason);
        }

        /// <inheritdoc/>
        public void PayCost(double amount)
        {
            if (amount <= 0 || InBreakdown) return;
            double cost = amount * Math.Max(0, 1 + _stats.Get("sanity_cost_pct") / 100.0);
            Change(-cost, "skill_cost");
        }

        /// <summary>
        /// An enemy first aggroed within range with line of sight (MECHANICS 5.2). Once per <paramref name="instanceId"/>;
        /// loss = (horror_rating clamped to 0..<c>rating_max</c> + rarity bonus) × (1 − resistance), limited to 6 per rolling 5 s. Returns the loss.
        /// </summary>
        public double OnHorrorSighted(string instanceId, double horrorRating, MonsterRarity rarity)
        {
            if (instanceId != null && !_sightedInstances.Add(instanceId)) return 0;
            var rb = _c.Drains.HorrorSight.RarityBonus;
            double bonus = rarity == MonsterRarity.Normal ? rb.Normal : rarity == MonsterRarity.Magic ? rb.Magic
                : rarity == MonsterRarity.Rare ? rb.Rare : rarity == MonsterRarity.Unique ? rb.Unique : rb.Boss;
            double rating = Math.Max(0, Math.Min(horrorRating, _c.Drains.HorrorSight.RatingMax));
            double amount = (rating + bonus) * (1 - Resistance / 100.0);
            if (amount <= 0 || InBreakdown) return 0;
            double window = _c.Drains.HorrorSight.RateCapWindow, used = 0;
            for (int i = _horror.Count - 1; i >= 0; i--)
            {
                if (_time - _horror[i].time >= window) _horror.RemoveAt(i);
                else used += _horror[i].amount;
            }
            amount = Math.Min(amount, Math.Max(0, _c.Drains.HorrorSight.RateCap - used));
            if (amount <= 0) return 0;
            double lost = Drain(amount, "horror_sight");
            _horror.Add((_time, lost));
            return lost;
        }

        /// <summary>Forgets that an enemy instance was sighted (it respawned as a new instance).</summary>
        public void ForgetSighting(string instanceId) => _sightedInstances.Remove(instanceId);

        /// <summary>
        /// Reading a forbidden text (lore pickup with a <c>sanity_cost</c>): once per pickup, × (1 − resistance).
        /// Returns the loss (0 if already read).
        /// </summary>
        public double OnForbiddenTextRead(string pickupId, double sanityCost)
        {
            if (string.IsNullOrEmpty(pickupId)) throw new ArgumentException("pickup id required", nameof(pickupId));
            if (!_loreRead.Add(pickupId)) return 0;
            return Lose(sanityCost, "forbidden_reading");
        }

        /// <summary>Reads a lore pickup from data (cost from <c>lore_pickups.json sanity_cost</c>).</summary>
        public double OnLoreRead(LorePickupDef pickup) => OnForbiddenTextRead(pickup.Id, pickup.SanityCost);

        /// <summary>True when the pickup was already read.</summary>
        public bool HasRead(string pickupId) => _loreRead.Contains(pickupId);

        /// <summary>
        /// Pays part of an involuntary loss from another pool (the Zealot's Fervour): takes the loss after resistance,
        /// returns what is still lost. Costs paid on purpose and the Breakdown reset skip it. May be null.
        /// </summary>
        public Func<double, double> Shield { get; set; }

        private double Drain(double amount, string reason)
        {
            if (Shield != null) amount = Shield(amount);
            return amount > 0 ? Change(-amount, reason) : 0;
        }

        // ================================================================== restores

        /// <inheritdoc/>
        public double Restore(double amount, double cap = 100) => Restore(amount, cap, "restore");

        /// <summary>Restoration × (1 + sanity_restore_pct/100), halved while Shattered, never above <paramref name="cap"/> or <c>sanity_restore_cap</c>.</summary>
        public double Restore(double amount, double cap, string reason)
        {
            if (amount <= 0 || InBreakdown || !_player.IsAlive) return 0;
            amount *= Math.Max(0, 1 + _stats.Get("sanity_restore_pct") / 100.0);
            if (IsShattered) amount *= 1 - _c.Breakdown.Shattered.SanityRestoreLessPct / 100.0;
            if (_stats.Registry.Contains("sanity_restore_cap")) cap = Math.Min(cap, _stats.Get("sanity_restore_cap"));
            double room = cap - _sanity.Current;
            if (room <= 0) return 0;
            return Change(Math.Min(amount, room), reason);
        }

        /// <summary>A real enemy died to the player: <c>sanity_on_kill</c>, +2 for Unseen; nothing for hallucinations.</summary>
        public double OnEnemyKilled(bool isUnseen, bool isHallucination)
        {
            if (isHallucination) return 0;
            double amount = _stats.Get("sanity_on_kill");
            if (isUnseen) amount += _c.Restores.KillUnseen;
            return Restore(amount, _c.Max, "kill");
        }

        /// <summary>Level up: +10 sanity.</summary>
        public double OnLevelUp() => Restore(_c.Restores.LevelUp, _c.Max, "level_up");

        /// <summary>Respawn: sanity set to 75; Breakdown, Shattered and Numb end; hallucinations cleared.</summary>
        public void OnRespawn()
        {
            EndStatus(clearCount: false);
            _numbLeft = 0;
            _sanity.Floor = 0;
            _sanity.Set(_c.Restores.RespawnSetTo);
            Hallucinations.ClearAll();
            _spawnRequests.Clear();
            _bus?.Publish(new OnHallucinationsCleared(_player, HallucinationClearReason.Respawn));
        }

        // ================================================================== tick

        /// <inheritdoc/>
        public void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            _time += deltaSeconds;
            RefreshThresholdModifiers();

            if (InBreakdown)
            {
                _breakdownLeft -= deltaSeconds;
                if (_breakdownLeft <= 1e-9) EndBreakdown();
                return;
            }
            if (_shatteredLeft > 0 && (_shatteredLeft -= deltaSeconds) <= 1e-9)
            {
                _shatteredLeft = 0;
                _stats.RemoveModifiersFromSource(ShatteredSource);
                _player.Conditions.Set(ActorConditionIds.Shattered, false);
                RefreshThresholdModifiers();
            }
            if (_numbLeft > 0 && (_numbLeft -= deltaSeconds) <= 1e-9) { _numbLeft = 0; _sanity.Floor = 0; }
            if (!_player.IsAlive) return;

            SanityEnvironment env = Environment;
            var rs = _c.Restores;
            // Restores.
            if (env.InSafeHaven) Restore(rs.SafeHavenPerSec * deltaSeconds, rs.SafeHavenCap, "safe_haven");
            else if (env.InLamplight) Restore(rs.LamplightPerSec * deltaSeconds, rs.LamplightCap, "lamplight");
            double regen = _stats.Get("sanity_regen_per_sec") + rs.NaturalRegenPerSec;
            if (State == SanityState.Lucid && _stats.Registry.Contains("sanity_regen_per_min_while_lucid"))
                regen += _stats.Get("sanity_regen_per_min_while_lucid") / 60.0;
            if (regen > 0) Restore(regen * deltaSeconds, _c.Max, "regen");

            // Drains (involuntary: resisted).
            double drain = env.AuraDrainPerSecond;
            if (env.InHueZone) drain += _c.Drains.HueZonePerSec;
            if (env.InDeepDarkness && !env.InLamplight && !env.InSafeHaven) drain += _c.Drains.DeepDarknessPerSec;
            if (Ailments != null) drain += Ailments.DreadSanityDrainPerSecond(_player);
            if (drain > 0) Lose(drain * deltaSeconds, "drain");

            // Hallucinations.
            bool eligible = env.InCombatZone && !env.InSafeHaven && !InBreakdown && _player.IsAlive;
            Hallucinations.Tick(deltaSeconds, State, eligible, _spawnRequests);
        }

        /// <summary>A real pack first aggroed: maybe add hallucinated members (pack add). Returns true when a request was queued.</summary>
        public bool OnPackAggroed() => !InBreakdown && Hallucinations.RollPackAdd(State, _spawnRequests);

        // ================================================================== internals

        private double Change(double delta, string reason)
        {
            double applied = _sanity.Add(delta);
            if (applied != 0) _bus?.Publish(new OnSanityChanged(_player, applied, _sanity.Current, reason));
            return delta < 0 ? -applied : applied;
        }

        private void OnSanityResourceChanged(double oldValue, double newValue)
        {
            if (_suppressEvents) return;
            SanityState next = Rules.StateFor(newValue);
            if (next != State)
            {
                SanityState prev = State;
                State = next;
                SanityRules.ApplyConditions(_player.Conditions, next);
                _bus?.Publish(new OnSanityThresholdChanged(_player, prev, next, newValue));
                if (next == SanityState.Lucid)
                {
                    Hallucinations.ClearAll();
                    _spawnRequests.Clear();
                    _bus?.Publish(new OnHallucinationsCleared(_player, HallucinationClearReason.ReachedLucid));
                }
            }
            if (newValue <= 0 && !InBreakdown && _player.IsAlive) StartBreakdown();
        }

        private void StartBreakdown()
        {
            var b = _c.Breakdown;
            InBreakdown = true;
            _breakdownLeft = b.Duration;
            BreakdownCount++;
            _player.Conditions.Set(ActorConditionIds.InBreakdown, true);
            _stats.RemoveModifiersFromSource(BreakdownSource);
            if (b.EnemyDamageToPlayerLessPct != 0)
                _stats.AddModifier(new StatModifier("damage_taken_pct", ModifierKind.More, -b.EnemyDamageToPlayerLessPct, BreakdownSource));
            foreach (string what in b.Clears)
            {
                if (what == "dread") Ailments?.Clear(_player, AilmentType.Dread);
            }
            Hallucinations.ClearAll();
            _spawnRequests.Clear();
            _bus?.Publish(new OnBreakdownStarted(_player));
            _bus?.Publish(new OnHallucinationsCleared(_player, HallucinationClearReason.Breakdown));
        }

        private void EndBreakdown()
        {
            var b = _c.Breakdown;
            InBreakdown = false;
            _breakdownLeft = 0;
            _player.Conditions.Set(ActorConditionIds.InBreakdown, false);
            _stats.RemoveModifiersFromSource(BreakdownSource);

            _shatteredLeft = b.Shattered.Duration;
            _stats.RemoveModifiersFromSource(ShatteredSource);
            if (b.Shattered.DamageDealtLessPct != 0)
                _stats.AddModifier(new StatModifier("damage_pct", ModifierKind.More, -b.Shattered.DamageDealtLessPct, ShatteredSource));
            if (b.Shattered.MovementSpeedPct != 0)
                _stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, b.Shattered.MovementSpeedPct, ShatteredSource));
            _player.Conditions.Set(ActorConditionIds.Shattered, true);

            _numbLeft = b.Numb.Duration;
            _sanity.Floor = 1;
            _sanity.Set(b.ResetSanityTo);
            RefreshThresholdModifiers();
            _bus?.Publish(new OnBreakdownEnded(_player));
        }

        private void EndStatus(bool clearCount)
        {
            InBreakdown = false;
            _breakdownLeft = 0;
            _shatteredLeft = 0;
            _stats.RemoveModifiersFromSource(BreakdownSource);
            _stats.RemoveModifiersFromSource(ShatteredSource);
            _player.Conditions.Set(ActorConditionIds.InBreakdown, false);
            _player.Conditions.Set(ActorConditionIds.Shattered, false);
            if (clearCount) BreakdownCount = 0;
            RefreshThresholdModifiers();
        }

        /// <summary>
        /// (Re)builds the threshold modifiers when <c>sanity_bonus_effect_pct</c> or Shattered changed. While
        /// Shattered only the penalties (more damage taken) are kept (MECHANICS 5.7).
        /// </summary>
        private void RefreshThresholdModifiers()
        {
            double bonus = _stats.Get("sanity_bonus_effect_pct");
            bool shattered = IsShattered && _c.Breakdown.Shattered.ThresholdBonusesSuppressed;
            if (bonus == _modsBonusEffect && shattered == _modsShattered) return;
            _modsBonusEffect = bonus;
            _modsShattered = shattered;
            _stats.RemoveModifiersFromSource(SanityRules.ModifierSource);
            foreach (StatModifier m in Rules.CreateThresholdModifiers(bonus))
                if (!shattered || m.Stat == "damage_taken_pct") _stats.AddModifier(m);
        }

        // ================================================================== save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            save.Character.Sanity = _sanity.Current;
            save.Character.BreakdownCount = BreakdownCount;
            foreach (string id in _loreRead)
                if (!save.World.LoreRead.Contains(id)) save.World.LoreRead.Add(id);
        }

        /// <inheritdoc/>
        public void ReadFrom(SaveGame save)
        {
            EndStatus(clearCount: false);
            _numbLeft = 0;
            _sanity.Floor = 0;
            _suppressEvents = true;
            try { _sanity.Set(save.Character.Sanity); }
            finally { _suppressEvents = false; }
            State = Rules.StateFor(_sanity.Current);
            SanityRules.ApplyConditions(_player.Conditions, State);
            BreakdownCount = save.Character.BreakdownCount;
            _loreRead.Clear();
            foreach (string id in save.World.LoreRead) _loreRead.Add(id);
            if (_sanity.Current <= 0 && _player.IsAlive) StartBreakdown();
        }
    }
}

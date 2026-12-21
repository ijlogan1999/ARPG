using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Ailments of MECHANICS section 3: bleed and burn (DoTs, 8 stored, only the strongest deals damage, 4 Hz
    /// ticks through <see cref="IDamagePipeline.ResolveDot"/>), chill (magnitude formula, always on a cold hit,
    /// strongest only), freeze (build-up, decay, immunity window, unique/boss threshold growth), shock (increased
    /// damage taken, strongest only, cap 50 %) and dread (3 independent stacks: slow, less damage dealt on
    /// monsters, sanity drain on the player). Drive it with <see cref="Tick"/> once per simulation step.
    /// </summary>
    /// <remarks>
    /// Effects are applied as stat modifiers on the target under the sources <c>ailment_chill</c>,
    /// <c>ailment_shock</c>, <c>ailment_dread</c> and as conditions on its own <see cref="ICombatant.Conditions"/>
    /// (<c>target_chilled</c>, <c>target_shocked</c>, <c>target_bleeding</c>, <c>target_burning</c>,
    /// <c>target_dreaded</c>, plus <see cref="ActorConditionIds.Frozen"/>). Freeze and shock respect
    /// <c>enemies_can_inflict</c> (D30). Targets are processed in the order they were first afflicted.
    /// </remarks>
    public sealed class AilmentSystem : IAilmentSystem
    {
        /// <summary>DoT tick interval (4 Hz).</summary>
        public const double DotTickInterval = 0.25;
        /// <summary>Modifier source of the chill slow.</summary>
        public const string ChillSource = "ailment_chill";
        /// <summary>Modifier source of the shock damage-taken bonus.</summary>
        public const string ShockSource = "ailment_shock";
        /// <summary>Modifier source of the dread slow and less-damage.</summary>
        public const string DreadSource = "ailment_dread";

        private const double Eps = 1e-9;

        private readonly ConstantsAilments _a;
        private readonly IRandom _rng;
        private readonly IEventBus _bus;
        private readonly IDamagePipeline _pipeline;
        private readonly Progression.MonsterScaling _scaling;
        private readonly Dictionary<IDamageable, State> _states = new Dictionary<IDamageable, State>();
        private readonly List<State> _order = new List<State>();

        private sealed class Dot
        {
            public IDamageSource Source;
            public double Dps;
            public double Remaining;
        }

        private sealed class Stack
        {
            public IDamageSource Source;
            public double EffectMult;
            public double Remaining;
        }

        private sealed class State
        {
            public IDamageable Target;
            public readonly List<Dot> Bleeds = new List<Dot>();
            public readonly List<Dot> Burns = new List<Dot>();
            public double BleedTimer, BurnTimer;
            public double Chill, ChillRemaining;
            public double Shock, ShockRemaining;
            public readonly List<Stack> Dread = new List<Stack>();
            public double FreezeBuildup, SinceBuildup, FrozenRemaining, FreezeImmunity, FreezeGrowth = 1.0, SinceFreeze;
            public bool ModsDirty;
        }

        /// <summary>Creates the system. It ticks DoTs through <paramref name="pipeline"/>.</summary>
        public AilmentSystem(GameDatabase db, IRandom rng, IEventBus bus, IDamagePipeline pipeline)
        {
            if (db == null) throw new ArgumentNullException(nameof(db));
            _a = db.Constants.Ailments;
            _rng = rng ?? throw new ArgumentNullException(nameof(rng));
            _bus = bus;
            _pipeline = pipeline ?? throw new ArgumentNullException(nameof(pipeline));
            _scaling = new Progression.MonsterScaling(db);
        }

        // ================================================================== queries

        /// <inheritdoc/>
        public bool Has(IDamageable target, AilmentType ailment)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return false;
            switch (ailment)
            {
                case AilmentType.Bleed: return s.Bleeds.Count > 0;
                case AilmentType.Burn: return s.Burns.Count > 0;
                case AilmentType.Chill: return s.Chill > 0 || s.FrozenRemaining > 0;
                case AilmentType.Freeze: return s.FrozenRemaining > 0;
                case AilmentType.Shock: return s.Shock > 0;
                case AilmentType.Dread: return s.Dread.Count > 0;
                default: return false;
            }
        }

        /// <summary>
        /// Current magnitude: highest DPS for bleed/burn, slow fraction (0–0.3) for chill (max while frozen),
        /// increased damage taken in percent for shock, stack count for dread, freeze build-up for freeze.
        /// </summary>
        public double Magnitude(IDamageable target, AilmentType ailment)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return 0;
            switch (ailment)
            {
                case AilmentType.Bleed: return Strongest(s.Bleeds)?.Dps ?? 0;
                case AilmentType.Burn: return Strongest(s.Burns)?.Dps ?? 0;
                case AilmentType.Chill: return s.FrozenRemaining > 0 ? _a.Types.Chill.MaxEffectPct / 100.0 : s.Chill;
                case AilmentType.Shock: return s.Shock;
                case AilmentType.Dread: return s.Dread.Count;
                case AilmentType.Freeze: return s.FreezeBuildup;
                default: return 0;
            }
        }

        /// <summary>Seconds left on an ailment (longest instance for bleed/burn/dread; 0 when absent).</summary>
        public double Remaining(IDamageable target, AilmentType ailment)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return 0;
            switch (ailment)
            {
                case AilmentType.Bleed: return MaxRemaining(s.Bleeds);
                case AilmentType.Burn: return MaxRemaining(s.Burns);
                case AilmentType.Chill: return Math.Max(s.ChillRemaining, s.FrozenRemaining);
                case AilmentType.Freeze: return s.FrozenRemaining;
                case AilmentType.Shock: return s.ShockRemaining;
                case AilmentType.Dread:
                    double m = 0;
                    foreach (Stack st in s.Dread) m = Math.Max(m, st.Remaining);
                    return m;
                default: return 0;
            }
        }

        /// <summary>Stored bleed or burn instances (≤ 8).</summary>
        public int StoredDots(IDamageable target, AilmentType ailment)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return 0;
            return ailment == AilmentType.Bleed ? s.Bleeds.Count : ailment == AilmentType.Burn ? s.Burns.Count : 0;
        }

        /// <summary>True while the target cannot be frozen after a freeze ended.</summary>
        public bool IsFreezeImmune(IDamageable target) => target != null && _states.TryGetValue(target, out State s) && s.FreezeImmunity > 0;

        /// <summary>Current freeze threshold multiplier (unique/boss growth, 1 otherwise).</summary>
        public double FreezeThresholdMultiplier(IDamageable target) => target != null && _states.TryGetValue(target, out State s) ? s.FreezeGrowth : 1.0;

        /// <inheritdoc/>
        public int DreadStacks(IDamageable target) => target != null && _states.TryGetValue(target, out State s) ? s.Dread.Count : 0;

        /// <inheritdoc/>
        public double DreadSanityDrainPerSecond(IDamageable target)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return 0;
            double sum = 0;
            foreach (Stack st in s.Dread) sum += _a.Types.Dread.PerStackPlayerSanityDrainPerSec * st.EffectMult;
            return sum;
        }

        /// <summary>Ailment threshold of a target (MECHANICS 3.1).</summary>
        public double ThresholdOf(IDamageable target)
        {
            if (target is ICombatActor ca) return ca.AilmentThreshold;
            if (target.Team == Team.Player) return target.Stats.Get("max_life") * (1 + target.Stats.Get("ailment_threshold_pct") / 100.0);
            return _scaling.AilmentThreshold(Math.Max(1, target.Level), target.Rarity);
        }

        // ================================================================== application

        /// <inheritdoc/>
        public void OnHitResolved(in DamageResult result)
        {
            IDamageable target = result.Target;
            if (target == null || !target.IsAlive || result.Evaded || result.Blocked || result.Ignored || result.IsDot) return;
            IDamageSource source = result.Source;
            StatCollection att = source?.SourceStats;
            StatCollection ts = target.Stats;
            SkillTags tags = result.Tags;
            bool byMonster = source?.Owner != null && source.Owner.Team == Team.Monster;
            double threshold = ThresholdOf(target);
            if (threshold <= 0) threshold = 1;
            double chanceInc = 1.0 + A(att, "ailment_chance_pct", tags) / 100.0;
            double[] flat = result.AilmentFlatChancePct;
            DamageByType dealt = result.Dealt;
            DamageByType hit = result.HitDamage;
            double dotInc = A(att, "damage_over_time_pct", tags) + A(att, "ailment_damage_pct", tags);

            // Bleed: flat chance only, on hits with physical damage.
            if (dealt.Physical > 0 && (!byMonster || _a.Types.Bleed.EnemiesCanInflict))
            {
                double chance = Flat(flat, AilmentType.Bleed) + A(att, "bleed_chance_pct", tags);
                if (Roll(chance) && !Avoid(ts, "bleed_avoid_pct"))
                {
                    double dps = _a.Types.Bleed.DotPctOfHitPerSec / 100.0 * hit.Physical * (1 + (dotInc + A(att, "bleed_damage_pct", tags)) / 100.0);
                    double dur = Duration(_a.Types.Bleed.BaseDuration, att, tags, "bleed_duration_pct", target);
                    AddDot(Get(target).Bleeds, source, dps, dur, (int)_a.Types.Bleed.MaxStored);
                    Mark(target);
                    Publish(source, target, AilmentType.Bleed, dur, dps);
                }
            }

            // Burn: threshold chance.
            if (dealt.Fire > 0 && (!byMonster || _a.Types.Burn.EnemiesCanInflict))
            {
                double chance = ThresholdChance(Flat(flat, AilmentType.Burn) + A(att, "burn_chance_pct", tags), dealt.Fire, threshold, chanceInc);
                if (Roll(chance) && !Avoid(ts, "burn_avoid_pct"))
                {
                    double dps = BurnDps(hit.Fire, att, tags);
                    double dur = Duration(_a.Types.Burn.BaseDuration, att, tags, "burn_duration_pct", target);
                    AddDot(Get(target).Burns, source, dps, dur, (int)_a.Types.Burn.MaxStored);
                    Mark(target);
                    Publish(source, target, AilmentType.Burn, dur, dps);
                }
            }

            // Chill: always on cold damage; freeze build-up.
            if (dealt.Cold > 0)
            {
                if ((!byMonster || _a.Types.Chill.EnemiesCanInflict) && !Avoid(ts, "chill_avoid_pct"))
                {
                    double slow = ChillMagnitude(dealt.Cold, threshold, A(att, "chill_effect_pct", tags));
                    if (slow > 0)
                    {
                        State s = Get(target);
                        if (slow >= s.Chill - Eps)
                        {
                            double dur = Duration(_a.Types.Chill.BaseDuration, att, tags, "chill_duration_pct", target);
                            s.Chill = slow;
                            s.ChillRemaining = dur;
                            s.ModsDirty = true;
                            Mark(target);
                            Publish(source, target, AilmentType.Chill, dur, slow);
                        }
                    }
                }
                if (!byMonster || _a.Types.Freeze.EnemiesCanInflict)
                    AddFreezeBuildup(source, target, dealt.Cold * (1 + A(att, "freeze_buildup_pct", tags) / 100.0), threshold, att, tags);
            }

            // Shock: threshold chance, strongest only.
            if (dealt.Lightning > 0 && (!byMonster || _a.Types.Shock.EnemiesCanInflict))
            {
                double chance = ThresholdChance(Flat(flat, AilmentType.Shock) + A(att, "shock_chance_pct", tags), dealt.Lightning, threshold, chanceInc);
                if (Roll(chance) && !Avoid(ts, "shock_avoid_pct"))
                {
                    double mag = Math.Min(_a.Types.Shock.EffectDamageTakenIncreasedPct * (1 + A(att, "shock_effect_pct", tags) / 100.0), _a.Types.Shock.MaxEffectPct);
                    State s = Get(target);
                    if (mag >= s.Shock - Eps)
                    {
                        double dur = Duration(_a.Types.Shock.BaseDuration, att, tags, "shock_duration_pct", target);
                        s.Shock = mag;
                        s.ShockRemaining = dur;
                        s.ModsDirty = true;
                        Mark(target);
                        Publish(source, target, AilmentType.Shock, dur, mag);
                    }
                }
            }

            // Dread: threshold chance, 3 independent stacks, the oldest replaced.
            if (dealt.Eldritch > 0 && (!byMonster || _a.Types.Dread.EnemiesCanInflict))
            {
                double chance = ThresholdChance(Flat(flat, AilmentType.Dread) + A(att, "dread_chance_pct", tags), dealt.Eldritch, threshold, chanceInc);
                if (Roll(chance) && !Avoid(ts, "dread_avoid_pct"))
                {
                    double dur = Duration(_a.Types.Dread.BaseDuration, att, tags, "dread_duration_pct", target);
                    if (ts.Registry.Contains("self_dread_duration_reduced_pct"))
                        dur *= Math.Max(0, 1 - ts.Get("self_dread_duration_reduced_pct") / 100.0);
                    State s = Get(target);
                    if (s.Dread.Count >= (int)_a.Types.Dread.MaxStacks)
                    {
                        int oldest = 0;
                        for (int i = 1; i < s.Dread.Count; i++) if (s.Dread[i].Remaining < s.Dread[oldest].Remaining) oldest = i;
                        s.Dread.RemoveAt(oldest);
                    }
                    s.Dread.Add(new Stack { Source = source, EffectMult = 1 + A(att, "dread_effect_pct", tags) / 100.0, Remaining = dur });
                    s.ModsDirty = true;
                    Mark(target);
                    Publish(source, target, AilmentType.Dread, dur, s.Dread.Count);
                }
            }

            FlushMods();
        }

        /// <summary>
        /// Applies an ailment directly (skills, scripted effects, tests) without a chance roll. Magnitude: DPS for
        /// bleed/burn, slow fraction for chill, percent for shock; ignored for dread (adds one stack) and freeze
        /// (freezes immediately unless immune).
        /// </summary>
        public void Apply(IDamageSource source, IDamageable target, AilmentType ailment, double magnitude, double durationSeconds)
        {
            if (target == null || !target.IsAlive) return;
            State s = Get(target);
            switch (ailment)
            {
                case AilmentType.Bleed: AddDot(s.Bleeds, source, magnitude, durationSeconds, (int)_a.Types.Bleed.MaxStored); break;
                case AilmentType.Burn: AddDot(s.Burns, source, magnitude, durationSeconds, (int)_a.Types.Burn.MaxStored); break;
                case AilmentType.Chill:
                    if (magnitude >= s.Chill - Eps) { s.Chill = Math.Min(magnitude, _a.Types.Chill.MaxEffectPct / 100.0); s.ChillRemaining = durationSeconds; }
                    break;
                case AilmentType.Shock:
                    if (magnitude >= s.Shock - Eps) { s.Shock = Math.Min(magnitude, _a.Types.Shock.MaxEffectPct); s.ShockRemaining = durationSeconds; }
                    break;
                case AilmentType.Dread:
                    if (s.Dread.Count >= (int)_a.Types.Dread.MaxStacks) s.Dread.RemoveAt(0);
                    s.Dread.Add(new Stack { Source = source, EffectMult = 1, Remaining = durationSeconds });
                    break;
                case AilmentType.Freeze:
                    if (s.FreezeImmunity <= 0) Freeze(source, target, s, durationSeconds);
                    break;
            }
            s.ModsDirty = true;
            Mark(target);
            Publish(source, target, ailment, durationSeconds, magnitude);
            FlushMods();
        }

        // ================================================================== formulas (public for tooltips/tests)

        /// <summary>Threshold chance: <c>clamp(flat + 100 × dealt/threshold × (1 + ailment_chance_pct/100), 0, 100)</c> (the increase passed as a multiplier).</summary>
        public double ThresholdChance(double flatPct, double dealt, double threshold, double chanceIncMult)
        {
            double c = flatPct + _a.AilmentChanceScale * 100.0 * (dealt / threshold) * chanceIncMult;
            return c < 0 ? 0 : c > 100 ? 100 : c;
        }

        /// <summary>Chill slow fraction: <c>0.5 × (cold/threshold)^0.4 × (1 + chill_effect_pct/100)</c>, 0 below 5 %, capped at 30 %.</summary>
        public double ChillMagnitude(double coldDealt, double threshold, double chillEffectPct)
        {
            if (coldDealt <= 0 || threshold <= 0) return 0;
            double slow = 0.5 * Math.Pow(coldDealt / threshold, 0.4) * (1 + chillEffectPct / 100.0);
            if (slow * 100.0 < _a.Types.Chill.MinEffectPct) return 0;
            return Math.Min(slow, _a.Types.Chill.MaxEffectPct / 100.0);
        }

        /// <summary>Burn DPS from an attacker-side fire hit: <c>20 % × fire × (1 + (damage_over_time_pct + burn_damage_pct)/100)</c>.</summary>
        public double BurnDps(double fireHit, StatCollection attacker, SkillTags tags)
        {
            double inc = A(attacker, "damage_over_time_pct", tags) + A(attacker, "ailment_damage_pct", tags) + A(attacker, "burn_damage_pct", tags);
            return _a.Types.Burn.DotPctOfHitPerSec / 100.0 * fireHit * (1 + inc / 100.0);
        }

        /// <summary>The freeze threshold of a target: <c>0.5 × ailment threshold × growth</c>.</summary>
        public double FreezeThreshold(IDamageable target) =>
            _a.Types.Freeze.BuildupThresholdRatio * ThresholdOf(target) * FreezeThresholdMultiplier(target);

        // ================================================================== tick

        /// <inheritdoc/>
        public void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            for (int i = 0; i < _order.Count; i++)
            {
                State s = _order[i];
                if (!s.Target.IsAlive) { Drop(s); i--; continue; }
                TickDots(s, s.Bleeds, ref s.BleedTimer, DamageType.Physical, deltaSeconds);
                if (!s.Target.IsAlive) { Drop(s); i--; continue; }
                TickDots(s, s.Burns, ref s.BurnTimer, DamageType.Fire, deltaSeconds);
                if (!s.Target.IsAlive) { Drop(s); i--; continue; }

                if (s.Chill > 0 && (s.ChillRemaining -= deltaSeconds) <= Eps) { s.Chill = 0; s.ChillRemaining = 0; s.ModsDirty = true; }
                if (s.Shock > 0 && (s.ShockRemaining -= deltaSeconds) <= Eps) { s.Shock = 0; s.ShockRemaining = 0; s.ModsDirty = true; }
                for (int k = s.Dread.Count - 1; k >= 0; k--)
                    if ((s.Dread[k].Remaining -= deltaSeconds) <= Eps) { s.Dread.RemoveAt(k); s.ModsDirty = true; }
                TickFreeze(s, deltaSeconds);
                if (s.ModsDirty) ApplyMods(s);
                if (IsEmpty(s)) { Drop(s); i--; }
            }
        }

        private void TickDots(State s, List<Dot> dots, ref double timer, DamageType type, double dt)
        {
            if (dots.Count == 0) { timer = 0; return; }
            double left = dt;
            while (left > Eps && dots.Count > 0)
            {
                double step = Math.Min(left, DotTickInterval - timer);
                for (int k = 0; k < dots.Count; k++) dots[k].Remaining -= step;
                timer += step;
                left -= step;
                if (timer >= DotTickInterval - Eps)
                {
                    timer = 0;
                    Dot top = null;
                    for (int k = 0; k < dots.Count; k++)
                        if (dots[k].Remaining > -Eps && (top == null || dots[k].Dps > top.Dps)) top = dots[k];
                    if (top != null)
                    {
                        _pipeline.ResolveDot(top.Source, s.Target, type, top.Dps * DotTickInterval);
                        if (!s.Target.IsAlive) return;
                    }
                }
                bool removed = false;
                for (int k = dots.Count - 1; k >= 0; k--)
                    if (dots[k].Remaining <= Eps) { dots.RemoveAt(k); removed = true; }
                if (removed) s.ModsDirty = true;
            }
            if (dots.Count == 0) timer = 0;
        }

        private void TickFreeze(State s, double dt)
        {
            var f = _a.Types.Freeze;
            if (s.FrozenRemaining > 0)
            {
                s.FrozenRemaining -= dt;
                if (s.FrozenRemaining <= Eps)
                {
                    s.FrozenRemaining = 0;
                    s.FreezeImmunity = f.ImmunityAfter;
                    s.FreezeBuildup = 0;
                    s.ModsDirty = true;
                }
                return;
            }
            if (s.FreezeImmunity > 0) s.FreezeImmunity = Math.Max(0, s.FreezeImmunity - dt);
            if (s.FreezeGrowth > 1.0)
            {
                s.SinceFreeze += dt;
                if (s.SinceFreeze >= f.GrowthResetAfter) s.FreezeGrowth = 1.0;
            }
            if (s.FreezeBuildup > 0)
            {
                s.SinceBuildup += dt;
                double decayTime = Math.Min(dt, s.SinceBuildup - f.DecayDelay);
                if (decayTime > 0)
                {
                    double rate = f.DecayPctOfThresholdPerSec / 100.0 * FreezeThreshold(s.Target);
                    s.FreezeBuildup = Math.Max(0, s.FreezeBuildup - rate * decayTime);
                }
            }
        }

        private void AddFreezeBuildup(IDamageSource source, IDamageable target, double amount, double threshold, StatCollection att, SkillTags tags)
        {
            if (amount <= 0) return;
            State s = Get(target);
            if (s.FrozenRemaining > 0 || s.FreezeImmunity > 0) return;
            if (Avoid(target.Stats, "freeze_avoid_pct")) return;
            s.FreezeBuildup += amount;
            s.SinceBuildup = 0;
            Mark(target);
            double freezeAt = _a.Types.Freeze.BuildupThresholdRatio * threshold * s.FreezeGrowth;
            if (s.FreezeBuildup + Eps >= freezeAt)
            {
                double dur = Duration(_a.Types.Freeze.BaseDuration, att, tags, "freeze_duration_pct", target);
                Freeze(source, target, s, dur);
            }
        }

        private void Freeze(IDamageSource source, IDamageable target, State s, double duration)
        {
            var f = _a.Types.Freeze;
            bool isPlayer = target is ICombatActor ca ? ca.IsPlayer : target.Team == Team.Player;
            if (isPlayer) duration = Math.Min(duration, f.PlayerMaxDuration);
            s.FrozenRemaining = duration;
            s.FreezeBuildup = 0;
            s.SinceFreeze = 0;
            if (target.Rarity == MonsterRarity.Unique || target.Rarity == MonsterRarity.Boss)
                s.FreezeGrowth = Math.Min(s.FreezeGrowth + f.UniqueBossThresholdGrowthPctPerFreeze / 100.0, f.ThresholdGrowthCapMult);
            s.ModsDirty = true;
            Publish(source, target, AilmentType.Freeze, duration, 1);
        }

        // ================================================================== clearing

        /// <inheritdoc/>
        public void Clear(IDamageable target, AilmentType? only = null)
        {
            if (target == null || !_states.TryGetValue(target, out State s)) return;
            if (only == null) { s.Bleeds.Clear(); s.Burns.Clear(); s.Chill = 0; s.Shock = 0; s.Dread.Clear(); s.FrozenRemaining = 0; s.FreezeBuildup = 0; s.FreezeImmunity = 0; s.FreezeGrowth = 1; }
            else switch (only.Value)
            {
                case AilmentType.Bleed: s.Bleeds.Clear(); break;
                case AilmentType.Burn: s.Burns.Clear(); break;
                case AilmentType.Chill: s.Chill = 0; s.ChillRemaining = 0; break;
                case AilmentType.Shock: s.Shock = 0; s.ShockRemaining = 0; break;
                case AilmentType.Dread: s.Dread.Clear(); break;
                case AilmentType.Freeze: s.FrozenRemaining = 0; s.FreezeBuildup = 0; break;
            }
            ApplyMods(s);
            if (IsEmpty(s)) Drop(s);
        }

        /// <summary>Forgets every target (zone change).</summary>
        public void Reset()
        {
            while (_order.Count > 0) Clear(_order[0].Target);
        }

        // ================================================================== helpers

        private State Get(IDamageable t)
        {
            if (!_states.TryGetValue(t, out State s))
            {
                s = new State { Target = t };
                _states[t] = s;
                _order.Add(s);
            }
            return s;
        }

        private void Mark(IDamageable t) => Get(t).ModsDirty = true;

        private void FlushMods()
        {
            for (int i = 0; i < _order.Count; i++) if (_order[i].ModsDirty) ApplyMods(_order[i]);
        }

        private void Drop(State s)
        {
            s.Bleeds.Clear(); s.Burns.Clear(); s.Chill = 0; s.Shock = 0; s.Dread.Clear(); s.FrozenRemaining = 0;
            ApplyMods(s);
            _states.Remove(s.Target);
            _order.Remove(s);
        }

        private static bool IsEmpty(State s) =>
            s.Bleeds.Count == 0 && s.Burns.Count == 0 && s.Chill <= 0 && s.Shock <= 0 && s.Dread.Count == 0
            && s.FrozenRemaining <= 0 && s.FreezeBuildup <= 0 && s.FreezeImmunity <= 0 && s.FreezeGrowth <= 1.0;

        private void ApplyMods(State s)
        {
            s.ModsDirty = false;
            StatCollection st = s.Target.Stats;
            st.RemoveModifiersFromSource(ChillSource);
            st.RemoveModifiersFromSource(ShockSource);
            st.RemoveModifiersFromSource(DreadSource);
            bool frozen = s.FrozenRemaining > 0;
            double slow = frozen ? _a.Types.Chill.MaxEffectPct / 100.0 : s.Chill;
            if (slow > 0) st.AddModifier(new StatModifier("action_speed_pct", ModifierKind.Flat, -slow * 100.0, ChillSource));
            if (s.Shock > 0) st.AddModifier(new StatModifier("damage_taken_pct", ModifierKind.Flat, s.Shock, ShockSource));
            if (s.Dread.Count > 0)
            {
                double eff = 0;
                foreach (Stack d in s.Dread) eff += d.EffectMult;
                st.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, -_a.Types.Dread.PerStackMoveSlowPct * eff, DreadSource));
                bool isPlayer = s.Target is ICombatActor ca ? ca.IsPlayer : s.Target.Team == Team.Player;
                if (!isPlayer)
                    st.AddModifier(new StatModifier("damage_pct", ModifierKind.More, -Math.Min(90, _a.Types.Dread.PerStackMonsterDamageLessPct * eff), DreadSource));
            }
            if (s.Target is ICombatant c)
            {
                ConditionState cs = c.Conditions;
                cs.Set(ConditionIds.TargetBleeding, s.Bleeds.Count > 0);
                cs.Set(ConditionIds.TargetBurning, s.Burns.Count > 0);
                cs.Set(ConditionIds.TargetChilled, slow > 0);
                cs.Set(ConditionIds.TargetShocked, s.Shock > 0);
                cs.Set(ConditionIds.TargetDreaded, s.Dread.Count > 0);
                cs.Set(ActorConditionIds.Frozen, frozen);
            }
        }

        private static void AddDot(List<Dot> list, IDamageSource source, double dps, double duration, int maxStored)
        {
            if (dps <= 0 || duration <= 0) return;
            if (list.Count >= maxStored)
            {
                // Replace the weakest stored instance if the new one is stronger; otherwise drop it.
                int weakest = 0;
                for (int i = 1; i < list.Count; i++) if (list[i].Dps < list[weakest].Dps) weakest = i;
                if (list[weakest].Dps >= dps) return;
                list.RemoveAt(weakest);
            }
            list.Add(new Dot { Source = source, Dps = dps, Remaining = duration });
        }

        private static Dot Strongest(List<Dot> list)
        {
            Dot top = null;
            foreach (Dot d in list) if (top == null || d.Dps > top.Dps) top = d;
            return top;
        }

        private static double MaxRemaining(List<Dot> list)
        {
            double m = 0;
            foreach (Dot d in list) m = Math.Max(m, d.Remaining);
            return m;
        }

        private double Duration(double baseSeconds, StatCollection att, SkillTags tags, string specificStat, IDamageable target)
        {
            double inc = A(att, "ailment_duration_pct", tags) + A(att, specificStat, tags);
            double rarity = _scaling.AilmentDurationMult(target.Rarity);
            double self = 1 + target.Stats.Get("self_ailment_duration_pct") / 100.0;
            return baseSeconds * Math.Max(0, 1 + inc / 100.0) * rarity * Math.Max(0, self);
        }

        private bool Roll(double chancePct) => chancePct > 0 && _rng.ChancePct(chancePct);

        private bool Avoid(StatCollection ts, string stat)
        {
            double v = ts.Get(stat);
            return v > 0 && _rng.ChancePct(v);
        }

        private static double Flat(double[] flat, AilmentType a) => flat != null && flat.Length > (int)a ? flat[(int)a] : 0;

        private static double A(StatCollection s, string stat, SkillTags tags) =>
            s != null && s.Registry.Contains(stat) ? s.Get(stat, tags) : 0;

        private void Publish(IDamageSource source, IDamageable target, AilmentType a, double duration, double magnitude) =>
            _bus?.Publish(new OnAilmentApplied(source, target, a, duration, magnitude));
    }
}

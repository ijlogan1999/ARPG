using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Sanity
{
    /// <summary>A request to spawn hallucinations near the player. The World/AI layer picks archetypes and positions.</summary>
    public struct HallucinationSpawnRequest
    {
        /// <summary>How many to spawn (≥ 1).</summary>
        public int Count;
        /// <summary>Rarity of each member (normal, or magic with <c>magic_chance_pct</c> chance).</summary>
        public MonsterRarity[] Rarities;
        /// <summary>Minimum spawn distance from the player in metres (outside the camera frustum where possible).</summary>
        public double MinDistance;
        /// <summary>Maximum spawn distance in metres.</summary>
        public double MaxDistance;
        /// <summary>True for a pack add (same archetype as the aggroed real pack, spawn with it).</summary>
        public bool IsPackAdd;
        /// <summary>Seconds each hallucination lives before despawning.</summary>
        public double Lifetime;
    }

    /// <summary>
    /// Rolls hallucination spawns per sanity threshold (MECHANICS 5.5): every <c>hallucination_interval</c> seconds
    /// at Unsettled or below, with <c>hallucination_chance</c>, spawn <c>hallucination_group</c> members; pack adds on
    /// real-pack aggro; never more than <c>max_alive</c> alive. Engine-free: it only returns requests and counts
    /// what it believes is alive (report removals with <see cref="OnRemoved"/>).
    /// </summary>
    public sealed class HallucinationScheduler
    {
        /// <summary>Chance (%) that a hallucination is magic instead of normal (constants.json <c>sanity.hallucinations.magic_chance_pct</c>).</summary>
        public double MagicChancePct => _cfg.MagicChancePct;

        private readonly SanityRules _rules;
        private readonly ConstantsSanityHallucinations _cfg;
        private readonly IRandom _rng;
        private double _timer;

        /// <summary>Creates a scheduler.</summary>
        public HallucinationScheduler(SanityRules rules, ConstantsSanityHallucinations cfg, IRandom rng)
        {
            _rules = rules ?? throw new ArgumentNullException(nameof(rules));
            _cfg = cfg ?? throw new ArgumentNullException(nameof(cfg));
            _rng = rng ?? throw new ArgumentNullException(nameof(rng));
        }

        /// <summary>Hallucinations believed alive.</summary>
        public int AliveCount { get; private set; }

        /// <summary>Cap on alive hallucinations (6).</summary>
        public int MaxAlive => (int)_cfg.MaxAlive;

        /// <summary>Seconds accumulated toward the next roll.</summary>
        public double Timer => _timer;

        /// <summary>
        /// Advances the roll timer. When <paramref name="eligible"/> is false (not in a combat zone, in a safe haven,
        /// Breakdown) the timer pauses. Adds at most one request to <paramref name="output"/>; returns true if it did.
        /// </summary>
        public bool Tick(double deltaSeconds, SanityState state, bool eligible, List<HallucinationSpawnRequest> output)
        {
            ConstantsSanityThreshold row = _rules.Row(state);
            if (!eligible || row.HallucinationInterval <= 0 || row.HallucinationChance <= 0) return false;
            _timer += deltaSeconds;
            if (_timer < row.HallucinationInterval) return false;
            _timer -= row.HallucinationInterval;
            if (!_rng.ChancePct(row.HallucinationChance * 100.0)) return false;
            int lo = (int)Math.Round(row.HallucinationGroup[0]);
            int hi = (int)Math.Round(row.HallucinationGroup[row.HallucinationGroup.Count - 1]);
            int n = lo >= hi ? lo : _rng.NextInt(lo, hi + 1);
            return Emit(n, false, output);
        }

        /// <summary>
        /// A real pack first aggroed: with the threshold's <c>hallucination_pack_add_chance</c>, request 1–2
        /// hallucinated members of the pack's archetype.
        /// </summary>
        public bool RollPackAdd(SanityState state, List<HallucinationSpawnRequest> output)
        {
            double chance = _rules.Row(state).HallucinationPackAddChance;
            if (chance <= 0 || !_rng.ChancePct(chance * 100.0)) return false;
            return Emit(_rng.NextInt(1, 3), true, output);
        }

        /// <summary>Reports hallucinations removed (killed, timed out, faded).</summary>
        public void OnRemoved(int count = 1) => AliveCount = Math.Max(0, AliveCount - count);

        /// <summary>Forgets every hallucination (cleared on Lucid, Breakdown or respawn) and restarts the timer.</summary>
        public void ClearAll()
        {
            AliveCount = 0;
            _timer = 0;
        }

        private bool Emit(int n, bool packAdd, List<HallucinationSpawnRequest> output)
        {
            n = Math.Min(n, MaxAlive - AliveCount);
            if (n <= 0) return false;
            var rarities = new MonsterRarity[n];
            for (int i = 0; i < n; i++) rarities[i] = _rng.ChancePct(MagicChancePct) ? MonsterRarity.Magic : MonsterRarity.Normal;
            AliveCount += n;
            output?.Add(new HallucinationSpawnRequest
            {
                Count = n,
                Rarities = rarities,
                MinDistance = _cfg.SpawnDistance[0],
                MaxDistance = _cfg.SpawnDistance[_cfg.SpawnDistance.Count - 1],
                IsPackAdd = packAdd,
                Lifetime = _cfg.Lifetime,
            });
            return true;
        }
    }
}

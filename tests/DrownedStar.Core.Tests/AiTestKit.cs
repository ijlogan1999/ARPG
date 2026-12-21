using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Helpers for AI tests: a director on a <see cref="SimpleAiWorld"/>, stepping, and a telegraph audit.</summary>
    internal sealed class AiTestKit
    {
        public readonly SimpleAiWorld World = new SimpleAiWorld();
        public readonly AiDirector Director;
        public readonly TelegraphAudit Audit = new TelegraphAudit();
        public readonly List<AiEvent> Events = new List<AiEvent>();

        public AiTestKit(ulong seed = 42, string zoneId = null)
        {
            Director = new AiDirector(TestData.Db, CombatTestUtil.Registry, World, new Rng.Pcg32(seed, 3));
            if (zoneId != null) Director.ZoneId = zoneId;
            World.PlayerPosition = new Position3(0, 0, 0);
        }

        public AiAgent Spawn(string enemyId, float x, float z, AiSpawnOptions o = null, int level = 10, MonsterRarity rarity = MonsterRarity.Normal) =>
            Director.Spawn(enemyId, level, rarity, new Position3(x, 0, z), o);

        /// <summary>Ticks the director and moves agents straight toward their intent.</summary>
        public void Step(double dt = 0.05)
        {
            Director.Tick(dt);
            Audit.Record(Director);
            Events.AddRange(Director.Events);
            foreach (AiAgent a in Director.Agents)
                if (a.Monster.IsAlive && a.Intent.HasMoveTarget)
                    a.Monster.SetPosition(AiMath.MoveToward(a.Position, a.Intent.MoveTarget, a.Intent.MoveSpeed * dt));
        }

        public void Run(double seconds, double dt = 0.05)
        {
            int n = (int)Math.Round(seconds / dt);
            for (int i = 0; i < n; i++) Step(dt);
        }

        /// <summary>Steps until the predicate holds; fails after <paramref name="maxSeconds"/>.</summary>
        public double Until(Func<bool> predicate, double maxSeconds, string what, double dt = 0.05)
        {
            double t = 0;
            while (!predicate())
            {
                Assert.True(t < maxSeconds, "timed out after " + maxSeconds + " s waiting for: " + what);
                Step(dt);
                t += dt;
            }
            return t;
        }

        public bool HasEvent(AiEventKind kind, string id = null)
        {
            foreach (AiEvent e in Events) if (e.Kind == kind && (id == null || e.Id == id)) return true;
            return false;
        }

        public static void Damage(AiAgent a, double pctOfMax)
        {
            double lost = a.Monster.Life.Max * pctOfMax / 100.0;
            a.Monster.ApplyDamage(new Combat.DamageResult { LifeLost = lost });
            a.Director.NotifyMonsterHit(a);
        }

        public static void SetLifePct(AiAgent a, double pct) => a.Monster.Life.Set(a.Monster.Life.Max * pct / 100.0);
    }

    /// <summary>
    /// Checks the telegraph contract: every attack request has a telegraph with the same sequence emitted earlier, and
    /// the first hit of each step/decal lands exactly one fill after its decal appeared (extra hits later).
    /// </summary>
    internal sealed class TelegraphAudit
    {
        private readonly Dictionary<(int, int, int), TelegraphRequest> _decals = new Dictionary<(int, int, int), TelegraphRequest>();
        private readonly HashSet<int> _sequences = new HashSet<int>();
        public readonly List<string> Violations = new List<string>();
        public int Telegraphs, Requests, Checked;
        public double Tolerance = 0.051;

        public void Record(AiDirector d)
        {
            foreach (TelegraphRequest t in d.Telegraphs)
            {
                Telegraphs++;
                _sequences.Add(t.Sequence);
                _decals[(t.Sequence, t.Step, t.Decal)] = t;
                if (t.Duration > 0 && t.Duration < AiDirector.MinDecalWindup - 1e-9 && t.Area.Shape != TelegraphShape.Tell)
                    Violations.Add(t.AttackId + ": decal fill " + t.Duration + " < 0.35 s");
            }
            foreach (AttackRequest r in d.Attacks)
            {
                Requests++;
                if (!_sequences.Contains(r.Sequence))
                {
                    Violations.Add(r.Attack.Id + " (" + r.Agent.Profile.Enemy.Id + "): hit with no telegraph (seq " + r.Sequence + ")");
                    continue;
                }
                if (!_decals.TryGetValue((r.Sequence, r.Step, r.Decal), out TelegraphRequest t)) continue;
                Checked++;
                double lead = r.Time - t.Time;
                if (r.HitIndex == r.Step && Math.Abs(lead - t.Duration) > Tolerance)
                    Violations.Add(r.Attack.Id + ": hit " + lead.ToString("0.000") + " s after decal, fill " + t.Duration.ToString("0.000"));
                if (lead + 1e-9 < t.Duration - Tolerance)
                    Violations.Add(r.Attack.Id + ": hit before its decal filled (" + lead.ToString("0.000") + " < " + t.Duration.ToString("0.000") + ")");
            }
        }

        public void AssertClean()
        {
            Assert.True(Violations.Count == 0, string.Join("\n", Violations.GetRange(0, Math.Min(20, Violations.Count))));
        }
    }
}

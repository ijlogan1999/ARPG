using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>The Tide-Bishop's cavern in a session: water, words, the way out and the last scene.</summary>
    public class CisternTests
    {
        private const string Quest = "quest_m05_the_tide_bishop";

        private static (GameSession s, SimpleAiWorld w, TideBishopBehaviour b) Arena(string cls = "zealot")
        {
            var w = new SimpleAiWorld();
            var s = new GameSession(TestData.Db, cls, 14, 5, w);
            s.World.PlaceIn(GameSession.EndingZone);
            s.Director.ZoneId = GameSession.EndingZone;
            AiAgent a = s.SpawnBoss(TestData.Db.Zones.Get(GameSession.EndingZone).Bosses[0]);
            var b = (TideBishopBehaviour)a.Behaviour;
            b.EngageRadius = 0; // he speaks first
            return (s, w, b);
        }

        private static void Stand(GameSession s, SimpleAiWorld w, Position3 at) { s.Player.SetPosition(at); w.PlayerPosition = at; }

        private static void Run(GameSession s, double seconds, bool heal = true)
        {
            for (double t = 0; t < seconds; t += 0.05)
            {
                if (heal) s.Player.Life.Fill();
                s.Player.SanitySystem.Environment = default;
                s.Director.Tick(0.05);
                s.TickSystems(0.05);
            }
        }

        private static Position3 South(TideBishopBehaviour b, double m) => AiMath.Offset(b.Agent.Home, new Position3(0, 0, -1), m);

        private static void Begin(GameSession s)
        {
            foreach (QuestDef q in TestData.Db.Quests)
            {
                if (q.Type != "main" || q.Id == Quest) continue;
                s.Quests.TryStart(q.Id);
                foreach (QuestObjective o in q.Objectives) s.Quests.CompleteObjective(o.Id);
                s.Quests.TryTurnIn(q.Id);
            }
            s.Quests.TryStart(Quest);
            Assert.Equal(QuestState.Active, s.Quests.GetState(Quest));
            s.World.PlaceIn(GameSession.EndingZone); // the first objective is to come here
        }

        [Fact]
        public void EachNewPhaseOfABossRefillsTonics()
        {
            (GameSession s, SimpleAiWorld w, TideBishopBehaviour b) = Arena();
            Stand(s, w, South(b, 4));
            b.EngageRadius = 40;
            Run(s, 1);
            Assert.True(b.Encounter.Started);
            foreach (var t in s.Player.Tonics.Slots) t.Charges = 0;
            b.Agent.Monster.Life.Set(b.Agent.Monster.Life.Max * 0.6);
            Run(s, 8);
            Assert.Equal(1, b.Encounter.PhaseIndex);
            Assert.Equal(TestData.Db.Constants.Tonics.BossPhaseChangeCharges, s.Player.Tonics.Slots[0].Charges);
        }

        [Fact]
        public void HeSpeaksBeforeTheFirstFightAndNotBeforeTheSecond()
        {
            var (s, w, b) = Arena();
            Begin(s);
            Stand(s, w, South(b, 19));
            Assert.False(s.TalkBeforeFight());
            Stand(s, w, South(b, 16));
            Run(s, 0.5);
            Assert.Null(s.Boss);
            Assert.True(s.TalkBeforeFight());
            Assert.True(s.Dialogue.IsActive);
            int lines = 0;
            while (s.Dialogue.IsActive) { s.Dialogue.Advance(); lines++; }
            Assert.Equal(6, lines); // the Zealot's own lines among them
            Assert.False(s.TalkBeforeFight());
            Assert.NotNull(s.Boss);

            s.Player.Die(default);
            s.Respawn(true);
            b = s.TideBishop;
            b.EngageRadius = 0;
            Assert.False(b.Encounter.Started);
            Stand(s, w, South(b, 16));
            Assert.False(s.TalkBeforeFight());
            Assert.False(s.Dialogue.IsActive);
            Assert.NotNull(s.Boss);
        }

        [Fact]
        public void KneeDeepWaterSlowsThePlayerOutsideTheDaisOnly()
        {
            var (s, w, b) = Arena();
            Stand(s, w, South(b, 12));
            double dry = s.Player.MoveSpeed;
            b.StartEncounter();
            Run(s, 1);
            b.Encounter.SetWater("w1", 2);
            Run(s, 1);
            Assert.InRange(s.WaterDepth, 0.05, 0.55);
            Assert.Equal(dry, s.Player.MoveSpeed, 6);
            Run(s, 1.2);
            Assert.Equal(0.6, s.WaterDepth, 3);
            Assert.Equal(dry * 0.85, s.Player.MoveSpeed, 6);
            Assert.Equal(15, s.Player.Stats.Get("lightning_damage_taken_pct"));
            Stand(s, w, South(b, 3));
            Run(s, 0.1);
            Assert.Equal(dry, s.Player.MoveSpeed, 6);
            Assert.Equal(0, s.Player.Stats.Get("lightning_damage_taken_pct"));
        }

        [Fact]
        public void TheDrainedFloorSlidesNorthAndTheFloodDrowns()
        {
            var (s, w, b) = Arena();
            Stand(s, w, South(b, 12));
            b.StartEncounter();
            Run(s, 0.2);
            b.Encounter.SetWater("w2", 0.1);
            Run(s, 0.3);
            Assert.Equal(0.5, s.WaterDrift.Z, 6);
            b.Encounter.SetWater("w3", 0.1);
            Run(s, 0.3);
            Assert.Equal(0, s.WaterDrift.Z);
            Assert.True(s.Player.Dodge.Unprotected);
            s.Player.Life.Fill();
            double before = s.Player.Life.Current;
            s.TickSystems(0.5);
            Assert.InRange(before - s.Player.Life.Current, s.Player.Life.Max * 0.01, s.Player.Life.Max * 0.016);
            s.Player.Die(default);
            s.Respawn(true);
            Assert.False(s.Player.Dodge.Unprotected);
            Assert.Equal(0, s.WaterDepth);
            Assert.Equal(0, s.Player.Stats.Get("lightning_damage_taken_pct"));
        }

        [Fact]
        public void TheSeaComesBackButNeverKillsAndTheStairEndsTheAct()
        {
            var (s, w, b) = Arena();
            Begin(s);
            var guide = new ObjectiveGuide(s);
            Stand(s, w, South(b, 12));
            b.StartEncounter();
            Run(s, 0.2);
            Assert.False(s.EndingDue);
            b.Agent.Monster.ApplyDamage(new DamageResult { LifeLost = 1e9, Target = b.Agent.Monster, Killed = true });
            s.Bus.Publish(new OnEntityKilled(b.Agent.Monster, null, MonsterRarity.Unique, b.Agent.Profile.Enemy.Id));
            Run(s, 1);
            Assert.True(s.EndingDue, s.Quests.GetState(Quest).ToString());
            GuidePoint way = guide.Main();
            Assert.Equal(s.EndingPlace.X, way.Position.X, 3);
            Assert.False(s.TryEnding()); // not here
            s.Player.Life.Set(20);
            for (int i = 0; i < 390; i++) { s.Director.Tick(0.05); s.TickSystems(0.05); }
            Assert.True(s.Player.IsAlive);
            Assert.InRange(s.Player.Life.Current, 0.5, 30);
            Stand(s, w, s.EndingPlace);
            Assert.True(s.TryEnding());
            string last = null;
            while (s.Dialogue.IsActive) { last = s.Dialogue.Text; s.Dialogue.Advance(); }
            Assert.Equal("End of Act I.", last);
            Assert.False(s.EndingDue);
            Assert.True(s.Quests.HasFlag("flag_act1_complete"));
            Assert.Null(guide.Main());
        }
    }
}

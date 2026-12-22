using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using DrownedStar.Game.Player;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using NUnit.Framework;
using UnityEngine;

namespace DrownedStar.Tests
{
    /// <summary>Holding move and the first Rite together steps between uses without changing the rate of fire (D187).</summary>
    public sealed class MoveWindowTests
    {
        private const float Dt = 1 / 120f;

        private struct Shot
        {
            public double Time, UseTime;
            public Vector3 Position;
        }

        // Runs the action timeline for some seconds; the Rite is held for holdSeconds.
        private static List<Shot> Run(string classId, double speedPct, bool move, float seconds, float holdSeconds, out Vector3 end)
        {
            GameDatabase db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data");
            var session = new GameSession(db, classId, 1, 1, new SimpleAiWorld());
            foreach (string stat in new[] { "attack_speed_pct", "cast_speed_pct" })
                session.Player.Stats.AddModifier(new StatModifier(stat, ModifierKind.Flat, speedPct, "test"));
            var actions = new PlayerActions(session);
            var shots = new List<Shot>();
            double now = 0;
            Vector3 position = Vector3.zero;
            actions.Committed += a => shots.Add(new Shot { Time = now, UseTime = a.UseTimeS, Position = position });
            for (; now < seconds; now += Dt)
            {
                session.Player.SetPosition(position.ToCore());
                var command = new PlayerCommand
                {
                    Move = move ? Vector3.right : Vector3.zero, Aim = position + Vector3.right * 6, RiteSlot = now < holdSeconds ? 0 : -1, Tonic = -1,
                };
                position += actions.Tick(command, Dt) * Dt;
            }
            end = position;
            return shots;
        }

        [Test]
        public void HoldingMoveAndFire_StepsBetweenShots_AtTheSameRate(
            [Values("occult_scholar", "gunfighter", "zealot")] string classId, [Values(0, 60)] int speedPct)
        {
            List<Shot> still = Run(classId, speedPct, false, 5, 5, out Vector3 stillEnd);
            List<Shot> moving = Run(classId, speedPct, true, 5, 5, out _);
            Assert.Greater(still.Count, 4);
            if (classId != "zealot") Assert.AreEqual(Vector3.zero, stillEnd, "nothing moves without move input"); // the Zealot lunges into each punch
            GameDatabase db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data");
            ClassDef cls = db.Classes.Get(classId);
            var timeline = new SkillTimeline(db.Constants.Movement, cls.Feel);
            CollectionAssert.AreEqual(still.Select(s => s.Time), moving.Select(s => s.Time), "rate of fire");
            float least = float.MaxValue, most = 0;
            for (int i = 1; i < moving.Count; i++)
            {
                float step = Vector3.Distance(moving[i - 1].Position, moving[i].Position);
                least = Mathf.Min(least, step);
                most = Mathf.Max(most, step);
                double window = timeline.MoveWindow(moving[i - 1].UseTime);
                float free = (float)(cls.MoveSpeedMps * window);
                if (classId == "zealot") free += 0.35f + (moving[i].UseTime > moving[i - 1].UseTime * 1.4 ? 0.25f : 0); // plus the lunge of the punch
                Assert.Greater(step, free * 0.5f, "step after shot " + i);
                Assert.Less(step, free * 1.4f + 0.1f, "still rooted for the rest of shot " + i);
            }
            Debug.Log("[MoveWindow] " + classId + " +" + speedPct + "%: use " + moving[1].UseTime.ToString("0.00") + " s, step "
                + least.ToString("0.00") + "-" + most.ToString("0.00") + " m, " + moving.Count + " shots in 5 s, standing " + still.Count);
        }

        [Test]
        public void SingleTap_FreesMovementAtTheWindow()
        {
            List<Shot> tap = Run("occult_scholar", 0, true, 0.8f, 0.02f, out Vector3 end);
            Assert.AreEqual(1, tap.Count);
            Assert.Greater(end.x - tap[0].Position.x, 0.4f, "walking again before the 0.85 s use time is over");
        }
    }
}

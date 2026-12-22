using System.Collections;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Skills;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.Items;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>Every Rite of each class used with real keys in the grey-box scene, plus tonics, class action, zoom and click-to-loot.</summary>
    [TestFixture("occult_scholar")]
    [TestFixture("gunfighter")]
    [TestFixture("zealot")]
    public sealed class ClassCombatTests : PlaySceneTest
    {
        private readonly string _classId;
        public ClassCombatTests(string classId) { _classId = classId; }
        protected override GameLaunch Start => new GameLaunch { ClassId = _classId, Level = 14, Name = "Test" };

        [UnityTest, Timeout(600000)]
        public IEnumerator EveryRite_WorksWithItsKey()
        {
            Transform body = _game.PlayerBody.transform;
            var used = new HashSet<string>();
            int hits = 0, shown = 0;
            _game.Actions.Committed += a => used.Add(a.RiteId);
            _game.Session.MonsterHit += _ => hits++;
            _game.Session.Rites.Spawned += _ => shown++;
            RitePanel panel = _game.Session.Skills.Panel;
            var log = new List<string>();
            foreach (string id in _game.Session.Db.Classes.Get(_classId).RitePool)
            {
                yield return Meet(body);
                panel.SwapLocked = false; // the player cannot do this in a fight, the test must
                panel.RemoveRite(2);
                if (panel.SlotOf(id) >= 0) panel.RemoveRite(panel.SlotOf(id));
                Assert.AreEqual(RitePanelResult.Ok, panel.SetRite(2, id), id);
                while (_game.Session.Skills.CooldownRemaining(2) > 0) yield return Hold(body, 10); // cooldowns belong to the slot
                yield return Hold(body, 0);
                int before = hits;
                Vector3 from = body.position;
                for (int i = 0; i < 90 && !used.Contains(id); i++) { KeepAlive(); Aim(body, Key.Q); yield return null; }
                Assert.IsTrue(used.Contains(id), id + " did not go off");
                for (int i = 0; i < 25; i++) { KeepAlive(); Aim(body, Key.Q); yield return null; }
                yield return Capture(_classId + "_" + id);
                yield return Hold(body, 90);
                log.Add(id + " hits " + (hits - before) + " moved " + Flat(body.position - from).magnitude.ToString("0.0"));
            }
            Debug.Log("[ClassCombat] " + _classId + ": " + string.Join("; ", log) + "; objects " + shown + ", hit stops " + _game.Feedback.Stops);
            Assert.Greater(hits, 20, "Rites hit monsters");
            Assert.Greater(_game.Feedback.Stops, 0, "hit stop");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Tonic_ClassAction_Zoom_ClickLoot()
        {
            Transform body = _game.PlayerBody.transform;
            var player = _game.Session.Player;
            player.Life.Set(player.Life.Max * 0.3);
            Press(Key.Digit1);
            yield return null;
            Press();
            yield return Frames(120);
            Assert.Greater(player.Life.Current, player.Life.Max * 0.5, "the tonic heals");

            SkillRuntime skills = _game.Session.Skills;
            if (skills.Marginalia != null) player.Sanity.Set(35); // Lucid holds one stack, Annotate needs three
            yield return null;
            for (int i = 0; i < 4; i++) skills.Marginalia?.OnSpellCast();
            skills.Fervour?.Add(100);
            if (_classId == "gunfighter") skills.Chambers.TryFire(1);
            ClassActionOutcome outcome = null;
            _game.Actions.ClassActionUsed += o => outcome = o;
            Press(Key.T);
            yield return null;
            Press();
            yield return Frames(5);
            Assert.IsNotNull(outcome);
            Assert.IsTrue(outcome.Success, "T works for " + _classId + " " + outcome.Annotate);

            float distance = _game.CameraRig.WantedDistance;
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = _mouse.position.ReadValue(), scroll = new Vector2(0, 120) });
            yield return null;
            Assert.Less(_game.CameraRig.WantedDistance, distance, "the wheel zooms in");
            yield return Frames(120);

            // Click a drop 5 m away: the character walks there and takes it, without firing.
            var rng = new Core.Rng.Pcg32(3);
            var item = _game.Session.Loot.Generator.Create("base_service_revolver", Core.Items.RarityIds.Common, 1, rng);
            _game.Session.Bus.Publish(new Core.Events.OnItemDropped(item, new Position3(body.position.x + 5, 0, body.position.z), null));
            yield return null;
            int commits = 0;
            _game.Actions.Committed += _ => commits++;
            LootView loot = _game.GroundLoot[_game.GroundLoot.Count - 1];
            for (int i = 0; i < 20; i++) { Send(Vector3.zero, false, loot.transform.position); yield return null; }
            for (int i = 0; i < 6; i++) { Send(Vector3.zero, true, loot.transform.position); yield return null; }
            Send(Vector3.zero, false);
            yield return Frames(120);
            Assert.IsNotNull(_game.Session.Items.Inventory.Find(item.InstanceId), "clicked item is in the inventory");
            Assert.AreEqual(0, commits, "the click did not fire");
        }

        private void Press(params Key[] keys) => InputSystem.QueueStateEvent(_keyboard, new KeyboardState(keys));

        // Puts the player 4 m from a living pack; the scene's three packs would run out, so more are spawned.
        private IEnumerator Meet(Transform body)
        {
            int near = 0;
            foreach (KeyValuePair<AiAgent, EnemyView> e in _game.Enemies)
                if (e.Key.Monster.IsAlive && Flat(e.Value.transform.position - body.position).magnitude < 9) near++;
            Vector3 at = body.position + Flat(-body.position).normalized * 3;
            for (; near < 4; near++) _game.Session.Director.Spawn("enemy_tidebound_dockhand", 14, MonsterRarity.Magic, new Position3(at.x + near * 0.9f - 1.5f, 0, at.z + near % 2));
            yield return Frames(3);
        }

        private IEnumerator Hold(Transform body, int frames)
        {
            for (int i = 0; i < Mathf.Max(3, frames); i++) { KeepAlive(); Aim(body); yield return null; }
        }

        private void Aim(Transform body, params Key[] keys)
        {
            EnemyView target = Nearest(body);
            Send(Vector3.zero, false, target != null ? target.transform.position : body.position + Vector3.right * 3);
            Press(keys);
        }

        private void KeepAlive()
        {
            var p = _game.Session.Player;
            p.Life.Fill();
            p.Will.Fill();
            if (p.Sanity.Current < 20) p.SanitySystem.Restore(20, 100);
        }
    }
}

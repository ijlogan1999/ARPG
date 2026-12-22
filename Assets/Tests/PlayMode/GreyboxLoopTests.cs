using System.Collections;
using System.Collections.Generic;
using System.IO;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.Items;
using DrownedStar.Game.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;

namespace DrownedStar.Tests
{
    /// <summary>
    /// Milestone A, played with a virtual keyboard and mouse only: move, dodge, get hit, use two Rites, kill AI-driven enemies,
    /// pick up a generated item and equip one. Nothing is granted or killed by the test itself.
    /// </summary>
    public sealed class GreyboxLoopTests : PlaySceneTest
    {
        [UnityTest, Timeout(600000)]
        public IEnumerator MoveDodgeCastKillLootEquip()
        {
            Assert.IsNotNull(_game.Session, "the session did not start");
            Transform body = _game.PlayerBody.transform;
            var used = new HashSet<string>();
            _game.Actions.Committed += a => used.Add(a.RiteId);
            Assert.Greater(_game.Enemies.Count, 8, "enemies spawned");

            // Move: W is up-screen, which is +X+Z with the camera at yaw 45.
            Vector3 before = body.position;
            for (int i = 0; i < 30; i++) { Send(Vector3.forward + Vector3.right, false); yield return null; }
            Vector3 moved = body.position - before;
            Assert.Greater(moved.x, 0.5f);
            Assert.Greater(moved.z, 0.5f);

            // Face the mouse.
            Send(Vector3.zero, false, body.position + Vector3.right * 5);
            yield return Frames(30);
            Assert.Less(Vector3.Angle(body.forward, Vector3.right), 10, "faces the cursor");

            // Dodge.
            before = body.position;
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.Space));
            yield return null;
            Assert.IsTrue(_game.Session.Player.Dodge.IsRolling, "Space starts a dodge");
            Send(Vector3.zero, false);
            yield return Frames(40);
            Assert.Greater(Vector3.Distance(before, body.position), 1.5f, "the dodge covers ground");

            // Dockhands lie dormant until the player is within 6 m, then chase and hurt a player who stands still.
            double unhurt = Health();
            float start = Time.time;
            while (Time.time - start < 60 && Health() >= unhurt)
            {
                EnemyView near = Nearest(body);
                Vector3 to = Flat(near.transform.position - body.position);
                Send(!near.Agent.Engaged && to.magnitude > 5 ? to : Vector3.zero, false, near.transform.position);
                yield return null;
            }
            Assert.Less(Health(), unhurt, "an enemy attack lands");
            yield return Capture("combat");

            // Fight everything until an item lies on the ground and both Rites were used.
            int deaths = 0;
            bool wasAlive = true;
            start = Time.time;
            while (Time.time - start < 240 && !(_game.GroundLoot.Count > 0 && _game.Session.Kills >= 3 && used.Count >= 2))
            {
                bool alive = _game.Session.Player.IsAlive;
                if (wasAlive && !alive) deaths++;
                wasAlive = alive;
                if (!alive && _game.Session.Player.CanRespawn) _game.Respawn();
                Fight(body);
                yield return null;
            }
            Debug.Log("[Greybox] t=" + (Time.time - start).ToString("0") + "s kills=" + _game.Session.Kills + " deaths=" + deaths + " rites=" + string.Join(",", used)
                + " drops=" + _game.GroundLoot.Count + " life=" + _game.Session.Player.Life.Current);
            Assert.GreaterOrEqual(used.Count, 2, "two different Rites were used");
            Assert.GreaterOrEqual(_game.Session.Kills, 3, "enemies were killed");
            Assert.Greater(_game.GroundLoot.Count, 0, "an item dropped");

            // Walk to the loot and pick it up with G.
            LootView loot = _game.GroundLoot[0];
            ItemInstance item = loot.Item;
            start = Time.time;
            while (Time.time - start < 60 && Flat(loot.transform.position - body.position).magnitude > 1.5f)
            {
                Send(Flat(loot.transform.position - body.position), false, loot.transform.position);
                yield return null;
            }
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.G));
            yield return Frames(2);
            Send(Vector3.zero, false);
            yield return null;
            Assert.IsNotNull(_game.Session.Items.Inventory.Find(item.InstanceId), "the item is in the inventory");

            // Inventory: click the weapon off and back on in the panel.
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.I));
            yield return null;
            Send(Vector3.zero, false);
            yield return Frames(3);
            Assert.IsTrue(_game.Screens.Find<InventoryScreen>() != null, "I opens the inventory");
            Equipment equipment = _game.Session.Items.Equipment;
            ItemInstance weapon = equipment.Get(EquipmentSlot.MainHand);
            Assert.IsNotNull(weapon, "the class starts with a weapon");
            yield return Capture("inventory");
            yield return Click(Root.Q("slot-MainHand"), MouseButton.Right);
            Assert.IsNull(equipment.Get(EquipmentSlot.MainHand), "clicking the equipped weapon takes it off");
            yield return Click(Root.Q("item-" + weapon.InstanceId), MouseButton.Right);
            Assert.AreSame(weapon, equipment.Get(EquipmentSlot.MainHand), "clicking it in the grid equips it");
        }

        /// <summary>Real W + D keys and left button held together: steps between shots (D187).</summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator HoldMoveAndFire_StepsBetweenShots()
        {
            Transform body = _game.PlayerBody.transform;
            var shots = new List<Vector3>();
            _game.Actions.Committed += a => shots.Add(body.position);
            for (int i = 0; i < 240; i++) { Send(Vector3.right, true, body.position + Vector3.right * 5); yield return null; }
            Send(Vector3.zero, false);
            Assert.GreaterOrEqual(shots.Count, 4, "keeps firing while move is held");
            for (int i = 1; i < shots.Count; i++) Assert.Greater(Flat(shots[i] - shots[i - 1]).magnitude, 0.5f, "step " + i);
        }

        // Keeps about 7 m from the nearest enemy, aims at it and alternates the two Rites.
        private void Fight(Transform body)
        {
            EnemyView target = Nearest(body);
            if (target == null) { Send(Vector3.zero, false); return; }
            Vector3 to = Flat(target.transform.position - body.position);
            Vector3 move = to.magnitude > 8 ? to : to.magnitude < 5 ? Flat(Vector3.zero - body.position).normalized * 0.5f - to.normalized : Vector3.zero;
            bool second = _game.Session.Skills.CooldownRemaining(1) <= 0 && Time.frameCount % 120 < 40;
            Send(move, to.magnitude < 10, target.transform.position, second);
        }

        // Ward absorbs damage before Life.
        private double Health() => _game.Session.Player.Ward.Current + _game.Session.Player.Life.Current;
    }
}

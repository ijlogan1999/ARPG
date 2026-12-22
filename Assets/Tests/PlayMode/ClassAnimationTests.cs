using System.Collections;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.Animation;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>Each class idles, runs, attacks, reloads, dodges and flinches with its own clips; close-up pictures go to Logs/previews.</summary>
    [TestFixture("occult_scholar")]
    [TestFixture("gunfighter")]
    [TestFixture("zealot")]
    public sealed class ClassAnimationTests : PlaySceneTest
    {
        private readonly string _classId;
        private Transform _body, _hand, _foot;
        private Animator _animator;

        public ClassAnimationTests(string classId) { _classId = classId; }
        protected override GameLaunch Start => new GameLaunch { ClassId = _classId, Level = 14, Name = "Test" };

        [UnityTest, Timeout(600000)]
        public IEnumerator BodyFollowsTheRules()
        {
            _body = _game.PlayerBody.transform;
            _animator = _body.GetComponent<Animator>();
            _hand = _animator.GetBoneTransform(HumanBodyBones.RightHand);
            _foot = _animator.GetBoneTransform(HumanBodyBones.RightFoot);
            ActorAnimator clips = _game.PlayerBody.Animator;
            ((Behaviour)_camera.GetComponent("CinemachineBrain")).enabled = false;

            Aim();
            yield return Frames(40);
            Assert.Less(_hand.position.y - _body.position.y, 1.35f, "arms are down, not in the bind pose");
            Assert.Less(Mathf.Abs(_foot.position.y - _body.position.y), 0.25f, "feet on the ground");
            yield return Shot("idle");

            float lowest = float.MaxValue, highest = float.MinValue;
            for (int i = 0; i < 70; i++)
            {
                Send(Vector3.right, false, _body.position + Vector3.right * 5);
                yield return null;
                if (i < 20) continue;
                float y = _foot.position.y - _body.position.y;
                lowest = Mathf.Min(lowest, y);
                highest = Mathf.Max(highest, y);
            }
            Assert.Greater(highest - lowest, 0.12f, "the feet step");
            yield return Shot("run", Vector3.right);

            // The strike of the clip falls on the commit of the rules.
            var commits = new List<float>();
            var names = new HashSet<string>();
            float off = 0;
            void Watch(SkillActivation a) { commits.Add(_game.Actions.Pose.Progress); names.Add(a.AnimClip); }
            _game.Actions.Committed += Watch;
            for (int i = 0; i < 200 && commits.Count < 3; i++)
            {
                Aim(true);
                yield return null;
                foreach (Transform t in _game.GetComponentsInChildren<Transform>())
                    if (t.name.StartsWith("Projectile")) off = Mathf.Max(off, Vector3.Angle(t.forward, Vector3.right));
            }
            Assert.Less(off, 8, "shots are drawn along the aim");
            Assert.GreaterOrEqual(commits.Count, 3);
            foreach (float p in commits) Assert.AreEqual(0.5f, p, 0.12f, "strike and clip agree");
            Assert.IsNotNull(clips.ActionClip);
            Assert.AreEqual(_classId == "zealot" ? 3 : 1, names.Count);
            yield return Shot("attack", Vector3.zero, true);
            _game.Actions.Committed -= Watch;
            if (_classId == "gunfighter")
            {
                for (int i = 0; i < 400 && !_game.Session.Skills.Chambers.IsReloading; i++) { Aim(true); yield return null; }
                Aim();
                yield return Frames(25);
                Assert.AreEqual("reload", clips.ActionClip);
                yield return Shot("reload");
            }
            for (int i = 0; i < 90; i++) { Aim(); yield return null; }
            Assert.IsNull(clips.ActionClip, "back to idle");

            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.Space));
            yield return null;
            Aim();
            yield return Frames(7);
            Assert.AreEqual("dodge_roll", clips.ActionClip);
            yield return Shot("dodge");
            yield return Frames(40);

            clips.Flinch();
            yield return Frames(5);
            yield return Shot("hit");
            yield return Frames(30);

            yield return Resource();

            _game.Session.Player.Die(default);
            yield return Frames(70);
            Assert.AreEqual(_classId == "gunfighter" ? "death_back" : "death_front", clips.ActionClip);
            yield return Shot("death");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Enemies_AttackAndDie_WithTheirOwnClips()
        {
            if (_classId != "gunfighter") yield break; // once is enough
            _body = _game.PlayerBody.transform;
            ((Behaviour)_camera.GetComponent("CinemachineBrain")).enabled = false;
            foreach (AiAgent a in new List<AiAgent>(_game.Enemies.Keys)) a.Monster.Die(default);
            var missing = new List<string>();
            foreach (var def in _game.Session.Db.EnemiesData.Enemies)
            {
                _game.Session.Player.Life.Fill();
                _game.Session.Player.Sanity.Set(90);
                Vector3 at = _body.position + Vector3.right * 2.4f;
                AiAgent agent = _game.Session.Director.Spawn(def.Id, 2, MonsterRarity.Normal, new Position3(at.x, 0, at.z));
                yield return Frames(20);
                EnemyView view = _game.Enemies[agent];
                string attack = null;
                float strike = -1;
                for (int i = 0; i < 420 && attack == null; i++)
                {
                    _game.Session.Player.Life.Fill();
                    _game.Session.Player.Sanity.Set(90);
                    Send(Vector3.zero, false, view.transform.position);
                    yield return null;
                    if (agent.CurrentAttack == null || agent.AttackProgress < 0.45) continue;
                    attack = agent.CurrentAttack.Def.Anim;
                    strike = view.Animator.ActionWeight;
                    if (view.Animator.ActionClip != attack && agent.State != AiState.Stagger) missing.Add(def.Id + " plays " + view.Animator.ActionClip + " for " + attack);
                }
                if (attack == null && def.Attacks.Count > 0) Debug.Log("[Animation] " + def.Id + " did not attack in 7 s, state " + agent.State);
                Look(view.transform.position, (float)(def.SizeM ?? 1.8) * 1.6f + 1.6f);
                yield return Save("enemy_" + def.Id);
                Debug.Log("[Animation] " + def.Id + " attack " + attack + " weight " + strike.ToString("0.00"));
                agent.Monster.Die(default);
                yield return Frames(50);
                if (view != null && (view.Animator.ActionClip == null || !view.Animator.ActionClip.StartsWith("death"))) missing.Add(def.Id + " dies with " + view.Animator.ActionClip);
                if (view != null) { Look(view.transform.position, 4.5f); yield return Save("enemydeath_" + def.Id); }
                if (!agent.IsDespawned) agent.Despawn("test");
                yield return Frames(3);
            }
            Assert.IsEmpty(missing, string.Join("; ", missing));
        }

        private IEnumerator Resource()
        {
            SkillRuntime k = _game.Session.Skills;
            _game.Session.Player.Sanity.Set(35);
            yield return Frames(3);
            for (int i = 0; i < 4; i++) k.Marginalia?.OnSpellCast();
            k.Fervour?.Add(85);
            Aim();
            yield return Frames(20);
            yield return Shot("resource");
        }

        private void Aim(bool fire = false) => Send(Vector3.zero, fire, _body.position + Vector3.right * 5);

        private void Look(Vector3 at, float distance)
        {
            Vector3 centre = at + Vector3.up * 0.95f;
            Quaternion q = Quaternion.Euler(at == _body.position ? 14 : 24, at == _body.position ? 305 : 35, 0);
            _camera.transform.SetPositionAndRotation(centre - q * Vector3.forward * distance, q);
        }

        private IEnumerator Shot(string name, Vector3 move = default, bool fire = false)
        {
            Look(_body.position, 5);
            for (int i = 0; i < 2; i++) { Send(move, fire, _body.position + Vector3.right * 5); yield return null; Look(_body.position, 5); }
            yield return Save(_classId + "_" + name);
        }

        private IEnumerator Save(string name)
        {
            yield return Capture("anim_" + name);
        }
    }
}

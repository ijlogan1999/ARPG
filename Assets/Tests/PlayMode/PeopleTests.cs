#if UNITY_EDITOR
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.Animation;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>Every new person beside the hero in the town, standing and walking with the clips all bodies share.</summary>
    public sealed class PeopleTests : PlaySceneTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z00_marrow_harbor");
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", FixedSeed = true };

        /// <summary>The attacks this enemy has in the data, drawn back and at the hit, then both ways it can fall.</summary>
        private (string, float)[] Moves(string prefab)
        {
            if (!prefab.StartsWith("enemy_")) return new (string, float)[0];
            string id = prefab.EndsWith("_p2") || prefab.EndsWith("_p3") ? prefab.Substring(0, prefab.Length - 3) : prefab;
            EnemyDef enemy = _game.Session.Db.Enemies.Get(id);
            var clips = (enemy.Attacks ?? new List<EnemyAttackDef>()).Select(a => a.Anim).Where(c => !string.IsNullOrEmpty(c)).DefaultIfEmpty("enemy_lunge").Distinct().Take(4);
            return clips.SelectMany(c => new[] { (c, 0.38f), (c, 0.55f) }).Concat(new[] { (ClipLibrary.Death(prefab, 0), 1f), (ClipLibrary.Death(prefab, 1), 1f) }).ToArray();
        }

        [UnityTest, Timeout(1200000)]
        public IEnumerator PeopleStandAndWalk()
        {
            var views = AssetDatabase.LoadAssetAtPath<ViewCatalog>("Assets/Settings/ViewCatalog.asset");
            Transform hero = _game.PlayerBody.transform;
            var brain = (Behaviour)_camera.GetComponent("CinemachineBrain");
            foreach (var ui in Object.FindObjectsByType<UnityEngine.UIElements.UIDocument>(FindObjectsSortMode.None)) ui.rootVisualElement.style.display = UnityEngine.UIElements.DisplayStyle.None; // nothing in front of the feet and the dead
            foreach (string path in AssetDatabase.FindAssets("t:Prefab", new[] { System.Environment.GetEnvironmentVariable("PEOPLE_FOLDER") ?? "Assets/Prefabs/People" }).Select(AssetDatabase.GUIDToAssetPath).Where(p => p.Contains(System.Environment.GetEnvironmentVariable("PEOPLE_ONLY") ?? "")))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Vector3 at = hero.position + hero.right * 1.3f;
                GameObject body = Object.Instantiate(prefab, at, hero.rotation);
                Animator a = body.GetComponent<Animator>();
                float rest = a.GetBoneTransform(HumanBodyBones.LeftFoot).position.y - at.y; // how high this shoe holds the ankle when it is flat on the ground
                foreach (string set in prefab.name is "enemy_boss_tide_bishop" or "enemy_boss_tide_bishop_p2" or "enemy_boss_tide_bishop_p3" or "enemy_congregation_gunman" or "enemy_hearer" or "enemy_named_nell_greeley" or "enemy_unseen_usher" or "enemy_elite_lantern_deacon" ? new[] { ClipLibrary.Shared } : prefab.name.StartsWith("enemy_") ? new[] { ClipLibrary.Drowned } : prefab.name.StartsWith("npc_") ? new[] { ClipLibrary.PeopleSet(prefab.name) } : new[] { "people_1", "people_2", "people_3", prefab.name })
                using (var clips = new ActorAnimator(a, views.Clips, new[] { set }.Concat(ClipLibrary.EnemySets(prefab.name, "")).OrderBy(s => ClipLibrary.Holds.Contains(s) ? 0 : 1).Distinct().ToArray()))
                {
                    a.cullingMode = AnimatorCullingMode.AlwaysAnimate; // the camera only renders for the pictures here
                    foreach ((string gait, float speed) in !prefab.name.StartsWith("npc_") && (set is "people_2" or "people_3") ? new[] { ("stand", 0f) } : new[] { ("stand", 0f), ("walk", 1.4f) })
                    {
                        for (int i = 0; i < 80; i++) { clips.Tick(Vector3.forward * speed, default, Time.deltaTime, false); yield return null; }
                        float foot = Mathf.Min(a.GetBoneTransform(HumanBodyBones.LeftFoot).position.y, a.GetBoneTransform(HumanBodyBones.RightFoot).position.y) - at.y;
                        foreach (string side in new[] { "Left", "Right" })
                        {
                            Vector3 P(string bone) => body.transform.InverseTransformPoint(a.GetBoneTransform((HumanBodyBones)System.Enum.Parse(typeof(HumanBodyBones), side + bone)).position);
                            Debug.Log("[Legs] " + prefab.name + " " + set + " " + gait + " " + side + " hip " + P("UpperLeg").ToString("F3") + " knee " + P("LowerLeg").ToString("F3") + " ankle " + P("Foot").ToString("F3") + " bend " + Vector3.Angle(P("LowerLeg") - P("UpperLeg"), P("Foot") - P("LowerLeg")).ToString("F1") + " scale " + a.humanScale.ToString("F3"));
                        }
                        Vector2 arms = HeroInGameTests.Lift(a);
                        Debug.Log("[People] " + prefab.name + " " + gait + ": lower ankle " + foot.ToString("F3") + " m above the ground, arms " + arms);
                        if (speed == 0)
                        {
                            Assert.That(foot, Is.InRange(0.6f * rest, 1.08f * rest), prefab.name + " stands on the ground");
                            if (set != prefab.name && set is not ("people_2" or "people_4" or "people_6" or "people_7" or "people_8" or "people_9")) Assert.Less(Mathf.Max(arms.x, arms.y), 60, prefab.name + " lets the arms hang"); // a fighter's own stance has the fists up
                            yield return Capture("people_" + prefab.name + "_game");
                        }
                        brain.enabled = false;
                        float tall = Mathf.Max(1, (a.GetBoneTransform(HumanBodyBones.Head).position.y - at.y) / 1.75f); // step back for giants
                        Vector3 middle = (hero.position + at) / 2 + Vector3.up * 0.95f * tall;
                        _camera.transform.position = middle + hero.forward * 4.6f * tall + hero.right * 1.6f + Vector3.up * 0.5f;
                        _camera.transform.LookAt(middle);
                        for (int i = 0; i < 4; i++) { clips.Tick(Vector3.forward * speed, default, Time.deltaTime, false); yield return null; }
                        yield return Capture("people_" + prefab.name + "_" + gait + (prefab.name.StartsWith("npc_") ? "_1" : set.StartsWith("people_") ? set.Substring(6) : set == prefab.name ? "_own" : ""));
                        brain.enabled = true;
                    }
                    int key = 0;
                    foreach ((string clip, float until) in Moves(prefab.name))
                    {
                        key++;
                        brain.enabled = false;
                        for (int i = 0; i <= 50; i++)
                        {
                            clips.Tick(Vector3.zero, new ActionPose { Clip = clip, Key = key, Progress = until * i / 50 }, Time.deltaTime, false);
                            EnemyView.Settle(body, clip.StartsWith("death") ? until * i / 50 : 0, clip);
                            yield return null;
                        }
                        Assert.AreEqual(clip, clips.ActionClip);
                        yield return Capture("people_" + prefab.name + "_act" + key + "_" + clip);
                        brain.enabled = true;
                    }
                }
                Object.Destroy(body);
                yield return Frames(3);
            }
        }
    }
}
#endif

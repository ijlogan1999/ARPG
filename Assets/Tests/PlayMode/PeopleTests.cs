#if UNITY_EDITOR
using System.Collections;
using System.Linq;
using DrownedStar.Game;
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

        [UnityTest, Timeout(1200000)]
        public IEnumerator PeopleStandAndWalk()
        {
            var views = AssetDatabase.LoadAssetAtPath<ViewCatalog>("Assets/Settings/ViewCatalog.asset");
            Transform hero = _game.PlayerBody.transform;
            var brain = (Behaviour)_camera.GetComponent("CinemachineBrain");
            foreach (string path in AssetDatabase.FindAssets("t:Prefab", new[] { System.Environment.GetEnvironmentVariable("PEOPLE_FOLDER") ?? "Assets/Prefabs/People" }).Select(AssetDatabase.GUIDToAssetPath).Where(p => p.Contains(System.Environment.GetEnvironmentVariable("PEOPLE_ONLY") ?? "")))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Vector3 at = hero.position + hero.right * 1.3f;
                GameObject body = Object.Instantiate(prefab, at, hero.rotation);
                Animator a = body.GetComponent<Animator>();
                using (var clips = new ActorAnimator(a, views.Clips, prefab.name.StartsWith("enemy_") ? ClipLibrary.Drowned : ClipLibrary.Shared, ClipLibrary.Shared))
                {
                    a.cullingMode = AnimatorCullingMode.AlwaysAnimate; // the camera only renders for the pictures here
                    foreach ((string gait, float speed) in new[] { ("stand", 0f), ("walk", 1.4f) })
                    {
                        for (int i = 0; i < 80; i++) { clips.Tick(Vector3.forward * speed, default, Time.deltaTime, false); yield return null; }
                        float foot = Mathf.Min(a.GetBoneTransform(HumanBodyBones.LeftFoot).position.y, a.GetBoneTransform(HumanBodyBones.RightFoot).position.y) - at.y;
                        Vector2 arms = HeroInGameTests.Lift(a);
                        Debug.Log("[People] " + prefab.name + " " + gait + ": lower ankle " + foot.ToString("F3") + " m above the ground, arms " + arms);
                        if (speed == 0)
                        {
                            Assert.That(foot, Is.InRange(0.0f, 0.18f), prefab.name + " stands on the ground");
                            Assert.Less(Mathf.Max(arms.x, arms.y), 45, prefab.name + " lets the arms hang");
                            yield return Capture("people_" + prefab.name + "_game");
                        }
                        brain.enabled = false;
                        Vector3 middle = (hero.position + at) / 2 + Vector3.up * 0.95f;
                        _camera.transform.position = middle + hero.forward * 4.6f + hero.right * 1.6f + Vector3.up * 0.5f;
                        _camera.transform.LookAt(middle);
                        for (int i = 0; i < 4; i++) { clips.Tick(Vector3.forward * speed, default, Time.deltaTime, false); yield return null; }
                        yield return Capture("people_" + prefab.name + "_" + gait);
                        brain.enabled = true;
                    }
                    int key = 0;
                    foreach ((string clip, float until) in prefab.name.StartsWith("enemy_") ? new[] { ("enemy_swing", 0.35f), ("enemy_swing", 0.6f), ("enemy_lunge", 0.5f), ("death_back", 1f) } : new (string, float)[0])
                    {
                        key++;
                        brain.enabled = false;
                        for (int i = 0; i <= 50; i++)
                        {
                            clips.Tick(Vector3.zero, new ActionPose { Clip = clip, Key = key, Progress = until * i / 50 }, Time.deltaTime, false);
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

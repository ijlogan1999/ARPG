using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>Drives every class through moving, turning and casting and measures the arms, frame by frame.</summary>
    public abstract class LocomotionTests : PlaySceneTest
    {
        private const float MaxSpeed = 1500, MaxJolt = 900; // degrees per second, and change of that from one frame to the next
        private static readonly HumanBodyBones[] Arms =
        {
            HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftLowerArm, HumanBodyBones.LeftHand, HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand,
        };

        protected abstract string ClassId { get; }
        protected override GameLaunch Start => new GameLaunch { ClassId = ClassId, Name = "Test", Level = 2, FixedSeed = true };

        private Transform _chest;
        private Transform[] _bones;
        private readonly Quaternion[] _last = new Quaternion[6];
        private readonly Vector3[] _spin = new Vector3[6];
        private readonly List<string> _bad = new List<string>();
        private bool _fresh;
        private Texture2D _strip;
        private int _tile;

        [UnityTest, Timeout(600000)]
        public IEnumerator ArmsStayCalmWhileMoving()
        {
            foreach (var a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            var animator = _game.PlayerBody.GetComponent<Animator>();
            _chest = animator.GetBoneTransform(HumanBodyBones.UpperChest) ?? animator.GetBoneTransform(HumanBodyBones.Chest);
            _bones = Arms.Select(animator.GetBoneTransform).ToArray();
            foreach (MonoBehaviour b in _camera.GetComponents<MonoBehaviour>()) if (b.GetType().Name.Contains("Rig") || b.GetType().Name.Contains("Brain")) b.enabled = false;
            Vector3 home = _game.PlayerBody.transform.position;
            Vector3 north = new Vector3(1, 0, 1).normalized;
            foreach (int turn in new[] { 0, 45, 90, 135, 180, 225, 270, 315 })
            {
                _game.PlayerBody.Warp(home);
                yield return Phase("stand", Vector3.zero, north, 25, false, false);
                yield return Phase("move" + turn, Quaternion.Euler(0, turn, 0) * north, north, 60, false, turn % 90 == 0);
                yield return Phase("stop" + turn, Vector3.zero, north, 20, false, false);
            }
            _game.PlayerBody.Warp(home);
            for (int i = 0; i < 8; i++) yield return Phase("turning", north, Quaternion.Euler(0, i * 135, 0) * north, 14, false, i == 1 || i == 2);
            _game.PlayerBody.Warp(home);
            for (int i = 0; i < 4; i++) yield return Phase("casting" + i * 90, Quaternion.Euler(0, i * 90, 0) * north, north, 70, true, false);
            Assert.IsEmpty(_bad, string.Join("\n", _bad.Take(20)));
        }

        private IEnumerator Phase(string name, Vector3 move, Vector3 face, int frames, bool cast, bool pictures)
        {
            var speed = new float[6];
            var jolt = new float[6];
            _fresh = true;
            for (int f = 0; f < frames; f++)
            {
                Transform body = _game.PlayerBody.transform;
                Send(move, cast, body.position + face * 6);
                if (pictures && f == 24) StartStrip();
                yield return null;
                for (int i = 0; i < 6; i++)
                {
                    Quaternion q = Quaternion.Inverse(_chest.rotation) * _bones[i].rotation;
                    if (i % 3 != 0) q = Quaternion.Inverse(_bones[i - 1].rotation) * _bones[i].rotation;
                    (q * Quaternion.Inverse(_last[i])).ToAngleAxis(out float angle, out Vector3 axis);
                    if (angle > 180) angle -= 360;
                    Vector3 spin = axis * (angle / Step);
                    if (!_fresh)
                    {
                        speed[i] = Mathf.Max(speed[i], spin.magnitude);
                        if (f > 1) jolt[i] = Mathf.Max(jolt[i], (spin - _spin[i]).magnitude);
                    }
                    _last[i] = q;
                    _spin[i] = spin;
                }
                _fresh = false;
                if (pictures && f >= 24 && _tile < 12) Shoot(body, face);
            }
            if (pictures) EndStrip(name);
            Debug.Log("[Arms] " + ClassId + " " + name + " speed=" + string.Join(",", speed.Select(s => s.ToString("0"))) + " jolt=" + string.Join(",", jolt.Select(s => s.ToString("0")))
                + " clip=" + _game.PlayerBody.Animator.ActionClip);
            if (cast || name == "turning") yield break; // a strike may be fast
            for (int i = 0; i < 6; i++) if (speed[i] > MaxSpeed || jolt[i] > MaxJolt) _bad.Add(name + " " + Arms[i] + " speed " + speed[i].ToString("0") + " jolt " + jolt[i].ToString("0"));
        }

        private const int W = 300, H = 380;
        private RenderTexture _small;

        private void StartStrip()
        {
            _small = _small != null ? _small : new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            _strip = new Texture2D(W * 6, H * 2, TextureFormat.RGB24, false);
            _tile = 0;
        }

        // The picture is of the frame before; that does not matter here.
        private void Shoot(Transform body, Vector3 face)
        {
            Vector3 eye = body.position + Quaternion.Euler(0, 35, 0) * face * 3.2f + Vector3.up * 1.7f;
            _camera.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(body.position + Vector3.up * 1.0f - eye));
            _camera.fieldOfView = 38;
            _camera.targetTexture = _small;
            _camera.Render();
            RenderTexture.active = _small;
            _strip.ReadPixels(new Rect(0, 0, W, H), _tile % 6 * W, (1 - _tile / 6) * H);
            RenderTexture.active = null;
            _tile++;
        }

        private void EndStrip(string name)
        {
            _camera.targetTexture = null;
            _camera.ResetProjectionMatrix();
            Directory.CreateDirectory("Logs/previews");
            File.WriteAllBytes("Logs/previews/arms_" + ClassId + "_" + name + ".png", _strip.EncodeToPNG());
        }
    }

    public sealed class ScholarLocomotionTests : LocomotionTests { protected override string ClassId => "occult_scholar"; }
    public sealed class GunfighterLocomotionTests : LocomotionTests { protected override string ClassId => "gunfighter"; }
    public sealed class ZealotLocomotionTests : LocomotionTests { protected override string ClassId => "zealot"; }
}

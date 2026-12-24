using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using DrownedStar.Game.HeroStage;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>
    /// Compares the clips as Unity plays them with the places of the joints that export_clips.py wrote down (hero/work/stage/check).
    /// Unity -batchmode ... -executeMethod DrownedStar.Editor.HeroStage.HeroCheck.Clips -quit
    /// </summary>
    public static class HeroCheck
    {
        [Serializable] private sealed class Moment { public float time; public float[] points; }
        [Serializable] private sealed class Reference { public string clip; public string[] bones; public float[] lengths; public Moment[] moments; }

        /// <summary>Imports model and clips again, then checks them.</summary>
        public static void ImportAndClips() { HeroStageBuild.Import(); Clips(); }

        /// <summary>Prints for each clip how far joints and bone ends are off, and the worst bones.</summary>
        [MenuItem("Drowned Star/Hero Stage/Check clips")]
        public static void Clips()
        {
            string folder = Path.GetFullPath(Path.Combine(Application.dataPath, "../hero/work/stage/check"));
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(HeroStageBuild.Model);
            HeroClips info = HeroClips.Read(File.ReadAllText(HeroStageBuild.ClipsJson));
            GameObject g = Object.Instantiate(model);
            try
            {
                Animator body = g.GetComponent<Animator>();
                var by = new Dictionary<string, Transform>();
                foreach (Transform t in g.GetComponentsInChildren<Transform>()) by.TryAdd(t.name, t);
                HeroClipSlot[] slots = info.clips.Select(c => new HeroClipSlot { id = c.id, clip = HeroImport.ClipOf(HeroStageBuild.Hero + "/Anim_" + c.id + ".fbx") }).ToArray();
                using var play = new HeroAnimator(body, slots, info);
                foreach (HeroClip c in info.clips)
                {
                    string f = folder + "/" + c.id + ".json";
                    if (!File.Exists(f)) { Debug.LogWarning("[HeroStage] no reference for " + c.id); continue; }
                    Reference r = JsonUtility.FromJson<Reference>(File.ReadAllText(f));
                    var worst = new Dictionary<string, float>();
                    float sum = 0; int n = 0;
                    foreach (Moment m in r.moments)
                    {
                        play.Pose(c.id, m.time);
                        for (int b = 0; b < r.bones.Length; b++)
                        {
                            if (r.bones[b] == "Root" || r.bones[b].EndsWith("_Twist") || !by.TryGetValue(r.bones[b], out Transform t)) continue;
                            Vector3 head = At(m.points, b * 6), tip = At(m.points, b * 6 + 3);
                            float off = Mathf.Max(Vector3.Distance(t.position, head), Vector3.Distance(t.position + t.up * r.lengths[b], tip));
                            worst[r.bones[b]] = Mathf.Max(worst.GetValueOrDefault(r.bones[b]), off);
                            sum += off; n++;
                        }
                    }
                    var line = new StringBuilder("[HeroStage] check " + c.id + ": mean " + (1000 * sum / n).ToString("0.0") + " mm; worst");
                    foreach (KeyValuePair<string, float> w in worst.OrderByDescending(w => w.Value).Take(7)) line.Append(' ').Append(w.Key).Append(' ').Append((1000 * w.Value).ToString("0")).Append(',');
                    Debug.Log(line.ToString().TrimEnd(','));
                }
                // the frame of a capsule: a point beside a bone must come out beside it here as well
                Transform hip = by["Hips"], leg = by["LeftUpperLeg"];
                Debug.Log("[HeroStage] left leg in the space of the hips: " + leg.localPosition.ToString("F4") + " of " + hip.name);
            }
            finally { Object.DestroyImmediate(g); }
        }

        private static Vector3 At(float[] p, int i) => new(p[i], p[i + 1], p[i + 2]);
    }
}

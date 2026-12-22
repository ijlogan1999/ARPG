using System.Collections.Generic;
using System.Linq;
using DrownedStar.Game.Animation;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace DrownedStar.Tests
{
    /// <summary>
    /// Arms of every humanoid clip must stay inside what the rig can do. A bone rolled by 180 degrees looks right in Blender,
    /// but Unity flips between +180 and -180 and throws the arm around whenever clips blend.
    /// </summary>
    public sealed class HumanoidClipTests
    {
        private const float MaxTwist = 1.6f, MaxStep = 1.2f; // muscle units; 1 is the limit of a relaxed joint, 2 is upside down
        private const int Samples = 40;

        [Test]
        public void ArmsNeverRollOver()
        {
            var library = AssetDatabase.LoadAssetAtPath<ClipLibrary>("Assets/Settings/ClipLibrary.asset");
            var bad = new List<string>();
            int humans = 0;
            foreach (ClipLibrary.Entry e in library.Entries)
            {
                if (!e.clip.isHumanMotion) continue;
                humans++;
                foreach (EditorCurveBinding b in AnimationUtility.GetCurveBindings(e.clip))
                {
                    if (!(b.propertyName.Contains(" Arm ") || b.propertyName.Contains(" Forearm "))) continue;
                    AnimationCurve curve = AnimationUtility.GetEditorCurve(e.clip, b);
                    float worst = 0, step = 0, last = curve.Evaluate(0);
                    for (int i = 0; i <= Samples; i++)
                    {
                        float v = curve.Evaluate(e.clip.length * i / Samples);
                        worst = Mathf.Max(worst, Mathf.Abs(v));
                        step = Mathf.Max(step, Mathf.Abs(v - last));
                        last = v;
                    }
                    if (worst > MaxTwist || (step > MaxStep && b.propertyName.Contains("Twist"))) bad.Add(e.clip.name + " " + b.propertyName + " reaches " + worst.ToString("0.00") + ", jumps " + step.ToString("0.00"));
                }
            }
            Assert.Greater(humans, 40);
            Assert.IsEmpty(bad, bad.Count + " curves:\n" + string.Join("\n", bad.Take(60)));
        }
    }
}

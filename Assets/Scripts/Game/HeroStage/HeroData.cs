using System;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>hero.json: which mesh belongs to which item, what hangs, what it bumps into. All fields are described in tools/blender/hero/stage/README.md.</summary>
    [Serializable]
    public sealed class HeroFile
    {
        public string[] slots, @base, full;
        public HeroItem[] items;
        public HeroVariant[] variants;
        public HeroSpring[] springs;
        public HeroLink[] links, near; // sewn to each other; only beside each other, with cloth between them
        public HeroCapsule[] colliders;
        public HeroLamp[] lamps;
        public HeroEye[] eyes;
        public HeroRope[] ropes;
        public HeroBox[] boxes; // what hangs at her hip outside the cloth
        public HeroArm[] arms;  // which arm keeps off it
        public HeroLoose loose; // how the left arm hangs when there is nothing at that hip
        public HeroDrive[] drives; // what switches the corrective shapes on
        public float[] lods;

        /// <summary>Reads the file; missing lists come back empty.</summary>
        public static HeroFile Read(string json)
        {
            HeroFile f = JsonUtility.FromJson<HeroFile>(json);
            f.slots ??= Array.Empty<string>();
            f.@base ??= Array.Empty<string>();
            f.full ??= Array.Empty<string>();
            f.items ??= Array.Empty<HeroItem>();
            f.variants ??= Array.Empty<HeroVariant>();
            f.springs ??= Array.Empty<HeroSpring>();
            f.links ??= Array.Empty<HeroLink>();
            f.colliders ??= Array.Empty<HeroCapsule>();
            f.lamps ??= Array.Empty<HeroLamp>();
            f.eyes ??= Array.Empty<HeroEye>();
            f.ropes ??= Array.Empty<HeroRope>();
            if (f.lods == null || f.lods.Length == 0) f.lods = new[] { 0.25f, 0.10f, 0.04f, 0.01f };
            return f;
        }
    }

    /// <summary>A piece of gear: the zones it shows and the zones of the body or the plain clothes it hides.</summary>
    [Serializable] public sealed class HeroItem { public string id, slot, name; public string[] show, hide; }
    /// <summary>While item <c>with</c> is worn, <c>use</c> is shown instead of <c>zone</c>.</summary>
    [Serializable] public sealed class HeroVariant { public string zone, with, use; }
    /// <summary>A hanging chain of bones, from the one at the body to the last.</summary>
    [Serializable] public sealed class HeroSpring { public string zone; public string[] chain; public float stiffness, damping, gravity, radius, tip, hold, drag, shortRate; public float[] lead; public string shortZone; public float[] hinge, corners, most; public int[] cornerOf; public bool over; }
    /// <summary>What hangs at her hip as a box, outside the cloth: its inner side, edges and sample points in the space of its bone, how far it turns about its length.</summary>
    [Serializable] public sealed class HeroBox { public string zone, bone; public float[] at, side, back, up, rangeBack, rangeUp, points; public float turn, cloth, gap; }
    /// <summary>The outer side of such a box and the balls along forearm and hand that stay outside of it. All vectors in the space of their bones.</summary>
    [Serializable] public sealed class HeroArm { public string zone, bone, arm; public float[] side, away, back, up, rangeBack, rangeUp; public float far; public HeroBall[] balls; }
    /// <summary>The left arm while she does not wear <c>zone</c>: turns (x, y, z, w) away from the bind pose in Blender's axes, seen from the bone before; <c>bend</c> is the axis of the elbow, <c>swing</c> the share of the steps it takes.</summary>
    [Serializable] public sealed class HeroLoose { public string zone; public float[] upper, lower, hand, bend, turns; public string[] fingers; public float swing; }
    /// <summary>Corrective shapes that the direction of a bone, seen from its parent, switches on. ways: directions in the bind pose, in Blender's axes, the first without a shape; matrix: turns the angles to them into shares.</summary>
    [Serializable] public sealed class HeroDrive { public string parent, bone; public string[] shapes; public float[] ways, matrix; }
    /// <summary>A ball on a bone.</summary>
    [Serializable] public sealed class HeroBall { public string bone; public float[] at; public float r; }
    /// <summary>A chain that runs out of a ring at one end and is fixed to something at the other. <c>shown</c> metres hang out at rest, the bones before that lie behind the ring.</summary>
    [Serializable] public sealed class HeroRope { public string zone, from, to, hand; public string[] chain; public float shown; public float[] tail, palm; }
    /// <summary>Two chains sewn to one cloth: their joints of equal number keep about their distance.</summary>
    [Serializable] public sealed class HeroLink { public string a, b; public float strength; public int group; }
    /// <summary>A capsule in the space of a bone, as Blender sees that bone (y along it).</summary>
    [Serializable] public sealed class HeroCapsule { public string bone; public float[] a, b; public float r; public bool round; }

    /// <summary>A small light on a bone, on as long as its zone can be seen. Place as in <see cref="HeroCapsule"/>.</summary>
    [Serializable] public sealed class HeroLamp { public string zone, bone, color; public float[] at; public float lumen, range; }

    /// <summary>Middle of an eyeball in the space of its bone. The eye turns about this point, wherever the bone sits.</summary>
    [Serializable] public sealed class HeroEye { public string bone; public float[] centre, gaze; }

    /// <summary>clips.json, written by export_clips.py.</summary>
    [Serializable]
    public sealed class HeroClips
    {
        public HeroClip[] clips;

        /// <summary>Reads the file.</summary>
        public static HeroClips Read(string json) => JsonUtility.FromJson<HeroClips>(json);

        /// <summary>The entry of a clip, or null.</summary>
        public HeroClip Find(string id) => Array.Find(clips ?? Array.Empty<HeroClip>(), c => c.id == id);
    }

    /// <summary>One clip: how far it travels, where its feet touch and when something happens in it.</summary>
    [Serializable]
    public sealed class HeroClip
    {
        public string id;
        public bool loop;
        public float fps, seconds, speed;
        public float[] forward, side;
        public int[] left, right;
        public HeroEvent[] events;
        public HeroProp[] props;

        /// <summary>Travel in metres at a time (x to her right, y forward).</summary>
        public Vector2 Travel(float time) => new(At(side, time * fps), At(forward, time * fps));

        /// <summary>Time of an event in seconds, or -1.</summary>
        public float Event(string name)
        {
            HeroEvent e = events == null ? null : Array.Find(events, q => q.name == name);
            return e == null ? -1 : e.time;
        }

        /// <summary>Where in the loop (0..1) the left heel comes down; both gaits are played from there, so that they blend.</summary>
        public float LeftDown()
        {
            if (left == null || left.Length < 2) return 0;
            for (int i = 0; i < left.Length; i++)
                if (left[i] == 1 && left[(i + left.Length - 1) % left.Length] == 0) return (float)i / left.Length;
            return 0;
        }

        /// <summary>0..1: how much each foot bears at a time: left, right.</summary>
        public Vector2 Down(float time) => new(Mark(left, time * fps, loop), Mark(right, time * fps, loop));

        private static float Mark(int[] v, float f, bool loop)
        {
            if (v == null || v.Length == 0) return 1;
            int n = v.Length, i = Mathf.FloorToInt(f), j = i + 1;
            float t = f - i;
            i = loop ? (i % n + n) % n : Mathf.Clamp(i, 0, n - 1);
            j = loop ? (j % n + n) % n : Mathf.Clamp(j, 0, n - 1);
            return Mathf.Lerp(v[i], v[j], t);
        }

        private static float At(float[] v, float f)
        {
            if (v == null || v.Length == 0) return 0;
            f = Mathf.Clamp(f, 0, v.Length - 1);
            int i = Mathf.Min((int)f, v.Length - 1), j = Mathf.Min(i + 1, v.Length - 1);
            return Mathf.Lerp(v[i], v[j], f - i);
        }
    }

    /// <summary>A thing the clip moves itself: place (3) and rotation (4) of its bone for each frame, relative to the hero.</summary>
    [Serializable]
    public sealed class HeroProp
    {
        public string bone;
        public float[] track;

        /// <summary>Place and rotation at a frame.</summary>
        public void At(float frame, out Vector3 place, out Quaternion turn)
        {
            int n = track.Length / 7, i = Mathf.Clamp((int)frame, 0, n - 1), j = Mathf.Min(i + 1, n - 1);
            float f = Mathf.Clamp01(frame - i);
            place = Vector3.Lerp(new Vector3(track[i * 7], track[i * 7 + 1], track[i * 7 + 2]), new Vector3(track[j * 7], track[j * 7 + 1], track[j * 7 + 2]), f);
            turn = Quaternion.Slerp(new Quaternion(track[i * 7 + 3], track[i * 7 + 4], track[i * 7 + 5], track[i * 7 + 6]), new Quaternion(track[j * 7 + 3], track[j * 7 + 4], track[j * 7 + 5], track[j * 7 + 6]), f);
        }
    }

    /// <summary>Something that happens in a clip.</summary>
    [Serializable] public sealed class HeroEvent { public string name; public float time; }
}

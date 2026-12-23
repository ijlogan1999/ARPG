using System;
using System.Collections.Generic;
using DrownedStar.Core.Session;
using DrownedStar.Game.Animation;
using DrownedStar.Game.Audio;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering.HighDefinition;
using Object = UnityEngine.Object;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// The Tide Marsh as it is seen: the water that rises over the mud, and the sleepwalkers with their lanterns. What they do
    /// is decided in Core. A zone without a tide and without sleepwalkers has none of it.
    /// </summary>
    public sealed class MarshView : IDisposable
    {
        private const float Low = -0.37f, High = -0.03f, SinkSeconds = 3, Unseen = 20;

        private sealed class Body
        {
            public Sleepwalker Who;
            public GameObject Object;
            public ActorAnimator Animator;
            public Light Lantern;
            public float Glow, Sunk;
            public Interactable Talk;
        }

        private readonly GameSession _session;
        private readonly ViewCatalog _views;
        private readonly ZoneRuntime _zone;
        private readonly Particles _particles;
        private readonly Transform _parent;
        private readonly Action<string> _say;
        private readonly List<ArenaPoint> _tide;
        private readonly List<Body> _bodies = new List<Body>();
        private bool _made, _told;

        /// <summary>Finds the water of the zone. The people come with the first tick, when the session knows who is still out there.</summary>
        public MarshView(GameSession session, ViewCatalog views, ZoneRuntime zone, Particles particles, Transform parent, Action<string> say)
        {
            _session = session;
            _views = views;
            _zone = zone;
            _particles = particles;
            _parent = parent;
            _say = say;
            _tide = new List<ArenaPoint>(zone.Parts("tide"));
        }

        /// <summary>Follows the session. Call after its systems were ticked.</summary>
        public void Tick(float dt, SoundPlayer sound)
        {
            foreach (ArenaPoint p in _tide)
            {
                Vector3 at = p.transform.position;
                p.transform.position = new Vector3(at.x, Mathf.Lerp(Low, High, Mathf.SmoothStep(0, 1, (float)_session.TideShare)), at.z);
            }
            if (!_made)
            {
                _made = true;
                foreach (Sleepwalker w in _session.Sleepwalkers) Make(w);
            }
            for (int i = _bodies.Count - 1; i >= 0; i--)
            {
                if (Follow(_bodies[i], dt, sound)) continue;
                Remove(_bodies[i]);
                _bodies.RemoveAt(i);
            }
        }

        private void Make(Sleepwalker w)
        {
            GameObject prefab = _views.NpcPrefab(w.Data.Npc);
            if (prefab == null) return;
            var b = new Body { Who = w };
            if (w.Data.Guide == true)
            {
                // Until the conversation is over the one to talk to stands there; without him he is not here at all.
                b.Talk = _zone.Interactables.Find(i => i.Kind == InteractKind.Npc && i.Id == w.Data.Npc);
                if (b.Talk == null) return;
            }
            b.Object = Object.Instantiate(prefab, Ground(w.Position.ToUnity()), Quaternion.LookRotation(w.Facing.ToUnity()), _parent);
            b.Object.name = "Sleepwalker " + w.Data.Npc;
            b.Animator = new ActorAnimator(b.Object.GetComponent<Animator>(), _views.Clips, ClipLibrary.Shared);
            foreach (Collider c in b.Object.GetComponentsInChildren<Collider>()) Object.Destroy(c); // nobody bumps into a sleepwalker
            b.Lantern = Lantern(b.Object.transform);
            b.Glow = b.Lantern.intensity;
            b.Object.SetActive(b.Talk == null);
            if (b.Talk != null) Lantern(b.Talk.transform);
            _bodies.Add(b);
        }

        private Light Lantern(Transform of)
        {
            var hand = new Vector3(0.36f, 0.62f, 0.22f);
            GameObject prefab = _views.PropPrefab("set_lantern");
            if (prefab != null)
            {
                GameObject go = Object.Instantiate(prefab, of);
                go.transform.localPosition = hand;
                foreach (Collider c in go.GetComponentsInChildren<Collider>()) Object.Destroy(c);
            }
            var l = new GameObject("Lantern light").AddComponent<Light>();
            l.transform.SetParent(of, false);
            l.transform.localPosition = hand + new Vector3(0.2f, 0.7f, 0.8f); // far enough from the coat not to burn it out
            l.type = LightType.Point;
            l.gameObject.AddComponent<HDAdditionalLightData>();
            l.useColorTemperature = true;
            l.colorTemperature = 1900;
            l.intensity = 3600 / (4 * Mathf.PI);
            l.range = 11;
            return l;
        }

        // False when there is nothing left to show.
        private bool Follow(Body b, float dt, SoundPlayer sound)
        {
            Sleepwalker w = b.Who;
            if (b.Talk != null && w.State == SleepwalkerState.Guiding)
            {
                b.Talk.Idle = true;
                b.Talk.gameObject.SetActive(false);
                b.Talk = null;
                b.Object.SetActive(true);
            }
            if (b.Talk != null) return true;
            if (!_told && w.State == SleepwalkerState.Walking)
            {
                _told = true;
                _say("Someone is walking into the sea. Reach them to wake them.");
            }
            Transform t = b.Object.transform;
            Vector3 at = Ground(w.Position.ToUnity());
            if (w.State == SleepwalkerState.Lost)
            {
                if (b.Sunk == 0)
                {
                    sound.Play("sfx_env_splash", at);
                    _particles.Burst(Stuff.Water, at + Vector3.up * 0.2f, 16, radius: 0.5f);
                    _particles.Burst(Stuff.Ripple, at + Vector3.up * 0.1f, scale: 3);
                    _say("The sea took " + _session.Db.Npcs.Get(w.Data.Npc).Name + ". Come back another night.");
                }
                b.Sunk += dt / SinkSeconds;
                t.position = at + Vector3.down * (b.Sunk * 2.1f);
                b.Lantern.intensity = b.Glow * Mathf.Clamp01(1 - b.Sunk * 1.6f);
                b.Animator.Tick(Vector3.zero, default, dt, false);
                return b.Sunk < 1;
            }
            // Who is home stays in sight until the player has gone on.
            if (w.IsHome && (_session.Player.Position.ToUnity() - at).magnitude > Unseen) return false;
            Vector3 face = w.Facing.ToUnity();
            if (w.State == SleepwalkerState.Guiding && !w.IsMoving) face = _session.Player.Position.ToUnity() - at; // looks back at who follows
            face.y = 0;
            t.position = Vector3.MoveTowards(t.position, at, Mathf.Max(6 * dt, 0.01f));
            if (face.sqrMagnitude > 0.01f) t.rotation = Quaternion.RotateTowards(t.rotation, Quaternion.LookRotation(face), 240 * dt);
            float speed = !w.IsMoving ? 0 : w.State == SleepwalkerState.Woken ? 2.2f : (float)w.Data.SpeedMps;
            b.Animator.Tick(new Vector3(0, 0, speed), default, dt, false);
            return true;
        }

        private static Vector3 Ground(Vector3 at) => NavMesh.SamplePosition(at, out NavMeshHit hit, 1.5f, NavMesh.AllAreas) ? new Vector3(at.x, hit.position.y, at.z) : at;

        private static void Remove(Body b)
        {
            b.Animator.Dispose();
            if (b.Object != null) Object.Destroy(b.Object);
        }

        /// <summary>Frees the animations.</summary>
        public void Dispose()
        {
            foreach (Body b in _bodies) b.Animator.Dispose();
            _bodies.Clear();
        }
    }
}

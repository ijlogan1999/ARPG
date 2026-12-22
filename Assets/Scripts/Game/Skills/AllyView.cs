using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.Skills
{
    /// <summary>The body of a servitor made of ink (walks on the NavMesh) or of a planted timber saint. Built from simple shapes.</summary>
    public sealed class AllyView : MonoBehaviour
    {
        private const float StrikePulse = 0.15f;
        private static readonly Color Ink = new Color(0.012f, 0.012f, 0.018f), Wood = new Color(0.17f, 0.13f, 0.09f), Kelp = new Color(0.05f, 0.09f, 0.04f), Shell = new Color(0.45f, 0.44f, 0.4f), Wax = new Color(0.8f, 0.74f, 0.6f);
        private NavMeshAgent _nav;
        private Transform _body;
        private Transform[] _legs = new Transform[0];
        private Particles _particles;
        private float _pulse, _next, _stride;
        private Vector3 _last;

        /// <summary>The Core ally shown by this view.</summary>
        public RiteAlly Ally { get; private set; }

        /// <summary>Creates the body for an ally.</summary>
        public static AllyView Create(RiteAlly ally, ViewCatalog views, Particles particles, Transform parent)
        {
            var go = new GameObject((ally.IsTotem ? "Totem " : "Servitor ") + ally.EntityId);
            go.transform.SetParent(parent);
            go.transform.position = ally.Position.ToUnity();
            var view = go.AddComponent<AllyView>();
            view.Ally = ally;
            view._particles = particles;
            view._last = go.transform.position;
            view._body = new GameObject("Body").transform;
            view._body.SetParent(go.transform, false);
            if (ally.IsTotem) view.Saint(views.Effects); else view.Servitor(views.Effects);
            Layers.Set(go, Layers.Actors);
            ally.Struck += () => view._pulse = StrikePulse;
            particles.Burst(ally.IsTotem ? Stuff.Dust : Stuff.Ichor, go.transform.position, 12, radius: 0.3f);
            if (ally.IsTotem) return view;
            view._nav = go.AddComponent<NavMeshAgent>();
            view._nav.radius = 0.25f;
            view._nav.height = 1.2f;
            view._nav.acceleration = 60;
            view._nav.autoBraking = false;
            view._nav.updateRotation = false;
            ally.Teleported += () => view._nav.Warp(ally.Position.ToUnity());
            return view;
        }

        private Transform Part(PrimitiveType type, Color color, Vector3 at, Vector3 size, Vector3 turn, Material material)
        {
            Transform t = RiteEffects.Solid(type, "Part", color, size, _body, material).transform;
            t.localPosition = at;
            t.localRotation = Quaternion.Euler(turn);
            return t;
        }

        // Thin, bent, arms to the ground, and two points of a colour that is not one.
        private void Servitor(EffectSet set)
        {
            Material m = set.Paper;
            Part(PrimitiveType.Capsule, Ink, new Vector3(0, 0.78f, 0.05f), new Vector3(0.24f, 0.34f, 0.2f), new Vector3(38, 0, 0), m);
            Part(PrimitiveType.Sphere, Ink, new Vector3(0, 1.08f, 0.32f), new Vector3(0.21f, 0.27f, 0.24f), new Vector3(20, 0, 0), m);
            _legs = new Transform[4];
            for (int i = 0; i < 2; i++)
            {
                int s = i * 2 - 1;
                _legs[i] = Part(PrimitiveType.Capsule, Ink, new Vector3(0.09f * s, 0.32f, -0.06f), new Vector3(0.075f, 0.33f, 0.075f), Vector3.zero, m);
                _legs[i + 2] = Part(PrimitiveType.Capsule, Ink, new Vector3(0.2f * s, 0.62f, 0.3f), new Vector3(0.06f, 0.42f, 0.06f), new Vector3(-24, 0, 8 * s), m);
                Part(PrimitiveType.Sphere, Color.white, new Vector3(0.05f * s, 1.1f, 0.425f), Vector3.one * 0.045f, Vector3.zero, set.HueSolid);
            }
        }

        // A drowned beam somebody carved a face into.
        private void Saint(EffectSet set)
        {
            Material m = set.Paper;
            Part(PrimitiveType.Cylinder, Wood, new Vector3(0, 0.75f, 0), new Vector3(0.36f, 0.78f, 0.3f), new Vector3(0, 0, 2), m);
            Part(PrimitiveType.Cube, Wood, new Vector3(0, 1.18f, 0), new Vector3(1, 0.15f, 0.16f), new Vector3(0, 0, -7), m);
            Part(PrimitiveType.Capsule, Wood * 1.25f, new Vector3(0, 1.62f, 0.02f), new Vector3(0.3f, 0.24f, 0.28f), Vector3.zero, m);
            Part(PrimitiveType.Cube, Ink, new Vector3(-0.06f, 1.68f, 0.155f), new Vector3(0.05f, 0.03f, 0.03f), Vector3.zero, m);
            Part(PrimitiveType.Cube, Ink, new Vector3(0.06f, 1.68f, 0.155f), new Vector3(0.05f, 0.03f, 0.03f), Vector3.zero, m);
            Part(PrimitiveType.Cube, Ink, new Vector3(0, 1.54f, 0.155f), new Vector3(0.09f, 0.02f, 0.03f), Vector3.zero, m);
            for (int i = 0; i < 9; i++)
                Part(PrimitiveType.Sphere, Shell, Quaternion.Euler(0, i * 77, 0) * new Vector3(0, 0.25f + i * 0.11f, 0.155f), Vector3.one * (0.05f + i % 3 * 0.02f), Vector3.zero, m);
            for (int i = 0; i < 5; i++)
                Part(PrimitiveType.Cube, Kelp, new Vector3(-0.42f + i * 0.21f, 0.93f - i % 2 * 0.12f, 0.09f), new Vector3(0.05f, 0.5f, 0.015f), new Vector3(0, 0, i % 2 * 12 - 6), m);
            for (int i = 0; i < 6; i++)
                Part(PrimitiveType.Cylinder, Wax, Quaternion.Euler(0, i * 60, 0) * new Vector3(0, 0.07f, 0.42f), new Vector3(0.07f, 0.05f + i % 3 * 0.025f, 0.07f), Vector3.zero, m);
        }

        private void Update()
        {
            if (Ally.Done)
            {
                _particles.Burst(Ally.IsTotem ? Stuff.Shards : Stuff.Ichor, transform.position + Vector3.up * 0.6f, 14, tint: Ally.IsTotem ? Wood * 1.5f : (Color?)null);
                Destroy(gameObject);
                return;
            }
            _pulse -= Time.deltaTime;
            _next -= Time.deltaTime;
            _body.localScale = Vector3.one * (_pulse > 0 ? 1.12f : 1);
            if (Ally.IsTotem)
            {
                if (_next > 0) return;
                _next = 0.1f;
                _particles.Burst(Stuff.Flame, transform.position + Quaternion.Euler(0, Random.Range(0, 6) * 60, 0) * new Vector3(0, 0.24f, 0.42f), 1, Vector3.up, 0.32f, 0.2f, life: 0.6f);
                return;
            }
            Vector3 step = transform.position - _last;
            _last = transform.position;
            step.y = 0;
            if (step.sqrMagnitude > 1e-6f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(step), 720 * Time.deltaTime);
            _stride += step.magnitude * 5.5f;
            for (int i = 0; i < 2; i++) _legs[i].localRotation = Quaternion.Euler(Mathf.Sin(_stride + i * Mathf.PI) * 32, 0, 0);
            float lunge = _pulse > 0 ? -70 : 0;
            for (int i = 2; i < 4; i++) _legs[i].localRotation = Quaternion.Euler(-24 + lunge + Mathf.Sin(_stride + i * Mathf.PI) * 14, 0, 8 * ((i - 2) * 2 - 1));
            if (_next <= 0) { _next = 0.4f; _particles.Burst(Stuff.Stain, transform.position, scale: 0.35f, tint: Ink, life: 0.3f); }
            if (_nav == null || !_nav.isOnNavMesh) return;
            Ally.SetPosition(transform.position.ToCore());
            _nav.isStopped = Ally.MoveSpeed <= 0;
            if (Ally.MoveSpeed <= 0) { _nav.velocity = Vector3.zero; return; }
            _nav.speed = (float)Ally.MoveSpeed;
            _nav.SetDestination(Ally.MoveTarget.ToUnity());
        }
    }
}

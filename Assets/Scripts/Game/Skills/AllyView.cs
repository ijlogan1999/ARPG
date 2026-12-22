using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.Skills
{
    /// <summary>Placeholder body of a servitor (walks on the NavMesh) or a planted totem.</summary>
    public sealed class AllyView : MonoBehaviour
    {
        private const float StrikePulse = 0.15f;
        private static readonly Color Ink = new Color(0.1f, 0.08f, 0.2f, 1), Wood = new Color(0.45f, 0.36f, 0.26f, 1);
        private NavMeshAgent _nav;
        private Transform _body;
        private Vector3 _scale;
        private float _pulse;

        /// <summary>The Core ally shown by this view.</summary>
        public RiteAlly Ally { get; private set; }

        /// <summary>Creates the body for an ally.</summary>
        public static AllyView Create(RiteAlly ally, Material material, Transform parent)
        {
            var go = new GameObject((ally.IsTotem ? "Totem " : "Servitor ") + ally.EntityId);
            go.transform.SetParent(parent);
            go.transform.position = ally.Position.ToUnity();
            var view = go.AddComponent<AllyView>();
            view.Ally = ally;
            view._scale = ally.IsTotem ? new Vector3(0.6f, 1.1f, 0.6f) : new Vector3(0.45f, 0.6f, 0.45f);
            view._body = RiteEffects.Shape(ally.IsTotem ? PrimitiveType.Cylinder : PrimitiveType.Capsule, "Body", ally.IsTotem ? Wood : Ink, material, go.transform).transform;
            view._body.localPosition = Vector3.up * view._scale.y;
            view._body.localScale = view._scale;
            Layers.Set(go, Layers.Actors);
            ally.Struck += () => view._pulse = StrikePulse;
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

        private void Update()
        {
            if (Ally.Done) { Destroy(gameObject); return; }
            _pulse -= Time.deltaTime;
            _body.localScale = _pulse > 0 ? _scale * 1.25f : _scale;
            if (_nav == null || !_nav.isOnNavMesh) return;
            Ally.SetPosition(transform.position.ToCore());
            _nav.isStopped = Ally.MoveSpeed <= 0;
            if (Ally.MoveSpeed <= 0) { _nav.velocity = Vector3.zero; return; }
            _nav.speed = (float)Ally.MoveSpeed;
            _nav.SetDestination(Ally.MoveTarget.ToUnity());
        }
    }
}

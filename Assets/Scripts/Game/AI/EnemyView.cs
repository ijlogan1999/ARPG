using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.AI
{
    /// <summary>An enemy's body: follows its agent's intent on the NavMesh and reports the position back to Core.</summary>
    public sealed class EnemyView : MonoBehaviour
    {
        private const float CorpseSeconds = 6, FallSeconds = 0.5f, TurnRate = 540;
        private static readonly int Speed = Animator.StringToHash("Speed");
        private NavMeshAgent _nav;
        private Animator _animator;
        private Renderer[] _renderers;
        private float _deadFor, _frozenFor;
        private bool _visible = true;

        /// <summary>The Core agent shown by this view.</summary>
        public AiAgent Agent { get; private set; }
        /// <summary>True when the corpse has been shown long enough.</summary>
        public bool Finished => _deadFor > CorpseSeconds;

        /// <summary>Instantiates the prefab for an agent at its position.</summary>
        public static EnemyView Create(GameObject prefab, AiAgent agent, Transform parent)
        {
            Vector3 position = agent.Position.ToUnity();
            if (NavMesh.SamplePosition(position, out NavMeshHit hit, 4, NavMesh.AllAreas)) position = hit.position;
            GameObject go = Instantiate(prefab, position, Quaternion.identity, parent);
            go.name = agent.Id + " " + agent.Profile.Enemy.Id;
            Layers.Set(go, Layers.Actors);
            var view = go.AddComponent<EnemyView>();
            view.Agent = agent;
            view._animator = go.GetComponent<Animator>();
            view._renderers = go.GetComponentsInChildren<Renderer>();
            view._nav = go.AddComponent<NavMeshAgent>();
            view._nav.radius = (float)RiteExecutor.BodyRadius(agent);
            view._nav.height = Mathf.Max(0.5f, (float)(agent.Profile.Enemy.SizeM ?? 1.8));
            view._nav.updateRotation = false;
            view._nav.acceleration = 60;
            view._nav.autoBraking = false;
            return view;
        }

        /// <summary>Engine position to Core, before the AI ticks.</summary>
        public void SyncToCore()
        {
            if (Agent.Monster.IsAlive) Agent.Monster.SetPosition(transform.position.ToCore());
        }

        /// <summary>Core intent to the engine, after the AI ticked.</summary>
        public void Apply(float dt)
        {
            if (_animator != null) _animator.speed = _frozenFor > 0 || Agent.IsFrozen ? 0 : 1;
            _frozenFor -= dt;
            AiIntent intent = Agent.Intent;
            Vector3 push = Agent.TakePush(dt).ToUnity();
            if (push.sqrMagnitude > 0 && _nav.enabled && _nav.isOnNavMesh) _nav.Move(push);
            if (!Agent.Monster.IsAlive) { FallDown(dt); return; }
            Show(intent.Visible);
            bool move = intent.HasMoveTarget && intent.MoveSpeed > 0 && _nav.isOnNavMesh;
            if (move)
            {
                _nav.isStopped = false;
                _nav.speed = (float)intent.MoveSpeed;
                _nav.SetDestination(intent.MoveTarget.ToUnity());
            }
            else if (_nav.isOnNavMesh)
            {
                _nav.isStopped = true;
                _nav.velocity = Vector3.zero;
            }
            if (!intent.LockFacing)
            {
                Vector3 to = intent.FacePoint.ToUnity() - transform.position;
                to.y = 0;
                if (to.sqrMagnitude > 0.01f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(to), TurnRate * dt);
            }
            if (_animator != null && _animator.runtimeAnimatorController != null) _animator.SetFloat(Speed, _nav.velocity.magnitude);
        }

        /// <summary>Hit stop: holds the animation for a moment.</summary>
        public void Freeze(float seconds) => _frozenFor = Mathf.Max(_frozenFor, seconds);

        /// <summary>Moves the body at once (Core teleported the agent).</summary>
        public void Warp(Vector3 position)
        {
            _nav.Warp(position);
            SyncToCore();
        }

        // Placeholder until death animations exist: the body tips over.
        private void FallDown(float dt)
        {
            if (_deadFor <= 0)
            {
                _nav.enabled = false;
                foreach (Collider c in GetComponentsInChildren<Collider>()) c.enabled = false;
            }
            _deadFor += dt;
            float t = Mathf.Clamp01(_deadFor / FallSeconds);
            transform.rotation = Quaternion.Euler(-85 * t, transform.eulerAngles.y, 0);
        }

        private void Show(bool visible)
        {
            if (visible == _visible) return;
            _visible = visible;
            foreach (Renderer r in _renderers) r.enabled = visible;
        }
    }
}

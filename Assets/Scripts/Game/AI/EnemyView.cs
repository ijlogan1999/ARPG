using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Animation;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.AI
{
    /// <summary>An enemy's body: follows its agent's intent on the NavMesh and reports the position back to Core.</summary>
    public sealed class EnemyView : MonoBehaviour
    {
        private const float CorpseSeconds = 6, DeathSeconds = 1.3f, StunSeconds = 0.9f, AlertSeconds = 0.6f, HeldAt = 0.85f, TurnRate = 540;
        private NavMeshAgent _nav;
        private ActorAnimator _animator;
        private string _state, _deathClip;
        private float _stateTime;
        private int _stateKey = -10;
        private Renderer[] _renderers;
        private float _deadFor, _frozenFor;
        private bool _visible = true;
        private Material _rim;
        private ViewCatalog _views;
        private string[] _sets;
        private Transform[] _body;
        private int _phase = 1;

        /// <summary>The Core agent shown by this view.</summary>
        public AiAgent Agent { get; private set; }
        /// <summary>True when the corpse has been shown long enough.</summary>
        public bool Finished => _deadFor > CorpseSeconds;

        /// <summary>Clips being played.</summary>
        public ActorAnimator Animator => _animator;

        /// <summary>Instantiates the prefab for an agent at its position.</summary>
        public static EnemyView Create(ViewCatalog views, AiAgent agent, Transform parent)
        {
            string id = agent.Profile.Enemy.Id, set = agent.Profile.Enemy.AnimSet;
            Vector3 position = agent.Position.ToUnity();
            if (NavMesh.SamplePosition(position, out NavMeshHit hit, 4, NavMesh.AllAreas)) position = hit.position;
            GameObject go = Instantiate(views.EnemyPrefab(id), position, Quaternion.Euler(0, (float)(agent.Options.ExhibitYaw ?? 0), 0), parent);
            go.name = agent.Id + " " + agent.Profile.Enemy.Id;
            Layers.Set(go, Layers.Actors);
            var view = go.AddComponent<EnemyView>();
            view.Agent = agent;
            view._views = views;
            view._sets = ClipLibrary.EnemySets(id, set);
            view._body = go.transform.Cast<Transform>().ToArray();
            view._animator = new ActorAnimator(go.GetComponent<Animator>(), views.Clips, view._sets);
            view._deathClip = set == "own" ? "death" : ClipLibrary.Death(id, Random.value);
            view._rim = views.Effects.Rim;
            if (!agent.IsDisguised) view.Dress();
            view._renderers = go.GetComponentsInChildren<Renderer>();
            view._nav = go.AddComponent<NavMeshAgent>();
            view._nav.radius = (float)RiteExecutor.BodyRadius(agent);
            view._nav.height = Mathf.Max(0.5f, (float)(agent.Profile.Enemy.SizeM ?? 1.8));
            view._nav.updateRotation = false;
            view._nav.acceleration = 60;
            view._nav.autoBraking = false;
            return view;
        }

        // The light around the edge would give an exhibit away, so it comes on when it wakes.
        private void Dress()
        {
            if (!(Agent.Behaviour is GreatSkeletonBehaviour)) RarityLook.Apply(gameObject, Agent.Monster.Rarity, _rim); // bone stays bone; nobody overlooks it
            _renderers = GetComponentsInChildren<Renderer>();
            _rim = null;
        }

        // A boss with a body for this phase of the fight leaves the old one behind.
        private void ChangeBody()
        {
            if (!(Agent.Behaviour is EncounterBehaviour boss) || boss.Encounter == null || boss.Encounter.PhaseIndex + 1 == _phase) return;
            _phase = boss.Encounter.PhaseIndex + 1;
            GameObject prefab = _views.PhasePrefab(Agent.Profile.Enemy.Id, _phase);
            if (prefab == null) return;
            _animator.Dispose();
            if (TryGetComponent(out LODGroup lods)) Destroy(lods);
            if (TryGetComponent(out Animator old)) old.enabled = false;
            if (TryGetComponent(out Hem hem)) { hem.enabled = false; Destroy(hem); } // they move bones that are about to go
            if (TryGetComponent(out SecondHand second)) { second.enabled = false; Destroy(second); }
            foreach (Transform t in _body) if (t != null) { t.gameObject.SetActive(false); Destroy(t.gameObject); }
            GameObject body = Instantiate(prefab, transform.position, transform.rotation, transform);
            body.name = prefab.name;
            Layers.Set(body, Layers.Actors);
            _body = new[] { body.transform };
            string set = Agent.Profile.Enemy.AnimSet;
            if (set != "own") { _sets = ClipLibrary.EnemySets(prefab.name, set); _deathClip = ClipLibrary.Death(prefab.name, Random.value); } // a tree does not carry the farmer's fork
            _animator = new ActorAnimator(body.GetComponent<Animator>(), _views.Clips, _sets);
            RarityLook.Apply(body, Agent.Monster.Rarity, _views.Effects.Rim);
            _renderers = body.GetComponentsInChildren<Renderer>();
            foreach (Renderer r in _renderers) r.enabled = _visible;
        }

        /// <summary>Engine position to Core, before the AI ticks.</summary>
        public void SyncToCore()
        {
            if (!Agent.Monster.IsAlive) return;
            Agent.Monster.SetPosition(transform.position.ToCore());
            Agent.Facing = transform.forward.ToCore();
        }

        /// <summary>Core intent to the engine, after the AI ticked.</summary>
        public void Apply(float dt)
        {
            _frozenFor -= dt;
            AiIntent intent = Agent.Intent;
            Vector3 push = Agent.TakePush(dt).ToUnity();
            if (push.sqrMagnitude > 0 && _nav.enabled && _nav.isOnNavMesh) _nav.Move(push);
            if (!Agent.Monster.IsAlive) { Die(dt); Animate(Vector3.zero, dt); return; }
            if (_rim != null && !Agent.IsDisguised) Dress();
            ChangeBody();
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
            Animate(transform.InverseTransformDirection(_nav.velocity), dt);
        }

        /// <summary>A flinch from a hit; attacks go on.</summary>
        public void Flinch() => _animator.Flinch();

        private void Animate(Vector3 velocity, float dt) =>
            _animator.Tick(velocity, Pose(dt), dt, _frozenFor > 0 || (Agent.IsFrozen && Agent.Monster.IsAlive));

        private ActionPose Pose(float dt)
        {
            float woken = (float)Agent.AwakenProgress;
            if (woken >= 0 && Agent.Monster.IsAlive) return new ActionPose { Clip = "awaken", Key = 1, Progress = woken };
            AiState s = Agent.State;
            string state = !Agent.Monster.IsAlive ? _deathClip : s == AiState.Stagger || s == AiState.Stunned ? "stagger" : s == AiState.Alert ? "alert" : null;
            if (state != _state) { _state = state; _stateTime = 0; _stateKey--; }
            _stateTime += dt;
            if (state != null)
            {
                bool dead = state == _deathClip;
                float seconds = dead ? DeathSeconds : state == "stagger" ? StunSeconds : AlertSeconds;
                return new ActionPose { Clip = state, Key = _stateKey, Progress = Mathf.Min(_stateTime / seconds, dead ? 1 : HeldAt), FeetFree = state == "alert" };
            }
            AiAttack attack = Agent.CurrentAttack;
            if (attack == null) return default;
            return new ActionPose { Clip = attack.Def.Anim, Key = Agent.AttackKey, Progress = (float)Agent.AttackProgress };
        }

        private void OnDestroy() => _animator?.Dispose();

        /// <summary>Hit stop: holds the animation for a moment.</summary>
        public void Freeze(float seconds) => _frozenFor = Mathf.Max(_frozenFor, seconds);

        /// <summary>Moves the body at once (Core teleported the agent).</summary>
        public void Warp(Vector3 position)
        {
            _nav.Warp(position);
            SyncToCore();
        }

        private void Die(float dt)
        {
            if (_deadFor <= 0)
            {
                _nav.enabled = false;
                foreach (Collider c in GetComponentsInChildren<Collider>()) c.enabled = false;
            }
            _deadFor += dt;
            Settle(gameObject, _deadFor / DeathSeconds, _deathClip);
        }

        /// <summary>Lets long clothes sink onto a body that goes down (shape "Fallen" of the model). <paramref name="progress"/> 0 to 1 through the death.</summary>
        public static void Settle(GameObject body, float progress, string clip)
        {
            if (clip == "death_kneel") return; // a robe stands round somebody on the knees

            foreach (SkinnedMeshRenderer r in body.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                int shape = r.sharedMesh != null ? r.sharedMesh.GetBlendShapeIndex("Fallen") : -1;
                if (shape >= 0) r.SetBlendShapeWeight(shape, 100 * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.3f, 0.75f, progress)));
            }
        }

        private void Show(bool visible)
        {
            if (visible == _visible) return;
            _visible = visible;
            foreach (Renderer r in _renderers) r.enabled = visible;
        }
    }
}

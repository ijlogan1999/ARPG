using DrownedStar.Core.Actors;
using DrownedStar.Core.Session;
using DrownedStar.Game.Animation;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Player
{
    /// <summary>The player's body: moves a CharacterController, reports the position to Core and drives the animator.</summary>
    public sealed class PlayerView : MonoBehaviour
    {
        private const float DeathSeconds = 1.6f, StunSeconds = 0.9f, BreakdownSeconds = 3, HeldAt = 0.85f;
        private CharacterController _body;
        private ActorAnimator _animator;
        private Character _player;
        private PlayerActions _actions;
        private float _frozenFor, _stateTime;
        private string _state;
        private int _stateKey = -10;

        /// <summary>Clips being played.</summary>
        public ActorAnimator Animator => _animator;
        /// <summary>Things in the hands.</summary>
        public HeldProps Props { get; private set; }

        /// <summary>Instantiates the class prefab as the player.</summary>
        public static PlayerView Create(ViewCatalog views, Vector3 position, GameSession session, PlayerActions actions)
        {
            Character player = session.Player;
            GameObject go = Instantiate(views.ClassPrefab(player.ClassId), position, Quaternion.identity);
            go.name = "Player";
            Layers.Set(go, Layers.Actors);
            var view = go.AddComponent<PlayerView>();
            view._player = player;
            view._actions = actions;
            view._animator = new ActorAnimator(go.GetComponent<Animator>(), views.Clips, player.ClassId, ClipLibrary.Shared);
            go.GetComponent<Animator>().cullingMode = AnimatorCullingMode.AlwaysAnimate; // the gun's muzzle follows the hand
            view.Props = new HeldProps(go, views, session);
            session.PlayerHit += (_, r) => { if (r.LifeLost > 0) view._animator.Flinch(); };
            view._body = go.AddComponent<CharacterController>();
            view._body.radius = 0.35f;
            view._body.height = 1.8f;
            view._body.center = new Vector3(0, 0.95f, 0);
            return view;
        }

        /// <summary>Moves the body and tells Core where it ended up.</summary>
        public void Move(Vector3 velocity, float dt)
        {
            _body.Move((velocity + Physics.gravity * 0.5f) * dt);
            transform.rotation = Quaternion.LookRotation(_actions.Facing);
            _player.SetPosition(transform.position.ToCore());
            _frozenFor -= dt;
            Props.Tick(_actions.RiteProp);
            _animator.Tick(transform.InverseTransformDirection(velocity), Pose(dt), dt, _frozenFor > 0 || _player.IsFrozen);
        }

        // Being dead, stunned or broken overrides whatever the player was doing.
        private ActionPose Pose(float dt)
        {
            string state = !_player.IsAlive ? "death" : _player.InBreakdown ? "breakdown" : _player.IsStunned ? "stagger" : null;
            if (state != _state) { _state = state; _stateTime = 0; _stateKey--; }
            if (state == null) return _actions.Pose;
            _stateTime += dt;
            string clip = state != "death" ? state : _player.ClassId == "gunfighter" ? "death_back" : "death_front";
            float seconds = state == "death" ? DeathSeconds : state == "breakdown" ? BreakdownSeconds : StunSeconds;
            return new ActionPose { Clip = clip, Key = _stateKey, Progress = Mathf.Min(_stateTime / seconds, state == "death" ? 1 : HeldAt) };
        }

        private void OnDestroy() => _animator?.Dispose();

        /// <summary>Hit stop: holds the animation for a moment.</summary>
        public void Freeze(float seconds) => _frozenFor = Mathf.Max(_frozenFor, seconds);

        /// <summary>Teleports the body.</summary>
        public void Warp(Vector3 position)
        {
            _body.enabled = false;
            transform.position = position;
            _body.enabled = true;
            _player.SetPosition(position.ToCore());
        }
    }
}

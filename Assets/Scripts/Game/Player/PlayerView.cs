using DrownedStar.Core.Actors;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Player
{
    /// <summary>The player's body: moves a CharacterController, reports the position to Core and drives the animator.</summary>
    public sealed class PlayerView : MonoBehaviour
    {
        private static readonly int Speed = Animator.StringToHash("Speed");
        private CharacterController _body;
        private Animator _animator;
        private Character _player;
        private PlayerActions _actions;
        private float _frozenFor;

        /// <summary>Instantiates the class prefab as the player.</summary>
        public static PlayerView Create(GameObject prefab, Vector3 position, Character player, PlayerActions actions)
        {
            GameObject go = Instantiate(prefab, position, Quaternion.identity);
            go.name = "Player";
            Layers.Set(go, Layers.Actors);
            var view = go.AddComponent<PlayerView>();
            view._player = player;
            view._actions = actions;
            view._animator = go.GetComponent<Animator>();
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
            if (_animator == null) return;
            _animator.speed = _frozenFor > 0 || _player.IsFrozen ? 0 : 1;
            _frozenFor -= dt;
            _animator.SetFloat(Speed, velocity.magnitude);
        }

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

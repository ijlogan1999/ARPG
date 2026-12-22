using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Session;
using DrownedStar.Game.Skills;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Player
{
    /// <summary>What the player asked for this frame, independent of the device.</summary>
    public struct PlayerCommand
    {
        /// <summary>World-space movement direction, length 0..1.</summary>
        public Vector3 Move;
        /// <summary>Cursor point on the ground.</summary>
        public Vector3 Aim;
        /// <summary>Dodge pressed this frame.</summary>
        public bool Dodge;
        /// <summary>Rite slot held (0..5), or -1.</summary>
        public int RiteSlot;
    }

    /// <summary>
    /// The player's action timeline (constants.movement): wind-up, commit (Core pays the cost and builds the hit), then
    /// recovery, whose last part (the move window) leaves the feet free; a dodge cancels a wind-up for free. Also turns commands into a velocity. All numbers come from data.
    /// </summary>
    public sealed class PlayerActions
    {
        private readonly GameSession _session;
        private readonly SkillExecutor _executor;
        private readonly ConstantsMovement _cfg;
        private int _windupSlot = -1, _bufferedSlot = -1;
        private double _windupLeft, _recoveryLeft, _bufferLeft, _moveWindow;
        private Vector3 _dodgeDirection, _velocity;

        /// <summary>Creates the timeline.</summary>
        public PlayerActions(GameSession session, SkillExecutor executor)
        {
            _session = session;
            _executor = executor;
            _cfg = session.Db.Constants.Movement;
        }

        /// <summary>Unit facing direction (toward the cursor).</summary>
        public Vector3 Facing { get; private set; } = Vector3.forward;
        /// <summary>Raised when a Rite commits.</summary>
        public event Action<SkillActivation> Committed;
        /// <summary>Raised when a Rite could not be used at commit.</summary>
        public event Action<SkillUseResult> Refused;

        /// <summary>Handles this frame's command and returns the velocity the body should move with.</summary>
        public Vector3 Tick(in PlayerCommand command, float dt)
        {
            var player = _session.Player;
            _session.Skills.CanAct = player.CanAct;
            Turn(command.Aim, dt);

            if (command.Dodge && player.TryDodge())
            {
                _windupSlot = -1;
                _recoveryLeft = 0;
                _dodgeDirection = command.Move.sqrMagnitude > 0.01f ? command.Move.normalized : Facing;
            }
            if (command.RiteSlot >= 0) { _bufferedSlot = command.RiteSlot; _bufferLeft = _cfg.InputBuffer; }
            else if ((_bufferLeft -= dt) <= 0) _bufferedSlot = -1;

            TickRite(command.Aim, dt);
            foreach (SkillActivation a in _session.Skills.Tick(dt)) _executor.Execute(a);

            if (player.Dodge.IsRolling)
            {
                _velocity = _dodgeDirection * (float)(player.Dodge.Distance / player.Dodge.Duration);
                return _velocity;
            }
            Vector3 wanted = Vector3.zero;
            bool rooted = _cfg.SkillRootDefault && (_windupSlot >= 0 || _recoveryLeft > _moveWindow);
            if (player.CanAct && !rooted)
            {
                double speed = player.MoveSpeed;
                if (Vector3.Angle(Facing, command.Move) > _cfg.BackpedalAngleDeg) speed *= _cfg.BackpedalSpeedMult;
                if (_session.Skills.IsChanneling) speed *= _cfg.ChannelMoveSpeedMult;
                wanted = Vector3.ClampMagnitude(command.Move, 1) * (float)speed;
            }
            double time = wanted.sqrMagnitude > 0.01f ? _cfg.AccelTime : _cfg.DecelTime;
            _velocity = Vector3.MoveTowards(_velocity, wanted, (float)(player.MoveSpeed / Math.Max(0.01, time)) * dt);
            return _velocity;
        }

        private void TickRite(Vector3 aim, float dt)
        {
            if (_recoveryLeft > 0) _recoveryLeft -= dt;
            if (_windupSlot >= 0)
            {
                if (!_session.Player.CanAct) { _windupSlot = -1; return; }
                _windupLeft -= dt;
                if (_windupLeft > 0) return;
                int slot = _windupSlot;
                _windupSlot = -1;
                Commit(slot, aim);
                return;
            }
            var dodge = _session.Player.Dodge;
            bool free = _session.Player.CanAct && _recoveryLeft <= 0 && (!dodge.IsRolling || dodge.CanCancelIntoSkill);
            if (_bufferedSlot < 0 || !free || _session.Skills.CooldownRemaining(_bufferedSlot) > 0) return;
            SkillInstance skill = _session.Skills.Resolve(_bufferedSlot);
            if (skill == null) return;
            if (dodge.IsRolling) dodge.Cancel();
            _windupSlot = _bufferedSlot;
            _windupLeft = skill.UseTimeS * (1 - _cfg.RecoveryCancelRatio);
            _bufferedSlot = -1;
        }

        private void Commit(int slot, Vector3 aim)
        {
            SkillActivation a = _session.Skills.TryActivate(slot, aim.ToCore());
            if (a.Result != SkillUseResult.Ok) { Refused?.Invoke(a.Result); return; }
            _recoveryLeft = a.UseTimeS * _cfg.RecoveryCancelRatio;
            _moveWindow = SkillTimeline.MoveWindow(_cfg, a.UseTimeS);
            _executor.Execute(a);
            Committed?.Invoke(a);
        }

        private void Turn(Vector3 aim, float dt)
        {
            if (!_session.Player.CanAct) return;
            Vector3 to = aim - _session.Player.Position.ToUnity();
            to.y = 0;
            if (to.sqrMagnitude < 0.01f) return;
            Facing = Vector3.RotateTowards(Facing, to.normalized, (float)(_cfg.TurnRateDegPerSec * Mathf.Deg2Rad) * dt, 0);
        }
    }
}

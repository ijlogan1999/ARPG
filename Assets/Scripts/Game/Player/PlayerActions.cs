using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Session;
using DrownedStar.Game.Animation;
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
        /// <summary>Class action pressed this frame.</summary>
        public bool ClassAction;
        /// <summary>Tonic slot pressed this frame (0 or 1), or -1.</summary>
        public int Tonic;
    }

    /// <summary>
    /// The player's action timeline (constants.movement): wind-up, commit (Core pays the cost and builds the hit), then
    /// recovery, whose last part (the move window) leaves the feet free; a dodge cancels a wind-up for free. Also turns commands into a velocity. All numbers come from data.
    /// </summary>
    public sealed class PlayerActions
    {
        private readonly GameSession _session;
        private readonly ConstantsMovement _cfg;
        private readonly SkillTimeline _timeline;
        private readonly double _accelTime, _decelTime;
        private int _windupSlot = -1, _bufferedSlot = -1;
        private double _windupLeft, _recoveryLeft, _bufferLeft, _moveWindow;
        private double _channelSpeed = 1;
        private double _stepSpeed;
        private Vector3 _dodgeDirection, _velocity;

        /// <summary>Creates the timeline.</summary>
        public PlayerActions(GameSession session)
        {
            _session = session;
            _cfg = session.Db.Constants.Movement;
            ClassFeel feel = session.Player.Feel;
            _timeline = new SkillTimeline(_cfg, feel);
            _accelTime = feel?.AccelS ?? _cfg.AccelTime;
            _decelTime = feel?.DecelS ?? _cfg.DecelTime;
        }

        /// <summary>Unit facing direction (toward the cursor).</summary>
        public Vector3 Facing { get; private set; } = Vector3.forward;
        /// <summary>Raised when a Rite commits.</summary>
        public event Action<SkillActivation> Committed;
        /// <summary>Raised when a Rite could not be used at commit.</summary>
        public event Action<SkillUseResult> Refused;
        /// <summary>Raised when the class action was used (or refused: Success is false).</summary>
        public event Action<ClassActionOutcome> ClassActionUsed;
        /// <summary>Raised when a tonic key was pressed.</summary>
        public event Action<int, Core.Actors.TonicUseResult> TonicUsed;

        /// <summary>Handles this frame's command and returns the velocity the body should move with.</summary>
        public Vector3 Tick(in PlayerCommand command, float dt)
        {
            var player = _session.Player;
            _session.Skills.CanAct = player.CanAct;
            RiteDash dash = _session.Rites.Dash;
            if (dash == null) Turn(command.Aim, dt);
            _session.PlayerForward = Facing.ToCore();
            if (command.Tonic >= 0)
            {
                Core.Actors.TonicUseResult drunk = player.UseTonic(command.Tonic);
                if (drunk == Core.Actors.TonicUseResult.Ok && _windupSlot < 0 && _recoveryLeft <= 0) Show("drink_flask", DrinkHalf, DrinkHalf, 1);
                TonicUsed?.Invoke(command.Tonic, drunk);
            }

            if (command.Dodge && dash == null && _session.TryDodge())
            {
                _session.Skills.StopChannel();
                _windupSlot = -1;
                _recoveryLeft = 0;
                _poseClip = null;
                _poseKey++;
                _dodgeDirection = command.Move.sqrMagnitude > 0.01f ? command.Move.normalized : Facing;
            }
            if (command.RiteSlot >= 0) { _bufferedSlot = command.RiteSlot; _bufferLeft = _cfg.InputBuffer; }
            else if ((_bufferLeft -= dt) <= 0) _bufferedSlot = -1;

            if (command.ClassAction && player.CanAct && !_session.Rites.IsTestifying && !player.Dodge.IsRolling && dash == null)
            {
                ClassActionOutcome outcome = _session.UseClassAction();
                if (_session.Rites.IsTestifying)
                {
                    _windupSlot = -1;
                    _session.Skills.StopChannel();
                    Show("melee_slam", _session.Rites.TestifyRemaining, SlamRecovery, 0);
                }
                else if (outcome.Success && outcome.Signature == "marginalia") Show("cast_point", QuickGesture, QuickGesture, 1);
                ClassActionUsed?.Invoke(outcome);
            }

            // A channel lasts while its key is held and follows the cursor.
            if (_session.Skills.IsChanneling)
            {
                if (command.RiteSlot != _session.Skills.ChannelSlot || !player.CanAct) _session.Skills.StopChannel();
                else _session.Skills.AimChannel(command.Aim.ToCore());
            }
            TickRite(command.Aim, dt);
            if (_poseClip != null && !_session.Skills.IsChanneling && _session.Rites.Dash == null && (_poseTime += dt) >= _poseWindup + _poseRecovery) _poseClip = null;
            foreach (SkillActivation a in _session.Skills.Tick(dt)) _session.Rites.Execute(a);
            _session.Rites.Tick(dt);

            if (player.Dodge.IsRolling)
            {
                _velocity = _dodgeDirection * (float)(player.Dodge.Distance / player.Dodge.Duration);
                return _velocity;
            }
            dash = _session.Rites.Dash;
            if (dash != null)
            {
                _velocity = dash.Velocity.ToUnity();
                return _velocity;
            }
            if (_windupSlot >= 0 && _stepSpeed > 0 && player.CanAct)
            {
                _velocity = Facing * (float)_stepSpeed; // the punch carries the body forward
                return _velocity;
            }
            Vector3 wanted = Vector3.zero;
            bool rooted = _cfg.SkillRootDefault && (_windupSlot >= 0 || _recoveryLeft > _moveWindow || _session.Rites.IsTestifying);
            if (player.CanAct && !rooted)
            {
                double speed = player.MoveSpeed;
                if (Vector3.Angle(Facing, command.Move) > _cfg.BackpedalAngleDeg) speed *= _cfg.BackpedalSpeedMult;
                if (_session.Skills.IsChanneling) speed *= _channelSpeed;
                wanted = Vector3.ClampMagnitude(command.Move, 1) * (float)speed;
            }
            double time = wanted.sqrMagnitude > 0.01f ? _accelTime : _decelTime;
            _velocity = Vector3.MoveTowards(_velocity, wanted, (float)(player.MoveSpeed / Math.Max(0.01, time)) * dt);
            return _velocity;
        }

        // ------------------------------------------------------------------ what the body shows

        private const double SlamRecovery = 0.4, QuickGesture = 0.14, DrinkHalf = 0.3;
        private const float DashStart = 0.2f;
        private string _poseClip, _poseProp;
        private double _poseTime, _poseWindup, _poseRecovery, _poseFree;
        private bool _poseDashes;
        private int _poseKey = 1;

        private void Show(string clip, double windup, double recovery, double free)
        {
            _poseClip = clip;
            _poseWindup = Math.Max(1e-3, windup);
            _poseRecovery = Math.Max(1e-3, recovery);
            _poseFree = free;
            _poseTime = 0;
            _poseProp = null;
            _poseDashes = false;
            _poseKey++;
        }

        private static bool HasDash(RiteDef rite)
        {
            foreach (RiteBehaviour b in rite.Behaviours) if (b.Type == "dash") return true;
            return false;
        }

        /// <summary>The prop the current Rite needs in the hand, or null.</summary>
        public string RiteProp => _poseClip != null || _session.Skills.IsChanneling ? _poseProp : null;

        /// <summary>The action the body shows: clip, how far it is, and whether the legs are free. Read once per frame.</summary>
        public ActionPose Pose
        {
            get
            {
                var player = _session.Player;
                if (player.Dodge.IsRolling) return new ActionPose { Clip = "dodge_roll", Key = _poseKey, Progress = (float)player.Dodge.Progress };
                var pose = new ActionPose { Clip = _poseClip, Key = _poseKey, FeetFree = _session.Skills.IsChanneling };
                if (_session.Skills.IsChanneling) return pose;
                if (_poseClip != null)
                {
                    RiteDash dash = _session.Rites.Dash;
                    double p = _poseTime < _poseWindup ? 0.5 * _poseTime / _poseWindup : 0.5 + 0.5 * (_poseTime - _poseWindup) / _poseRecovery;
                    if (dash != null) p = DashStart + (0.5 - DashStart) * (1 - dash.Remaining / Math.Max(1e-3, dash.DurationS));
                    else if (_poseDashes && p < 0.5) p *= DashStart / 0.5;
                    pose.Progress = (float)p;
                    pose.FeetFree = _poseTime >= _poseWindup + _poseRecovery - _poseFree;
                    return pose;
                }
                var chambers = _session.Skills.Chambers;
                if (chambers == null || !chambers.IsReloading) return default;
                return new ActionPose { Clip = "reload", Key = -1, FeetFree = true, Progress = (float)(1 - chambers.ReloadRemaining / Math.Max(1e-3, chambers.ReloadTimeS)) };
            }
        }

        private void TickRite(Vector3 aim, float dt)
        {
            if (_recoveryLeft > 0) _recoveryLeft -= dt;
            if (_windupSlot >= 0)
            {
                if (!_session.Player.CanAct) { _windupSlot = -1; _poseClip = null; return; }
                _windupLeft -= dt;
                if (_windupLeft > 0) return;
                int slot = _windupSlot;
                _windupSlot = -1;
                Commit(slot, aim);
                return;
            }
            var dodge = _session.Player.Dodge;
            bool free = _session.Player.CanAct && !_session.Skills.IsChanneling && !_session.Rites.IsTestifying && _session.Rites.Dash == null && _recoveryLeft <= 0 && (!dodge.IsRolling || dodge.CanCancelIntoSkill);
            if (_bufferedSlot < 0 || !free || _session.Skills.CooldownRemaining(_bufferedSlot) > 0) return;
            SkillInstance skill = _session.Skills.Resolve(_bufferedSlot);
            if (skill == null) return;
            if (dodge.IsRolling) dodge.Cancel();
            _windupSlot = _bufferedSlot;
            _windupLeft = _timeline.Windup(skill.UseTimeS);
            _stepSpeed = _windupLeft > 0 ? _session.Rites.LungeDistance(skill) / _windupLeft : 0;
            Show(SkillRuntime.ClipOf(skill), _windupLeft, _timeline.Recovery(skill.UseTimeS), _timeline.MoveWindow(skill.UseTimeS));
            _poseProp = skill.Rite.Use.WeaponProp ?? skill.Rite.Presentation.WeaponProp;
            _poseDashes = HasDash(skill.Rite);
            _bufferedSlot = -1;
        }

        private void Commit(int slot, Vector3 aim)
        {
            SkillActivation a = _session.Skills.TryActivate(slot, aim.ToCore());
            if (a.Result != SkillUseResult.Ok) { _poseClip = null; Refused?.Invoke(a.Result); return; }
            _recoveryLeft = a.IsChannel ? 0 : _timeline.Recovery(a.UseTimeS);
            _moveWindow = _timeline.MoveWindow(a.UseTimeS);
            _channelSpeed = a.MoveSpeedMultiplier;
            _session.Rites.Execute(a, _timeline.Windup(a.UseTimeS));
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

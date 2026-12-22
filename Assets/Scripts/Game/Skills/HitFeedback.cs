using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using DrownedStar.Game.AI;
using DrownedStar.Game.Player;
using DrownedStar.Game.World;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>
    /// Hit stop and screen shake (MECHANICS, constants.feedback). Hit stop freezes only the animators of the two bodies
    /// involved, never the game clock; only a boss kill slows time.
    /// </summary>
    public sealed class HitFeedback : IDisposable
    {
        private const float SlamNear = 4, ShakeRange = 15, HeavyLifeShare = 0.2f;
        private readonly GameSession _session;
        private readonly ConstantsFeedback _cfg;
        private readonly ClassFeel _feel;
        private readonly CameraRig _camera;
        private readonly PlayerView _player;
        private readonly IReadOnlyDictionary<AiAgent, EnemyView> _enemies;
        private readonly IDisposable _breakdown;
        private double _budget, _lastStop = -1;
        private float _slowUntil = -1;
        private bool _wasAlive = true;

        /// <summary>Creates the feedback and listens to the session.</summary>
        public HitFeedback(GameSession session, CameraRig camera, PlayerView player, IReadOnlyDictionary<AiAgent, EnemyView> enemies)
        {
            _session = session;
            _cfg = session.Db.Constants.Feedback;
            _feel = session.Player.Feel;
            _camera = camera;
            _player = player;
            _enemies = enemies;
            _budget = _cfg.HitStop.MaxPerSecond;
            session.MonsterHit += OnMonsterHit;
            session.PlayerHit += OnPlayerHit;
            _breakdown = session.Bus.Subscribe<OnBreakdownStarted>(_ => Shake(_cfg.ScreenShake.Events.Breakdown));
        }

        /// <summary>Hit stops started so far.</summary>
        public int Stops { get; private set; }

        /// <summary>Refills the hit-stop budget, ends slow motion and reacts to events that have no hit.</summary>
        public void Tick(float dt)
        {
            _budget = Math.Min(_cfg.HitStop.MaxPerSecond, _budget + _cfg.HitStop.MaxPerSecond * dt);
            if (_slowUntil > 0 && Time.unscaledTime >= _slowUntil) { Time.timeScale = 1; _slowUntil = -1; }
            foreach (AiEvent e in _session.Director.Events) if (e.Kind == AiEventKind.PhaseStarted) Shake(_cfg.ScreenShake.Events.BossPhaseChange);
            bool alive = _session.Player.IsAlive;
            if (_wasAlive && !alive) Shake(_cfg.ScreenShake.Events.PlayerDeath);
            _wasAlive = alive;
        }

        /// <summary>An enemy attack struck the ground at <paramref name="request"/>'s area, whether or not it hit.</summary>
        public void OnImpact(in AttackRequest request)
        {
            bool boss = request.Agent != null && request.Agent.Monster.Rarity == MonsterRarity.Boss;
            double distance = AiMath.Dist(request.Area.Origin, _session.Player.Position);
            if ((request.BuildSpec(_session.CombatRng).Tags & (SkillTags.Heavy)) == 0) return;
            if (boss) Shake(_cfg.ScreenShake.Events.BossSlam, distance);
            else if (distance <= SlamNear) Shake(_cfg.ScreenShake.Events.EnemySlamNear, distance);
        }

        /// <summary>The recoil of a class's own attacks (classes.json <c>feel.use_shake</c>).</summary>
        public void OnUse(SkillActivation use)
        {
            if (_feel != null && use.Skill.RoundsPerUse > 0) Shake(_feel.UseShake);
        }

        private void OnMonsterHit(MonsterHitInfo h)
        {
            if (h.Result.Ignored || h.Result.HitDamage.Total <= 0) return; // curses that only roll an ailment
            ConstantsFeedbackHitStop s = _cfg.HitStop;
            bool melee = (h.Template.Tags & SkillTags.Melee) != 0, heavy = (h.Template.Tags & SkillTags.Heavy) != 0;
            bool boss = h.Target.Monster.Rarity == MonsterRarity.Boss;
            if (_enemies.TryGetValue(h.Target, out EnemyView struck)) struck.Flinch();
            double stop = melee ? s.MeleeHit : s.RangedHitTargetOnly;
            if (_feel != null) stop *= _feel.HitStopMult;
            stop += h.Template.HitStopAddS;
            if (h.Result.IsCrit) stop += s.CritAdd;
            if (heavy) stop += s.HeavyAdd;
            if (h.Result.Killed) stop += s.KillAdd;
            if (boss && h.Target.Monster.IsStaggered) stop = Math.Max(stop, s.BossStagger);
            Stop(stop, h.Target, melee);
            if (h.Template.HitShake != null) Shake(h.Template.HitShake);
            else if (h.Result.IsCrit) Shake(_cfg.ScreenShake.Events.PlayerCritDealt);
            else if (heavy) Shake(_cfg.ScreenShake.Events.PlayerHeavyHitDealt);
            else if (melee && _feel != null) Shake(_feel.HitShake);
            if (!boss || !h.Result.Killed) return;
            Time.timeScale = (float)s.BossKillSlowmo.TimeScale;
            _slowUntil = Time.unscaledTime + (float)s.BossKillSlowmo.Duration;
        }

        private void OnPlayerHit(AttackRequest request, DamageResult result)
        {
            bool big = result.LifeLost > _session.Player.Life.Max * HeavyLifeShare;
            Shake(big ? _cfg.ScreenShake.Events.PlayerHitTakenOver20pctLife : _cfg.ScreenShake.Events.PlayerHitTaken);
            if ((result.Tags & SkillTags.Heavy) != 0) Stop(_cfg.HitStop.PlayerHitHeavy, request.Agent, true);
        }

        private void Stop(double seconds, AiAgent target, bool both)
        {
            double now = Time.timeAsDouble;
            seconds = Math.Min(seconds, _budget);
            if (seconds <= 0.01 || (_lastStop >= 0 && now - _lastStop < _cfg.HitStop.RetriggerMinGap)) return;
            _lastStop = now;
            _budget -= seconds;
            Stops++;
            if (target != null && _enemies.TryGetValue(target, out EnemyView view)) view.Freeze((float)seconds);
            if (both) _player.Freeze((float)seconds);
        }

        private void Shake(string size, double distance = 0)
        {
            ConstantsFeedbackScreenShake s = _cfg.ScreenShake;
            float falloff = Mathf.Clamp01(1 - (float)distance / ShakeRange);
            switch (size)
            {
                case "recoil": _camera.Shake((float)s.Recoil.Amplitude * falloff, (float)s.Recoil.Duration, (float)s.Recoil.Frequency); break;
                case "small": _camera.Shake((float)s.Small.Amplitude * falloff, (float)s.Small.Duration, (float)s.Small.Frequency); break;
                case "medium": _camera.Shake((float)s.Medium.Amplitude * falloff, (float)s.Medium.Duration, (float)s.Medium.Frequency); break;
                case "large": _camera.Shake((float)s.Large.Amplitude * falloff, (float)s.Large.Duration, (float)s.Large.Frequency); break;
                case "huge": _camera.Shake((float)s.Huge.Amplitude * falloff, (float)s.Huge.Duration, (float)s.Huge.Frequency); break;
            }
        }

        /// <summary>Stops listening and restores the clock.</summary>
        public void Dispose()
        {
            _session.MonsterHit -= OnMonsterHit;
            _session.PlayerHit -= OnPlayerHit;
            _breakdown.Dispose();
            if (_slowUntil > 0) Time.timeScale = 1;
        }
    }
}

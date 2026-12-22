using System;
using DrownedStar.Core.AI;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    public sealed partial class RiteExecutor
    {
        private TestifyResult _testify;
        private double _testifyLeft;

        /// <summary>Testify was started: the slam falls after its cast time.</summary>
        public event Action<TestifyResult> TestifyStarted;
        /// <summary>The Testify slam struck around the player.</summary>
        public event Action<TestifyResult> TestifyStruck;

        /// <summary>True while the player casts Testify.</summary>
        public bool IsTestifying => _testify != null;

        /// <summary>Seconds until the Testify slam strikes, 0 when not casting.</summary>
        public double TestifyRemaining => _testify == null ? 0 : _testifyLeft;

        internal void StartTestify(TestifyResult testify)
        {
            _testify = testify;
            _testifyLeft = testify.CastTimeS;
            TestifyStarted?.Invoke(testify);
        }

        private void TickTestify(double dt)
        {
            if (_testify == null) return;
            TestifyResult t = _testify;
            if (!_session.Player.IsAlive || _session.Player.IsStunned) { _testify = null; return; }
            if ((_testifyLeft -= dt) > 0) return;
            _testify = null;
            WeaponProfile weapon = _session.Skills.MainHand ?? WeaponProfile.Unarmed;
            var hit = new HitTemplate
            {
                RiteId = "class_testify", Kind = PayloadKind.Attack, Tags = SkillTags.Attack | SkillTags.Melee | SkillTags.Area,
                Weapon = weapon, DamageEffectiveness = t.DamagePctOfMainHand / 100.0, BaseCritChancePct = weapon.CritChancePct, StaggerPct = 100,
            };
            foreach (AiAgent a in Targets())
            {
                if (AiMath.Dist(a.BodyPoint(_session.Player.Position), _session.Player.Position) > t.RadiusM + BodyRadius(a)) continue;
                if (_session.HitMonster(hit, -1, a).Ignored || !a.Monster.IsAlive) continue;
                if (a.Monster.Rarity <= MonsterRarity.Magic) a.ForceStagger(t.StunS);
                else a.Monster.AddPoiseDamage(t.HeavyPoiseDamage);
            }
            _session.Player.SanitySystem.Restore(t.SanityRestore, 100, "testify");
            TestifyStruck?.Invoke(t);
        }
    }
}

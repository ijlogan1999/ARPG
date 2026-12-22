using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    public sealed partial class RiteExecutor
    {
        /// <summary>An enemy fights a servitor that is this near and nearer than the player (m).</summary>
        public const double DistractRadius = 4;
        private const double DistractInterval = 1;

        private readonly List<RiteAlly> _allies = new List<RiteAlly>();
        private int _allyCount;
        private double _distractIn;

        /// <summary>Living servitors and totems.</summary>
        public IReadOnlyList<RiteAlly> Allies => _allies;

        /// <summary>A servitor or totem appeared.</summary>
        public event Action<RiteAlly> AllySpawned;

        private void Summon(SkillActivation activation, SpawnRequest spawn, Position3 point)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            bool totem = spawn.Type == BehaviourType.Totem;
            RiteMinion data = totem ? null : activation.Skill.Rite.Minion;
            HitTemplate hit = spawn.Hit;
            if (!totem)
                foreach (ResolvedPayload p in activation.Skill.Payloads.Values)
                    if (p.Kind == PayloadKind.Minion) hit = _session.Skills.MakeHit(activation.Skill, b, p, null, 1);

            int count = totem ? 1 : b.Count;
            for (int i = 0; i < count; i++)
            {
                var ally = new RiteAlly(_session.Db, _session.Registry, "ally_" + ++_allyCount, _session.Player, activation, spawn, data, hit);
                Position3 at = totem ? point : AiMath.Offset(point, AiMath.Rotate(North, 360.0 * i / count + 45), b.Def.SpawnRadiusM ?? 1.5);
                ally.SetPosition(_world.Walkable(_session.Player.Position, at));
                ally.MoveTarget = ally.Position;
                ally.FacePoint = AiMath.Offset(ally.Position, _session.PlayerForward, 1);
                if (totem) ally.Remaining = b.DurationS;
                ally.NextAttack = totem ? b.Def.PulseS ?? 1 : 0.5;
                _allies.Add(ally);
                AllySpawned?.Invoke(ally);
            }
            // Recasting replaces the oldest ones.
            int max = totem ? Math.Max(1, b.MaxInstances) : count, live = 0;
            for (int i = _allies.Count - 1; i >= 0; i--)
                if (!_allies[i].Done && _allies[i].Activation.RiteId == activation.RiteId && ++live > max) _allies[i].Done = true;
        }

        private void TickAllies(double dt)
        {
            for (int i = 0; i < _allies.Count; i++)
            {
                RiteAlly a = _allies[i];
                if (a.Done) continue;
                a.Tick(dt);
                if (!a.IsAlive) { Burst(a); a.Done = true; continue; }
                if ((a.Remaining -= dt) <= 0) { a.Done = true; continue; }
                a.NextAttack -= dt;
                if (a.IsTotem) TickTotem(a, dt);
                else TickServitor(a);
            }
            foreach (RiteAlly a in _allies) if (a.Done) _session.Combat.Ailments.Clear(a);
            _allies.RemoveAll(a => a.Done);
            if ((_distractIn -= dt) > 0) return;
            _distractIn = DistractInterval;
            Distract();
        }

        private void TickTotem(RiteAlly a, double dt)
        {
            RiteBehaviour def = a.Spawn.Behaviour.Def;
            if (a.NextAttack <= 1e-9)
            {
                a.NextAttack += def.PulseS ?? 1;
                a.RaiseStruck();
                PlaceArea(a.Activation, a.Spawn, a.Position, North, 0, 1, a.Spawn.Behaviour.RadiusM);
            }
            if ((a.NextTaunt -= dt) > 0) return;
            double every = def.TauntEveryS ?? 2;
            a.NextTaunt += every;
            foreach (AiAgent t in Targets())
                if (t.Monster.Rarity != MonsterRarity.Boss && AiMath.Dist(t.Position, a.Position) <= (def.TauntRadiusM ?? 0)) t.Taunt(a, every + 0.1);
        }

        // Attack the nearest enemy near the owner, else follow; too far away it steps to the owner (SKILLS, Inkborn Servitors).
        private void TickServitor(RiteAlly a)
        {
            RiteMinion m = a.Minion;
            Position3 owner = _session.Player.Position;
            a.MoveSpeed = 0;
            if (AiMath.Dist(a.Position, owner) > m.LeashM)
            {
                a.SetPosition(_world.Walkable(owner, AiMath.Offset(owner, _session.PlayerForward, -1.5)));
                a.RaiseTeleported();
                return;
            }
            AiAgent enemy = Nearest(a.Position, m.AggroRadiusM, t => t.Engaged || AiMath.Dist(t.Position, owner) <= m.AggroRadiusM);
            if (enemy == null)
            {
                if (AiMath.Dist(a.Position, owner) <= m.FollowRadiusM / 2) return;
                a.FacePoint = a.MoveTarget = owner;
                a.MoveSpeed = m.MoveSpeedMps;
                return;
            }
            a.FacePoint = enemy.Position;
            double reach = m.MeleeRangeM + BodyRadius(enemy);
            if (AiMath.Dist(a.Position, enemy.BodyPoint(a.Position)) > reach)
            {
                a.MoveTarget = enemy.Position;
                a.MoveSpeed = m.MoveSpeedMps * Math.Max(0.1, 1 + a.Stats.Get("movement_speed_pct") / 100.0);
                return;
            }
            if (a.NextAttack > 0) return;
            a.NextAttack = m.AttackTimeS / Math.Max(0.1, 1 + a.Stats.Get("minion_attack_speed_pct") / 100.0);
            a.RaiseStruck();
            _session.HitMonster(a.Hit, a.Activation.Slot, enemy, a);
        }

        // Mad Inkborn: a killed servitor bursts.
        private void Burst(RiteAlly a)
        {
            ActiveOp op = a.Activation.Skill.Op("minion_on_death_area");
            if (op == null || a.IsTotem) return;
            HitTemplate hit = a.Hit.Clone();
            hit.MoreMultiplier *= op.Param("damage_pct_of_hit", 100) / 100.0;
            hit.Tags |= SkillTags.Area;
            foreach (AiAgent t in Targets())
                if (AiMath.Dist(t.BodyPoint(a.Position), a.Position) <= op.Param("radius_m", 2) + BodyRadius(t)) _session.HitMonster(hit, a.Activation.Slot, t, a);
        }

        // Enemies turn on a servitor that is close to them and closer than the player. Bosses ignore servitors.
        private void Distract()
        {
            foreach (AiAgent t in Targets())
            {
                if (!t.Engaged || t.IsAttacking) continue;
                RiteAlly best = null;
                double nearest = Math.Min(DistractRadius, AiMath.Dist(t.Position, _session.Player.Position));
                if (t.Monster.Rarity != MonsterRarity.Boss)
                    foreach (RiteAlly a in _allies)
                    {
                        double d = AiMath.Dist(t.Position, a.Position);
                        if (!a.IsTotem && d < nearest) { best = a; nearest = d; }
                    }
                t.PreferTarget(best);
            }
        }
    }
}

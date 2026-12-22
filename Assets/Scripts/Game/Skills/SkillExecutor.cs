using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Session;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>A skill projectile in flight.</summary>
    public sealed class SkillProjectile
    {
        public SkillActivation Activation;
        public SpawnRequest Spawn;
        public Vector3 Position, Direction;
        public float Travelled;
        public int PierceLeft;
        public bool Done;
        internal readonly HashSet<AiAgent> Hit = new HashSet<AiAgent>();
    }

    /// <summary>An area that will strike (or has just struck) the ground.</summary>
    public struct SkillArea
    {
        public Vector3 Center;
        public float Radius, Delay;
        public string RiteId;
    }

    /// <summary>
    /// Turns <see cref="SkillActivation"/> data into contacts in the level: moves projectiles, waits for area delays and
    /// finds the monsters touched. Damage itself is always resolved by Core through <see cref="GameSession.HitMonster"/>.
    /// Supports projectile, area and melee_arc spawns; other types are reported through <see cref="Unsupported"/>.
    /// </summary>
    public sealed class SkillExecutor
    {
        private struct PendingArea
        {
            public double Remaining;
            public SkillActivation Activation;
            public SpawnRequest Spawn;
            public Vector3 Center, Forward;
        }

        private const float ProjectileHeight = 1.1f;

        private readonly GameSession _session;
        private readonly LayerMask _worldMask;
        private readonly List<SkillProjectile> _projectiles = new List<SkillProjectile>();
        private readonly List<PendingArea> _areas = new List<PendingArea>();
        private readonly HashSet<BehaviourType> _reported = new HashSet<BehaviourType>();

        /// <summary>Creates the executor. <paramref name="worldMask"/> holds the colliders that stop projectiles.</summary>
        public SkillExecutor(GameSession session, LayerMask worldMask)
        {
            _session = session;
            _worldMask = worldMask;
        }

        /// <summary>Projectiles in flight.</summary>
        public IReadOnlyList<SkillProjectile> Projectiles => _projectiles;
        /// <summary>A projectile left the caster.</summary>
        public event Action<SkillProjectile> ProjectileSpawned;
        /// <summary>An area was placed and will strike after its delay.</summary>
        public event Action<SkillArea> AreaPlaced;
        /// <summary>A behaviour type the grey-box cannot play yet (raised once per type).</summary>
        public event Action<BehaviourType, string> Unsupported;

        /// <summary>Starts everything an activation spawns on cast.</summary>
        public void Execute(SkillActivation activation)
        {
            foreach (StatusApplication s in activation.SelfStatuses) _session.Statuses.Apply(_session.Player.Stats, s);
            Vector3 origin = activation.Origin.ToUnity(), target = activation.Target.ToUnity();
            Vector3 forward = Flat(target - origin);
            foreach (SpawnRequest spawn in activation.Spawns)
                if (spawn.Trigger == SpawnTrigger.OnCast || spawn.Trigger == SpawnTrigger.ChannelTick)
                    Spawn(activation, spawn, origin, target, forward);
        }

        /// <summary>Advances projectiles and delayed areas.</summary>
        public void Tick(float dt)
        {
            for (int i = 0; i < _areas.Count;)
            {
                PendingArea a = _areas[i];
                a.Remaining -= dt;
                if (a.Remaining > 0) { _areas[i++] = a; continue; }
                _areas.RemoveAt(i);
                Strike(a);
            }
            for (int i = _projectiles.Count - 1; i >= 0; i--)
            {
                Step(_projectiles[i], dt);
                if (_projectiles[i].Done) _projectiles.RemoveAt(i);
            }
        }

        private void Spawn(SkillActivation activation, SpawnRequest spawn, Vector3 origin, Vector3 target, Vector3 forward)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            switch (spawn.Type)
            {
                case BehaviourType.Projectile:
                    for (int i = 0; i < b.Count; i++)
                    {
                        float angle = b.Count > 1 ? Mathf.Lerp(-0.5f, 0.5f, i / (float)(b.Count - 1)) * (float)b.SpreadDeg : 0;
                        var p = new SkillProjectile
                        {
                            Activation = activation, Spawn = spawn, Direction = Quaternion.Euler(0, angle, 0) * forward,
                            Position = origin + Vector3.up * ProjectileHeight, PierceLeft = b.Pierce < 0 ? int.MaxValue : b.Pierce,
                        };
                        _projectiles.Add(p);
                        ProjectileSpawned?.Invoke(p);
                    }
                    break;
                case BehaviourType.Area:
                case BehaviourType.MeleeArc:
                    Vector3 center = spawn.Type == BehaviourType.MeleeArc ? origin : AnchorPoint(spawn, origin, target, forward);
                    var area = new PendingArea
                    {
                        Remaining = spawn.DelayS + b.HitAtS, Activation = activation, Spawn = spawn, Center = center, Forward = forward,
                    };
                    AreaPlaced?.Invoke(new SkillArea { Center = center, Radius = AreaReach(b), Delay = (float)area.Remaining, RiteId = activation.RiteId });
                    if (area.Remaining > 0) _areas.Add(area);
                    else Strike(area);
                    break;
                default:
                    if (_reported.Add(spawn.Type)) Unsupported?.Invoke(spawn.Type, activation.RiteId);
                    break;
            }
        }

        private static Vector3 AnchorPoint(SpawnRequest spawn, Vector3 origin, Vector3 target, Vector3 forward)
        {
            switch (spawn.Anchor)
            {
                case "cursor":
                case "impact": return target;
                case "self_forward": return origin + forward * (float)(spawn.Behaviour.Def.OffsetM ?? 0);
                default: return origin;
            }
        }

        private static float AreaReach(ResolvedBehaviour b) =>
            (float)(b.RadiusM > 0 ? b.RadiusM : b.LengthM > 0 ? b.LengthM : b.RangeM);

        private void Strike(in PendingArea a)
        {
            ResolvedBehaviour b = a.Spawn.Behaviour;
            float reach = AreaReach(b);
            bool cone = a.Spawn.Type == BehaviourType.MeleeArc || b.Shape == "cone";
            int left = b.Def.MaxTargets.HasValue ? (int)b.Def.MaxTargets.Value : int.MaxValue;
            foreach (AiAgent agent in Targets())
            {
                if (left == 0) break;
                Vector3 to = Flat3(agent.Position.ToUnity() - a.Center);
                if (to.magnitude > reach + BodyRadius(agent)) continue;
                if (cone && to.sqrMagnitude > 0.01f && Vector3.Angle(a.Forward, to) > b.AngleDeg / 2) continue;
                left--;
                Contact(a.Activation, a.Spawn, agent);
            }
        }

        private void Step(SkillProjectile p, float dt)
        {
            ResolvedBehaviour b = p.Spawn.Behaviour;
            float step = Mathf.Min((float)b.SpeedMps * dt, (float)b.RangeM - p.Travelled);
            bool wall = Physics.Raycast(p.Position, p.Direction, out RaycastHit hit, step, _worldMask, QueryTriggerInteraction.Ignore);
            if (wall) step = hit.distance;
            Position3 from = p.Position.ToCore(), to = (p.Position + p.Direction * step).ToCore();
            foreach (AiAgent agent in Targets())
            {
                if (p.Hit.Contains(agent) || AiMath.DistToSegment(agent.Position, from, to) > b.HitRadiusM + BodyRadius(agent)) continue;
                p.Hit.Add(agent);
                Contact(p.Activation, p.Spawn, agent);
                if (p.PierceLeft-- > 0) continue;
                p.Position = new Vector3(agent.Position.X, p.Position.y, agent.Position.Z);
                Land(p);
                return;
            }
            p.Position += p.Direction * step;
            p.Travelled += step;
            if (wall || p.Travelled >= b.RangeM - 1e-3) Land(p);
        }

        private void Land(SkillProjectile p)
        {
            p.Done = true;
            Vector3 ground = new Vector3(p.Position.x, 0, p.Position.z);
            foreach (SpawnRequest s in p.Activation.Spawns)
                if (s.Trigger == SpawnTrigger.OnLand && s.ParentId == p.Spawn.Behaviour.Id)
                    Spawn(p.Activation, s, ground, ground, p.Direction);
        }

        private void Contact(SkillActivation activation, SpawnRequest spawn, AiAgent agent)
        {
            if (spawn.Hit != null) _session.HitMonster(spawn.Hit, activation.Slot, agent);
            _session.ApplyStatus(spawn.Status, agent);
        }

        // A copy, because a kill can add agents (death spawns) while we iterate.
        private List<AiAgent> Targets()
        {
            var list = new List<AiAgent>();
            foreach (AiAgent a in _session.Director.Agents)
                if (a.Monster.IsAlive && !a.IsDespawned && a.Intent.Visible) list.Add(a);
            return list;
        }

        /// <summary>Body radius used for contacts, from the enemy's size in data.</summary>
        public static float BodyRadius(AiAgent agent) => Mathf.Clamp((float)(agent.Profile.Enemy.SizeM ?? 1.8) * 0.22f, 0.15f, 1.2f);

        private static Vector3 Flat3(Vector3 v) => new Vector3(v.x, 0, v.z);

        private static Vector3 Flat(Vector3 v)
        {
            v.y = 0;
            return v.sqrMagnitude < 1e-6f ? Vector3.forward : v.normalized;
        }
    }
}

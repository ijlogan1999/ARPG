using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    /// <summary>
    /// Plays every Rite in the level: turns <see cref="SkillActivation"/> spawns into projectiles, areas, zones, traps,
    /// totems, servitors and dashes, moves them, finds who they touch and resolves the hits through the session.
    /// Engine-free: walls and walkable ground come from <see cref="ISkillWorld"/>, bodies are circles on the ground.
    /// </summary>
    public sealed partial class RiteExecutor
    {
        /// <summary>Slow (fraction) of standing in chilling ground.</summary>
        public const double GroundChillSlow = 0.15;
        /// <summary>Delay between the blasts of a trap chain (s).</summary>
        public const double ChainFuse = 0.15;
        /// <summary>Distance kept from a wall at the end of a dash (m).</summary>
        public const double WallClearance = 0.5;

        private const double DefaultChainRadius = 6, DefaultTick = 0.5, LobHeight = 3, KnockupStagger = 0.5;
        private static readonly Position3 North = new Position3(0, 0, 1);

        private readonly GameSession _session;
        private readonly ISkillWorld _world;
        private readonly List<RiteProjectile> _projectiles = new List<RiteProjectile>();
        private readonly List<RiteArea> _areas = new List<RiteArea>();
        private readonly List<RiteBarrage> _barrages = new List<RiteBarrage>();
        private readonly List<RiteZone> _zones = new List<RiteZone>();
        private readonly List<RiteTrap> _traps = new List<RiteTrap>();
        private readonly List<RiteLight> _lights = new List<RiteLight>();
        private readonly List<(SkillActivation activation, SpawnRequest spawn)> _wards = new List<(SkillActivation, SpawnRequest)>();
        private RiteDash _dash;

        internal RiteExecutor(GameSession session, ISkillWorld world)
        {
            _session = session;
            _world = world ?? throw new ArgumentNullException(nameof(world));
        }

        /// <summary>Projectiles in flight.</summary>
        public IReadOnlyList<RiteProjectile> Projectiles => _projectiles;
        /// <summary>Areas waiting to strike.</summary>
        public IReadOnlyList<RiteArea> Areas => _areas;
        /// <summary>Lasting ground effects.</summary>
        public IReadOnlyList<RiteZone> Zones => _zones;
        /// <summary>Traps on the ground.</summary>
        public IReadOnlyList<RiteTrap> Traps => _traps;
        /// <summary>Lights left by Inscribed shots.</summary>
        public IReadOnlyList<RiteLight> Lights => _lights;
        /// <summary>The movement Rite in progress, or null.</summary>
        public RiteDash Dash => _dash;

        /// <summary>A projectile, area, zone, trap, barrage, light or dash appeared.</summary>
        public event Action<RiteObject> Spawned;
        /// <summary>An area struck.</summary>
        public event Action<RiteArea> Struck;
        /// <summary>The player's body must be placed here at once (blink).</summary>
        public event Action<Position3> PlayerTeleported;

        /// <summary>
        /// Starts everything an activation spawns on cast. <paramref name="elapsedInUse"/> is the part of the use time that
        /// has already passed at the commit, so hit times inside the animation (<c>hit_at_s</c>) stay true.
        /// </summary>
        public void Execute(SkillActivation activation, double elapsedInUse = 0)
        {
            foreach (StatusApplication s in activation.SelfStatuses) ApplySelf(s);
            if (activation.SanityRestore > 0) _session.Player.SanitySystem.Restore(activation.SanityRestore, 100, activation.RiteId);
            Position3 origin = activation.Origin, target = activation.Target;
            Position3 forward = AiMath.Dist(origin, target) > 1e-3 ? AiMath.Dir(origin, target) : _session.PlayerForward;
            if (activation.LightPoolRadiusM > 0)
                Add(_lights, new RiteLight { Radius = activation.LightPoolRadiusM, Remaining = activation.LightPoolDurationS }, activation, null, target);

            // Movement first: other spawns may refer to its destination.
            if (!activation.IsEcho)
                foreach (SpawnRequest s in activation.Spawns)
                    if (s.Type == BehaviourType.Dash && s.Trigger == SpawnTrigger.OnCast) target = StartDash(activation, s, origin, target, forward);
            foreach (SpawnRequest s in activation.Spawns)
            {
                if (s.Type == BehaviourType.Dash) continue;
                if (s.Trigger == SpawnTrigger.OnBuffBroken)
                {
                    _wards.RemoveAll(w => w.activation.RiteId == activation.RiteId);
                    _wards.Add((activation, s));
                }
                if (s.Trigger != SpawnTrigger.OnCast && s.Trigger != SpawnTrigger.ChannelTick) continue;
                double delay = s.DelayS + Math.Max(0, s.Behaviour.HitAtS - elapsedInUse);
                Place(activation, s, AnchorPoint(s, origin, target, forward), origin, forward, delay, 1);
            }
        }

        /// <summary>Advances every live object by <paramref name="dt"/> seconds.</summary>
        public void Tick(double dt)
        {
            if (dt <= 0) return;
            TickDash(dt);
            for (int i = 0; i < _areas.Count; i++) if ((_areas[i].Remaining -= dt) <= 1e-9) Strike(_areas[i]);
            for (int i = 0; i < _projectiles.Count; i++) if (!_projectiles[i].Done) Step(_projectiles[i], dt);
            for (int i = 0; i < _barrages.Count; i++) TickBarrage(_barrages[i], dt);
            for (int i = 0; i < _zones.Count; i++) if (!_zones[i].Done) TickZone(_zones[i], dt);
            for (int i = 0; i < _traps.Count; i++) if (!_traps[i].Done) TickTrap(_traps[i], dt);
            foreach (RiteLight l in _lights) l.Done |= (l.Remaining -= dt) <= 0;
            TickTestify(dt);
            TickWards();
            TickAllies(dt);
            TickMarks(dt);
            _areas.RemoveAll(IsDone);
            _projectiles.RemoveAll(IsDone);
            _barrages.RemoveAll(IsDone);
            _zones.RemoveAll(IsDone);
            _traps.RemoveAll(IsDone);
            _lights.RemoveAll(IsDone);
        }

        /// <summary>Removes everything (player death, zone change).</summary>
        public void Clear()
        {
            Finish(_areas);
            Finish(_projectiles);
            Finish(_barrages);
            Finish(_zones);
            Finish(_traps);
            Finish(_lights);
            foreach (RiteAlly a in _allies) a.Done = true;
            _allies.Clear();
            _wards.Clear();
            if (_dash != null) _dash.Done = true;
            _dash = null;
            _testify = null;
        }

        private static void Finish<T>(List<T> list) where T : RiteObject
        {
            foreach (T o in list) o.Done = true;
            list.Clear();
        }

        private static bool IsDone(RiteObject o) => o.Done;

        // ================================================================== placing

        private T Add<T>(List<T> list, T obj, SkillActivation activation, SpawnRequest spawn, Position3 position) where T : RiteObject
        {
            obj.Activation = activation;
            obj.Spawn = spawn;
            obj.Position = position;
            list?.Add(obj);
            Spawned?.Invoke(obj);
            return obj;
        }

        // point: where the effect sits; from: where projectiles start.
        private void Place(SkillActivation activation, SpawnRequest spawn, Position3 point, Position3 from, Position3 forward, double delay, double more)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            switch (spawn.Type)
            {
                case BehaviourType.Projectile:
                    Launch(activation, spawn, point, from, forward, more);
                    break;
                case BehaviourType.Area when b.Def.Subtype == "barrage":
                    Add(_barrages, new RiteBarrage
                    {
                        Radius = b.RadiusM, Remaining = b.DurationS, StrikesLeft = b.Strikes, Interval = b.DurationS / Math.Max(1, b.Strikes),
                    }, activation, spawn, point);
                    break;
                case BehaviourType.Area:
                case BehaviourType.MeleeArc:
                case BehaviourType.Curse:
                    PlaceArea(activation, spawn, point, forward, delay, more);
                    break;
                case BehaviourType.GroundEffect:
                    PlaceZone(activation, spawn, point, b.RadiusM, b.DurationS, false);
                    break;
                case BehaviourType.Trap:
                    Add(_traps, new RiteTrap
                    {
                        ArmLeft = (b.Def.ThrowFlightS ?? 0) + (b.Def.ArmTimeS ?? 0), Remaining = b.DurationS, TriggerRadius = b.Def.TriggerRadiusM ?? 1.5,
                    }, activation, spawn, _world.Walkable(from, point));
                    Limit(_traps, activation.RiteId, b.MaxInstances);
                    break;
                case BehaviourType.Totem:
                case BehaviourType.Summon:
                    Summon(activation, spawn, point);
                    break;
            }
        }

        private void PlaceArea(SkillActivation activation, SpawnRequest spawn, Position3 point, Position3 forward, double delay, double more, double radius = 0)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            bool arc = spawn.Type == BehaviourType.MeleeArc;
            var area = new RiteArea
            {
                Shape = arc || b.Shape == "cone" ? RiteShape.Cone : b.Shape == "line" ? RiteShape.Line : RiteShape.Circle,
                Forward = forward, AngleDeg = b.AngleDeg, WidthM = b.WidthM, DelayS = delay, Remaining = delay, More = more,
            };
            area.Reach = radius > 0 ? radius : arc ? b.RangeM : area.Shape == RiteShape.Circle ? b.RadiusM : b.LengthM;
            Add(_areas, area, activation, spawn, point);
            if (delay <= 0) Strike(area);
        }

        private void PlaceZone(SkillActivation activation, SpawnRequest spawn, Position3 point, double radius, double duration, bool offspring)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            double tick = b.TickS > 0 ? b.TickS : DefaultTick;
            Add(_zones, new RiteZone
            {
                Radius = radius, Remaining = duration, TickS = tick, NextTick = tick, Offspring = offspring,
                SeekMps = activation.Skill.Op("ground_effect_seek_mps")?.Value ?? 0,
                Ailment = activation.Skill.Payload(b.PayloadId)?.Def.GroundEffect?.AppliesAilment,
            }, activation, spawn, point);
            if (!offspring) Limit(_zones, activation.RiteId, b.MaxInstances);
        }

        private static void Limit<T>(List<T> list, string riteId, int max) where T : RiteObject
        {
            if (max <= 0) return;
            int live = 0;
            for (int i = list.Count - 1; i >= 0; i--)
                if (!list[i].Done && list[i].RiteId == riteId && !(list[i] is RiteZone z && z.Offspring) && ++live > max) list[i].Done = true;
        }

        private static Position3 AnchorPoint(SpawnRequest spawn, Position3 origin, Position3 target, Position3 forward)
        {
            if (spawn.Type == BehaviourType.MeleeArc) return origin;
            switch (spawn.Anchor)
            {
                case "self":
                case "origin": return origin;
                case "self_forward": return AiMath.Offset(origin, forward, spawn.Behaviour.Def.OffsetM ?? 0);
                default: return target;
            }
        }

        // Spawns that follow another one (on land, on end, on trigger), placed where that one ended.
        private void Follow(SkillActivation activation, string parentId, SpawnTrigger trigger, Position3 point, Position3 forward, double more = 1)
        {
            foreach (SpawnRequest s in activation.Spawns)
                if (s.Trigger == trigger && s.ParentId == parentId) Place(activation, s, point, point, forward, s.DelayS, more);
        }

        // ================================================================== areas

        private void Strike(RiteArea a)
        {
            if (a.Done) return;
            a.Done = true;
            a.Remaining = 0;
            ResolvedBehaviour b = a.Spawn.Behaviour;
            var hit = new List<AiAgent>();
            foreach (AiAgent t in Targets()) if (a.Contains(t.BodyPoint(a.Position), BodyRadius(t))) hit.Add(t);
            if (a.Spawn.Type == BehaviourType.MeleeArc && b.Def.MaxTargets is double max && max > 0 && hit.Count > max)
            {
                hit.Sort((x, y) => AiMath.Dist(a.Position, x.Position).CompareTo(AiMath.Dist(a.Position, y.Position)));
                hit.RemoveRange((int)max, hit.Count - (int)max);
            }
            foreach (AiAgent t in hit) Contact(a.Activation, a.Spawn, t, a.Position, a.More);
            if (hit.Count > 0 && a.Spawn.Hit != null && a.Activation.Skill.Tags.Satisfies(SkillTags.Melee)) _session.Skills.Fervour?.OnMeleeAttackHit(hit.Count);
            if (a.Spawn.Hit != null) _session.HitBreakables(a.Contains);
            Struck?.Invoke(a);
            if (a.Spawn.Trigger != SpawnTrigger.OnEnd) Follow(a.Activation, b.Id, SpawnTrigger.OnEnd, a.Position, a.Forward);
        }

        private void TickBarrage(RiteBarrage b, double dt)
        {
            SkillInstance skill = b.Activation.Skill;
            if (skill.HasOp("area_follows"))
            {
                AiAgent lead = Nearest(b.Position, b.Radius, t => t.Monster.Rarity >= MonsterRarity.Rare);
                if (lead != null) b.Position = lead.Position;
            }
            b.Remaining -= dt;
            b.NextStrike -= dt;
            while (b.NextStrike <= 0 && b.StrikesLeft > 0)
            {
                b.NextStrike += b.Interval;
                b.StrikesLeft--;
                Position3 at = StrikePoint(b, skill.Op("direct_target_chance_pct")?.Value ?? 0);
                PlaceArea(b.Activation, b.Spawn, at, North, b.Spawn.Behaviour.Def.StrikeWarningS ?? 0, 1, b.Spawn.Behaviour.StrikeRadiusM);
            }
            if (b.StrikesLeft <= 0) b.Done = true;
        }

        // random_weighted_to_enemies: half of the strikes fall near an enemy inside the area, the rest anywhere in it.
        private Position3 StrikePoint(RiteBarrage b, double directPct)
        {
            var inside = new List<AiAgent>();
            foreach (AiAgent t in Targets()) if (AiMath.Dist(b.Position, t.Position) <= b.Radius) inside.Add(t);
            Rng.IRandom rng = _session.CombatRng;
            Position3 anyway = AiMath.Rotate(North, rng.Range(0, 360));
            if (inside.Count > 0)
            {
                Position3 enemy = inside[rng.NextInt(0, inside.Count)].Position;
                if (rng.ChancePct(directPct)) return enemy;
                if (rng.ChancePct(50)) return AiMath.Offset(enemy, anyway, rng.Range(0, 1));
            }
            return AiMath.Offset(b.Position, anyway, b.Radius * Math.Sqrt(rng.NextDouble()));
        }

        // ================================================================== zones

        private void TickZone(RiteZone z, double dt)
        {
            if (z.SeekMps > 0)
            {
                AiAgent near = Nearest(z.Position, double.MaxValue, _ => true);
                if (near != null) z.Position = AiMath.MoveToward(z.Position, near.Position, z.SeekMps * dt);
            }
            z.Remaining -= dt;
            z.NextTick -= dt;
            if (z.NextTick <= 1e-9)
            {
                z.NextTick += z.TickS;
                foreach (AiAgent t in Targets())
                    if (Inside(z, t) && Strongest(z.RiteId, t) == z) TouchGround(z, t);
                z.Pulled = true;
            }
            if (z.Remaining <= 1e-9) z.Done = true;
        }

        private static bool Inside(RiteZone z, AiAgent t) => AiMath.Dist(z.Position, t.BodyPoint(z.Position)) <= z.Radius + BodyRadius(t);

        // Overlapping zones of one Rite do not stack: the strongest (then the oldest) counts.
        private RiteZone Strongest(string riteId, AiAgent t)
        {
            RiteZone best = null;
            foreach (RiteZone z in _zones)
                if (!z.Done && z.RiteId == riteId && Inside(z, t) && (best == null || Strength(z) > Strength(best))) best = z;
            return best;
        }

        private static double Strength(RiteZone z) => z.Spawn.Hit == null ? 0 : z.Spawn.Hit.DotPerSecond.Total * z.Spawn.Hit.MoreMultiplier;

        private void TouchGround(RiteZone z, AiAgent t)
        {
            if (z.Ailment != null)
                _session.Combat.Ailments.Apply(_session.Player, t.Monster, GameIds.ParseAilment(z.Ailment), GroundChillSlow, z.TickS * 2);
            HitTemplate hit = z.Spawn.Hit;
            if (hit == null) return;
            if (hit.PullM > 0 && !z.Pulled) Pull(t, z.Position, hit.PullM);
            Wither(z, t);
            if (hit.IsDot) _session.DotMonster(hit, z.TickS, t);
        }

        // ================================================================== traps

        private void TickTrap(RiteTrap t, double dt)
        {
            if (t.Fuse >= 0)
            {
                if ((t.Fuse -= dt) <= 0) Detonate(t);
                return;
            }
            if (t.ArmLeft > 0) { t.ArmLeft -= dt; return; }
            if ((t.Remaining -= dt) <= 0) { t.Done = true; return; }
            foreach (AiAgent a in Targets())
                if (AiMath.Dist(t.Position, a.BodyPoint(t.Position)) <= t.TriggerRadius + BodyRadius(a)) { Detonate(t); return; }
        }

        private void Detonate(RiteTrap t)
        {
            t.Done = true;
            SkillInstance skill = t.Activation.Skill;
            PlaceArea(t.Activation, t.Spawn, t.Position, North, 0, t.More, t.Spawn.Behaviour.RadiusM);
            Follow(t.Activation, t.Spawn.Behaviour.Id, SpawnTrigger.OnTrigger, t.Position, North, t.More);
            double chain = skill.Op("chain_detonate_radius_m")?.Value ?? 0;
            if (chain <= 0) return;
            foreach (RiteTrap other in _traps)
            {
                if (other.Done || other.Fuse >= 0 || other.RiteId != t.RiteId || AiMath.Dist(other.Position, t.Position) > chain) continue;
                other.Fuse = ChainFuse;
                other.More = t.More * (1 + (skill.Op("chain_more_damage_pct")?.Value ?? 0) / 100.0);
            }
        }

        // ================================================================== dashes

        private Position3 StartDash(SkillActivation activation, SpawnRequest spawn, Position3 origin, Position3 target, Position3 forward)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            bool back = b.Def.Mode == "leap_back";
            Position3 dir = back ? new Position3(-forward.X, 0, -forward.Z) : forward;
            double distance = back ? b.RangeM : Math.Min(b.RangeM, AiMath.Dist(origin, target));
            if (_world.TryHitWall(origin, dir, distance + WallClearance, out double wall)) distance = Math.Max(0, wall - WallClearance);
            Position3 to = _world.Walkable(origin, AiMath.Offset(origin, dir, distance));
            double time = b.Def.Mode == "blink" ? 0 : b.Def.AirTimeS ?? b.Def.DurationS ?? 0.3;
            var dash = new RiteDash { Target = to, DurationS = time, Remaining = time, Airborne = b.Def.Mode == "leap" };
            if (time > 0) dash.Velocity = new Position3((float)((to.X - origin.X) / time), 0, (float)((to.Z - origin.Z) / time));
            Add(null, dash, activation, spawn, origin);
            // A dash back away from the target keeps the shot aimed at the target.
            if (time > 0) { _dash = dash; return back ? target : to; }
            dash.Done = true;
            _session.Player.SetPosition(to);
            PlayerTeleported?.Invoke(to);
            Follow(activation, b.Id, SpawnTrigger.OnLand, to, forward);
            return to;
        }

        private void TickDash(double dt)
        {
            if (_dash == null) return;
            RiteDash d = _dash;
            if (!_session.Player.IsAlive) { d.Done = true; _dash = null; return; }
            if ((d.Remaining -= dt) > 1e-9) return;
            d.Done = true;
            _dash = null;
            bool moved = Math.Abs(d.Velocity.X) + Math.Abs(d.Velocity.Z) > 1e-3;
            Follow(d.Activation, d.Spawn.Behaviour.Id, SpawnTrigger.OnLand, _session.Player.Position, moved ? AiMath.Dir(default, d.Velocity) : _session.PlayerForward);
        }

        // ================================================================== contacts

        /// <summary>Body radius used for contacts (m), from the enemy's size in data.</summary>
        public static double BodyRadius(AiAgent agent) => Math.Max(0.15, Math.Min(1.2, (agent.Profile.Enemy.SizeM ?? 1.8) * 0.22));

        // A copy, because a kill can add agents (death spawns) while we iterate.
        private List<AiAgent> Targets()
        {
            var list = new List<AiAgent>();
            foreach (AiAgent a in _session.Director.Agents)
                if (a.Monster.IsAlive && !a.IsDespawned && a.Intent.Visible) list.Add(a);
            return list;
        }

        private AiAgent Nearest(Position3 from, double radius, Func<AiAgent, bool> filter)
        {
            AiAgent best = null;
            double bestDistance = radius;
            foreach (AiAgent a in Targets())
            {
                if (a.IsDisguised) continue; // no help with aiming at what pretends to be a thing
                double d = AiMath.Dist(from, a.Position);
                if (d <= bestDistance && filter(a)) { best = a; bestDistance = d; }
            }
            return best;
        }

        private void Contact(SkillActivation activation, SpawnRequest spawn, AiAgent target, Position3 centre, double more)
        {
            HitTemplate hit = spawn.Hit;
            if (hit != null && Damages(hit))
            {
                HitTemplate scaled = hit;
                if (more != 1) { scaled = hit.Clone(); scaled.MoreMultiplier *= more; }
                if (_session.HitMonster(scaled, activation.Slot, target).Ignored) return;
            }
            if (!target.Monster.IsAlive) return;
            if (hit != null) Shove(hit, target, centre);
            ApplyStatus(activation, spawn.Status, target);
            if (hit != null) ApplyStatus(activation, hit.OnHitStatus, target);
        }

        private static bool Damages(HitTemplate t)
        {
            if (t.IsDot) return false;
            if (t.DamageMax.Total > 0 || (t.Kind == PayloadKind.Attack && t.DamageEffectiveness > 0)) return true;
            foreach (double c in t.AilmentChancePct) if (c > 0) return true;
            return false;
        }

        // Knockback, pull, knock-up, stun and guaranteed stagger. Bosses only take the stagger build-up.
        private void Shove(HitTemplate hit, AiAgent target, Position3 centre)
        {
            if (target.Monster.Rarity == MonsterRarity.Boss) return;
            if (hit.KnockbackM > 0) Push(target, hit.KnockbackM);
            if (hit.PullM > 0) Pull(target, centre, hit.PullM);
            if (hit.GuaranteedStaggerNonBoss) target.ForceStagger(0);
            double hold = Math.Max(hit.StunS, hit.Knockup && !target.Monster.IsStaggerImmune ? KnockupStagger : 0);
            if (hold > 0) target.ForceStagger(hold);
        }

        /// <summary>
        /// How far a combo step carries the player forward (m): its lunge, cut short at arm's length from the first living
        /// enemy ahead. 0 without a lunge.
        /// </summary>
        public double LungeDistance(SkillInstance skill)
        {
            double lunge = skill?.Combo?.LungeM ?? 0;
            if (lunge <= 0) return 0;
            Position3 player = _session.Player.Position, forward = _session.PlayerForward;
            double stop = _session.Db.Constants.Movement.SkillTimeline.LungeStopM;
            foreach (AiAgent a in _session.Director.Agents)
            {
                if (!a.Monster.IsAlive || a.IsDisguised) continue;
                double dx = a.Position.X - player.X, dz = a.Position.Z - player.Z;
                double ahead = dx * forward.X + dz * forward.Z, aside = Math.Abs(dx * forward.Z - dz * forward.X);
                if (ahead > 0 && aside < stop) lunge = Math.Min(lunge, Math.Max(0, ahead - stop));
            }
            return lunge;
        }

        internal void Push(AiAgent target, double distance)
        {
            Position3 player = _session.Player.Position;
            target.AddPush(AiMath.Offset(default, AiMath.Dist(player, target.Position) > 1e-3 ? AiMath.Dir(player, target.Position) : _session.PlayerForward, distance));
        }

        private static void Pull(AiAgent target, Position3 centre, double distance)
        {
            double d = AiMath.Dist(target.Position, centre);
            if (d > 1e-3) target.AddPush(AiMath.Offset(default, AiMath.Dir(target.Position, centre), Math.Min(distance, d)));
        }
    }
}

using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;

namespace DrownedStar.Core.Session
{
    public sealed partial class RiteExecutor
    {
        private const double CatchRadius = 0.5;

        private void Launch(SkillActivation activation, SpawnRequest spawn, Position3 point, Position3 from, Position3 forward, double more)
        {
            ResolvedBehaviour b = spawn.Behaviour;
            var volley = new Volley();
            bool lobbed = b.Def.Subtype == "lobbed";
            for (int i = 0; i < b.Count; i++)
            {
                double angle = 0;
                if (b.Count > 1) angle = b.SpreadDeg >= 360 ? 360.0 * i / b.Count : (i / (b.Count - 1.0) - 0.5) * b.SpreadDeg;
                else if (spawn.Trigger == SpawnTrigger.ChannelTick) angle = _session.CombatRng.Range(-0.5, 0.5) * b.SpreadDeg; // automatic fire scatters
                var p = new RiteProjectile
                {
                    Direction = AiMath.Rotate(forward, lobbed ? 0 : angle), Volley = volley, More = more,
                    PierceLeft = b.Pierce < 0 ? int.MaxValue : b.Pierce, ChainLeft = b.Chain, From = from,
                };
                if (lobbed)
                {
                    p.FlightTotal = p.FlightLeft = b.Def.FlightTimeS ?? 0.6;
                    p.To = AiMath.Offset(point, AiMath.Perp(forward), i * b.LobOffsetM);
                }
                Add(_projectiles, p, activation, spawn, from);
            }
        }

        private void Step(RiteProjectile p, double dt)
        {
            if (p.FlightTotal > 0) { StepLob(p, dt); return; }
            ResolvedBehaviour b = p.Spawn.Behaviour;
            double left = b.SpeedMps * dt;
            bool wall = false;
            if (p.Returning)
            {
                if (AiMath.Dist(p.Position, _session.Player.Position) <= left + CatchRadius) { p.Done = true; return; }
                p.Direction = AiMath.Dir(p.Position, _session.Player.Position);
            }
            else
            {
                left = Math.Min(left, b.RangeM - p.Travelled);
                wall = _world.TryHitWall(p.Position, p.Direction, left, out double clear);
                if (wall) left = clear;
            }

            Position3 to = AiMath.Offset(p.Position, p.Direction, left);
            if (p.Spawn.Hit != null) _session.HitBreakables(p.Position, to, b.HitRadiusM);
            foreach (AiAgent t in Along(p, to, b.HitRadiusM))
            {
                if (!t.Monster.IsAlive || !p.Touched.Add(t)) continue;
                p.Volley.Hits.TryGetValue(t, out int before);
                // The projectiles of one volley share their targets, unless the Rite says otherwise (coach gun pellets).
                if (before > 0 && !p.Returning && b.Def.SameTargetMultiHit != true) continue;
                p.Volley.Hits[t] = before + 1;
                Impact(p, t);
                if (b.Def.Knockback != null && before + 1 == (int)b.Def.Knockback.MinHits && t.Monster.IsAlive) Push(t, b.Def.Knockback.DistanceM);
                if (p.PierceLeft-- > 0) continue;
                p.Position = t.Position;
                if (!TryChain(p)) Land(p, t);
                return;
            }
            p.Position = to;
            p.Travelled += left;
            if (p.Returning || (!wall && p.Travelled < b.RangeM - 1e-6)) return;
            if (b.Def.Subtype != "returning") { Land(p, null); return; }
            p.Returning = true;
            p.Touched.Clear();
        }

        // Enemies the segment touches, nearest first.
        private List<AiAgent> Along(RiteProjectile p, Position3 to, double radius)
        {
            var list = new List<AiAgent>();
            Position3 from = p.Position;
            foreach (AiAgent t in Targets())
                if (AiMath.DistToSegment(t.BodyPoint(from), from, to) <= radius + BodyRadius(t) || AiMath.DistToSegment(t.BodyPoint(to), from, to) <= radius + BodyRadius(t)) list.Add(t);
            if (list.Count > 1) list.Sort((x, y) => AiMath.Dist(from, x.Position).CompareTo(AiMath.Dist(from, y.Position)));
            return list;
        }

        private void Impact(RiteProjectile p, AiAgent target)
        {
            Contact(p.Activation, p.Spawn, target, p.Position, p.More);
            double pull = p.Returning ? p.Activation.Skill.Op("on_return_hit_pull_m")?.Value ?? 0 : 0;
            if (pull > 0 && target.Monster.IsAlive) Pull(target, _session.Player.Position, pull);
        }

        private bool TryChain(RiteProjectile p)
        {
            if (p.ChainLeft <= 0) return false;
            double radius = p.Spawn.Behaviour.ChainRadiusM > 0 ? p.Spawn.Behaviour.ChainRadiusM : DefaultChainRadius;
            AiAgent next = Nearest(p.Position, radius, t => !p.Touched.Contains(t)
                && !_world.TryHitWall(p.Position, AiMath.Dir(p.Position, t.Position), AiMath.Dist(p.Position, t.Position), out _));
            if (next == null) return false;
            p.ChainLeft--;
            p.PierceLeft = 0;
            p.Travelled = 0;
            p.Direction = AiMath.Dir(p.Position, next.Position);
            return true;
        }

        private void StepLob(RiteProjectile p, double dt)
        {
            p.FlightLeft = Math.Max(0, p.FlightLeft - dt);
            double f = 1 - p.FlightLeft / p.FlightTotal;
            p.Position = new Position3((float)(p.From.X + (p.To.X - p.From.X) * f), (float)(p.From.Y + (p.To.Y - p.From.Y) * f), (float)(p.From.Z + (p.To.Z - p.From.Z) * f));
            p.Height = RiteProjectile.StraightHeight * (1 - f) + 4 * (p.Spawn.Behaviour.Def.ArcHeightM ?? LobHeight) * f * (1 - f);
            if (p.FlightLeft <= 0) Land(p, null);
        }

        private void Land(RiteProjectile p, AiAgent direct)
        {
            p.Done = true;
            HitTemplate hit = p.Spawn.Hit;
            if (hit != null) _session.HitBreakables(p.Position, p.Position, Math.Max(0, hit.ImpactRadiusM));
            if (hit != null && hit.ImpactRadiusM > 0)
                foreach (AiAgent t in Targets())
                    if (t != direct && AiMath.Dist(t.BodyPoint(p.Position), p.Position) <= hit.ImpactRadiusM + BodyRadius(t)) Contact(p.Activation, p.Spawn, t, p.Position, p.More);
            Follow(p.Activation, p.Spawn.Behaviour.Id, SpawnTrigger.OnLand, p.Position, p.Direction, p.More);
        }
    }
}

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
        private const double MarkCheck = 0.5;
        private readonly Dictionary<AiAgent, (double exposure, double until)> _withering = new Dictionary<AiAgent, (double, double)>();
        private readonly Dictionary<string, (double spread, double jump)> _onDeath = new Dictionary<string, (double, double)>();
        private double _markCheck;

        // ================================================================== self

        private void ApplySelf(StatusApplication s)
        {
            var player = _session.Player;
            if (s.WardAmount > 0)
            {
                // The ward stands on top of the player's own: extra room that leaves with the status.
                s = s.Clone();
                s.Mods.Add(new StatModifier("max_ward", ModifierKind.Flat, s.WardAmount, s.StatusId));
            }
            _session.Statuses.Apply(player.Stats, s);
            player.SyncPools();
            if (s.WardAmount > 0) player.Ward.Add(s.WardAmount);
        }

        // A ward buff breaks when damage eats the whole ward; running out of time is not a break.
        private void TickWards()
        {
            var player = _session.Player;
            for (int i = _wards.Count - 1; i >= 0; i--)
            {
                (SkillActivation activation, SpawnRequest spawn) = _wards[i];
                string status = activation.SelfStatuses.Count > 0 ? activation.SelfStatuses[0].StatusId : null;
                if (status == null || !_session.Statuses.IsActive(player.Stats, status)) { _wards.RemoveAt(i); continue; }
                if (!player.Ward.IsEmpty) continue;
                _wards.RemoveAt(i);
                _session.Statuses.Remove(player.Stats, status);
                Place(activation, spawn, player.Position, player.Position, _session.PlayerForward, 0, 1);
            }
        }

        // ================================================================== enemies

        private void ApplyStatus(SkillActivation activation, StatusApplication status, AiAgent target)
        {
            if (status == null) return;
            // affects: normal_magic limits the taunt, not the rest of the status (SKILLS, Tolling Bell).
            bool canTaunt = target.Monster.Rarity != MonsterRarity.Boss && (status.Affects != "normal_magic" || target.Monster.Rarity <= MonsterRarity.Magic);
            double taunt = status.TauntS > 0 ? status.TauntS : status.Mods.Exists(m => m.Stat == "taunted_to_owner") ? status.DurationS : 0;
            if (canTaunt && taunt > 0) target.Taunt(null, taunt);
            _onDeath[status.StatusId] = (activation.Skill.Op("on_kill_spread_radius_m")?.Value ?? 0, activation.Skill.Op("mark_jump_on_death_radius_m")?.Value ?? 0);
            _session.ApplyStatus(status, target);
        }

        // Withered: every second in the ground adds eldritch damage taken, up to the stack limit.
        private void Wither(RiteZone z, AiAgent t)
        {
            RitePayload payload = z.Activation.Skill.Payload(z.Spawn.Behaviour.PayloadId)?.Def;
            if (payload == null) return;
            double perSecond = 0, max = 0;
            foreach (StatMod m in payload.StatusMods)
            {
                if (m.Stat == "withered_eldritch_taken_pct_per_s") perSecond = m.Value;
                else if (m.Stat == "withered_max_stacks") max = m.Value;
            }
            if (perSecond <= 0) return;
            double now = _session.Director.Time;
            double exposure = (_withering.TryGetValue(t, out (double exposure, double until) w) && w.until >= now ? w.exposure : 0) + z.TickS;
            _withering[t] = (exposure, now + 1);
            double stacks = Math.Min(max, Math.Floor(exposure + 1e-9));
            if (stacks > 0) t.AddTimedModifier(new StatModifier("eldritch_damage_taken_pct", ModifierKind.Flat, perSecond * stacks, "status_withered"), 1);
        }

        // Dead Man's Mark at Mad: the marked enemy never loses its Dread.
        private void TickMarks(double dt)
        {
            if ((_markCheck -= dt) > 0) return;
            _markCheck = MarkCheck;
            foreach (AiAgent t in Targets())
                foreach (StatusApplication s in _session.Statuses.On(t.Monster.Stats))
                    if (s.PermanentAilment != null && !_session.Combat.Ailments.Has(t.Monster, GameIds.ParseAilment(s.PermanentAilment)))
                        _session.Combat.Ailments.Apply(_session.Player, t.Monster, GameIds.ParseAilment(s.PermanentAilment), 0, MarkCheck * 4);
        }

        /// <summary>A monster died: curses spread, marks jump and refund, blight grows. Called before its statuses are removed.</summary>
        internal void OnMonsterKilled(AiAgent victim)
        {
            var player = _session.Player;
            foreach (StatusApplication s in _session.Statuses.On(victim.Monster.Stats))
            {
                if (s.OnDeathWillRefund > 0) player.Will.Add(s.OnDeathWillRefund);
                if (s.OnDeathSanityRestore > 0) player.SanitySystem.Restore(s.OnDeathSanityRestore, 100, s.RiteId);
                if (!_onDeath.TryGetValue(s.StatusId, out (double spread, double jump) rule)) continue;
                if (rule.spread > 0)
                    foreach (AiAgent t in Targets())
                        if (t != victim && AiMath.Dist(t.Position, victim.Position) <= rule.spread) _session.ApplyStatus(s, t);
                if (rule.jump <= 0) continue;
                AiAgent next = Nearest(victim.Position, rule.jump, t => t != victim);
                if (next != null) _session.ApplyStatus(s, next);
            }
            _withering.Remove(victim);
            for (int i = 0; i < _zones.Count; i++)
            {
                RiteZone z = _zones[i];
                ActiveOp grow = z.Activation.Skill.Op("on_kill_spawn");
                if (z.Done || grow == null || !Inside(z, victim)) continue;
                PlaceZone(z.Activation, z.Spawn, victim.Position, grow.Param("radius_m"), grow.Param("duration_s"), true);
                return;
            }
        }
    }
}

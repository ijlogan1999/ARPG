using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using Newtonsoft.Json.Linq;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Runtime of the <c>monster_mods.json effects[]</c> on one agent (stats are applied by
    /// <c>Monster.ApplyMonsterMod</c>): death puddle and death burst (Hollow), regen when unhit (Many-Mouthed),
    /// water blink (Tidewalking), phantom on hit (Star-Marked), auras (Whispering, Lamp-Eater: exposed for the view
    /// and sanity), ally aura (Kindred: applied by <see cref="AiPack"/>).
    /// </summary>
    public sealed class AiModEffects
    {
        private readonly AiAgent _agent;
        private double _blinkTimer;
        private bool _blinkPending;
        private double _blinkTell;
        private Position3 _blinkTo;

        /// <summary>An aura carried by the agent.</summary>
        public struct Aura
        {
            /// <summary>Mod id.</summary>
            public string ModId;
            /// <summary>Radius in metres.</summary>
            public double Radius;
            /// <summary>Raw params.</summary>
            public JObject Params;
        }

        internal AiModEffects(AiAgent agent)
        {
            _agent = agent;
            foreach (MonsterModDef m in agent.Mods)
                foreach (MonsterModEffect e in m.Effects)
                {
                    switch (e.Effect)
                    {
                        case "aura": Auras.Add(new Aura { ModId = m.Id, Radius = Num(e, m, "radius_m"), Params = e.Params }); break;
                        case "ally_aura": KindredRadius = Num(e, m, "radius_m"); KindredDamagePct = Num(e, m, "damage_pct"); KindredMovePct = Num(e, m, "movement_speed_pct"); break;
                        case "regen_when_unhit": RegenPct = Num(e, m, "life_regen_pct"); RegenAfter = Num(e, m, "after_s"); break;
                        case "water_blink": BlinkInterval = Num(e, m, "interval_s"); BlinkDistance = Num(e, m, "max_distance_m"); BlinkTellS = Num(e, m, "tell_s"); break;
                        case "phantom_on_hit": PhantomOnHitPct = Num(e, m, "chance_pct"); break;
                        case "death_puddle": DeathPuddle = e; break;
                        case "death_burst": DeathBurst = BuildBurst(m, e); break;
                        default: throw new InvalidOperationException("monster_mods.json " + m.Id + ": effect '" + e.Effect + "' has no AI handler");
                    }
                }
        }

        /// <summary>Auras (Whispering sanity drain, Lamp-Eater light reduction): the view and sanity system read these.</summary>
        public readonly List<Aura> Auras = new List<Aura>();
        /// <summary>Kindred radius (0 = none).</summary>
        public double KindredRadius;
        /// <summary>Kindred damage bonus %.</summary>
        public double KindredDamagePct;
        /// <summary>Kindred movement bonus %.</summary>
        public double KindredMovePct;
        /// <summary>Regen % per second when unhit.</summary>
        public double RegenPct;
        /// <summary>Seconds unhit before regen.</summary>
        public double RegenAfter;
        /// <summary>Blink interval (0 = none).</summary>
        public double BlinkInterval;
        /// <summary>Blink distance.</summary>
        public double BlinkDistance;
        /// <summary>Blink ripple tell.</summary>
        public double BlinkTellS;
        /// <summary>Chance % to spawn a phantom copy when a hit lands.</summary>
        public double PhantomOnHitPct;
        /// <summary>Death puddle effect, or null.</summary>
        public MonsterModEffect DeathPuddle;
        /// <summary>Death burst attack, or null.</summary>
        public AiAttack DeathBurst;

        internal void Tick(double dt)
        {
            if (RegenPct > 0 && _agent.Monster.TimeSinceDamageTaken >= RegenAfter && !_agent.Monster.Life.IsFull)
                _agent.Monster.HealLife(_agent.Monster.Life.Max * RegenPct / 100.0 * dt);
            if (BlinkInterval > 0 && _agent.Engaged && !_agent.IsAttacking) TickBlink(dt);
        }

        private void TickBlink(double dt)
        {
            IAiWorld w = _agent.World;
            if (_blinkPending)
            {
                _blinkTell -= dt;
                if (_blinkTell <= 0) { _blinkPending = false; _agent.Teleport(_blinkTo); }
                return;
            }
            _blinkTimer += dt;
            if (_blinkTimer < BlinkInterval) return;
            _blinkTimer = 0;
            if (!w.IsInWater(_agent.Position)) return;
            if (!w.TryFindWater(w.PlayerPosition, BlinkDistance, out Position3 dest) || AiMath.Dist(dest, _agent.Position) < 1.0) return;
            if (AiMath.Dist(dest, _agent.Position) > BlinkDistance) dest = AiMath.MoveToward(_agent.Position, dest, BlinkDistance);
            if (AiMath.Dist(dest, w.PlayerPosition) >= _agent.DistToPlayer) return; // only ever toward the player
            _blinkPending = true;
            _blinkTell = BlinkTellS;
            _blinkTo = dest;
            _agent.Emit(new AiEvent { Kind = AiEventKind.Cue, Id = "tidewalk_ripple", Position = dest, Duration = BlinkTellS });
        }

        internal void OnDeath()
        {
            if (_agent.IsPhantom) return;
            if (DeathPuddle != null)
                _agent.Emit(new AiEvent
                {
                    Kind = AiEventKind.Hazard, Id = "brine_puddle", Position = _agent.Position,
                    Value = DeathPuddle.Params.Value<double>("radius_m"), Duration = DeathPuddle.Params.Value<double>("duration_s"),
                    SlowPct = -DeathPuddle.Params.Value<double>("movement_speed_pct"),
                });
            if (DeathBurst != null) _agent.StartDeathAttack(DeathBurst);
        }

        private static double Num(MonsterModEffect e, MonsterModDef m, string key)
        {
            JToken t = e.Params?[key];
            if (t == null) throw new InvalidOperationException("monster_mods.json " + m.Id + " effect " + e.Effect + " needs params." + key);
            return t.Value<double>();
        }

        private static AiAttack BuildBurst(MonsterModDef m, MonsterModEffect e)
        {
            double delay = Num(e, m, "delay_s"), radius = Num(e, m, "radius_m"), pct = Num(e, m, "damage_pct_of_hit");
            var def = new EnemyAttackDef
            {
                Id = m.Id + "_burst",
                Name = m.Name + " burst",
                Tags = new List<string> { "spell", "area" },
                RangeM = radius,
                WindupS = new NumberList(new[] { delay }),
                RecoveryS = 0,
                Telegraph = "circle on the corpse",
                Colour = e.Params.Value<string>("damage_type") ?? "eldritch",
                DamageType = e.Params.Value<string>("damage_type") ?? "eldritch",
                DamageMult = new NumberList(new[] { pct / 100.0 }),
                Ailment = e.Params.Value<string>("applies_ailment"),
                Counterplay = "Step away from the corpse.",
                Telegraphs = new List<EnemyAttackTelegraph> { new EnemyAttackTelegraph { Shape = "circle", Anchor = "corpse", RadiusM = radius } },
                Use = new EnemyAttackUse { Trigger = "on_death" },
            };
            return AiAttack.FromSynthetic(def);
        }
    }
}

using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Stats;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    // The Star-Cistern: the water in the Tide-Bishop's cavern, what he says first, the way out, and the end of the act.
    public sealed partial class GameSession
    {
        /// <summary>Where the act ends.</summary>
        public const string EndingZone = "z05_cistern";
        private const string LastQuest = "quest_m05_the_tide_bishop", EndingScene = "ending_act1", WaterSource = "arena_water";
        private const double EndingRadius = 14, SettleS = 2; // metres around the stair (its waystone included), seconds

        private readonly List<AiAgent> _wet = new List<AiAgent>();
        private EnemyArenaWaterLevel _water, _waterNext;
        private double _depth, _depthFrom, _waterTime, _waterLeft;
        private bool _playerWet;

        /// <summary>Depth of the water in the arena now, in metres.</summary>
        public double WaterDepth => _depth;
        /// <summary>The level whose effects work now, or null when nobody fights there.</summary>
        public EnemyArenaWaterLevel Water => _water;
        /// <summary>True while the player stands in it, off the dais.</summary>
        public bool InArenaWater => _playerWet;
        /// <summary>How a player who stands still slides, in m/s.</summary>
        public Position3 WaterDrift => _playerWet && _water?.DriftMps != null ? new Position3(0, 0, (float)_water.DriftMps.Value) : default;

        /// <summary>The living Tide-Bishop, or the dead one while the water comes back; else null.</summary>
        public TideBishopBehaviour TideBishop
        {
            get
            {
                foreach (AiAgent a in Director.Agents)
                    if (!a.IsDespawned && a.Behaviour is TideBishopBehaviour b && (a.Monster.IsAlive || b.EscapeLeft > 0)) return b;
                return null;
            }
        }

        /// <summary>
        /// Call when the player is near a boss who speaks before he fights. Starts the conversation and returns true, or
        /// starts the fight when it was already held.
        /// </summary>
        public bool TalkBeforeFight()
        {
            TideBishopBehaviour b = TideBishop;
            if (b == null || !b.Agent.Monster.IsAlive || b.Encounter.Started || !Player.IsAlive || Dialogue.IsActive) return false;
            if (AiMath.Dist(Player.Position, b.ArenaCenter(b.Agent)) > b.TalkRadius) return false;
            if (_introduced.Add(b.Agent.Profile.Enemy.Id) && Dialogue.TryPlayTrigger("boss_prefight")) return true;
            b.StartEncounter();
            return false;
        }

        // ------------------------------------------------------------------ the end

        /// <summary>True from the death of the Tide-Bishop until the last scene was seen.</summary>
        public bool EndingDue => Quests.GetState(LastQuest) == QuestState.Complete && !Quests.HasMet(EndingScene);

        /// <summary>The stair where it plays.</summary>
        public Position3 EndingPlace
        {
            get
            {
                ZoneDef z = Db.Zones.Get(EndingZone);
                return ZoneMap.Place(z, z.Entrances[0].Submap, z.Entrances[0].PosM);
            }
        }

        /// <summary>Starts the last scene when it is due and the player is at the stair.</summary>
        public bool TryEnding() => EndingDue && Player.IsAlive && !Dialogue.IsActive && World.CurrentZone == EndingZone
            && AiMath.Dist(Player.Position, EndingPlace) <= EndingRadius && Dialogue.TryPlayTrigger("act1_ending", EndingScene);

        // ------------------------------------------------------------------ the water

        private void ResetWater()
        {
            _water = _waterNext = null;
            _depth = _waterLeft = 0;
            Dry();
        }

        private void Dry()
        {
            foreach (AiAgent a in _wet) a.Monster.Stats.RemoveModifiersFromSource(WaterSource);
            _wet.Clear();
            if (_playerWet) Player.Stats.RemoveModifiersFromSource(WaterSource);
            _playerWet = false;
            Player.Dodge.Unprotected = false;
        }

        private void RiseTo(EnemyArenaWaterLevel level, double seconds)
        {
            _waterNext = level;
            _depthFrom = _depth;
            _waterTime = _waterLeft = Math.Max(seconds, 0.01);
        }

        // A level works once the water has reached it.
        private void TickWater(double dt)
        {
            TideBishopBehaviour b = TideBishop;
            bool fight = b != null && b.Encounter.Started && b.Agent.Monster.IsAlive;
            foreach (AiEvent e in Director.Events)
                if (e.Kind == AiEventKind.WaterLevel && fight && e.Agent == b.Agent) RiseTo(LevelOf(b, e.Id), e.Duration > 0 ? e.Duration : SettleS);
            if (!fight && _water != null) { _water = _waterNext = null; Dry(); }
            if (_waterNext != null && _waterLeft > 0)
            {
                _waterLeft -= dt;
                _depth = _depthFrom + (_waterNext.DepthM - _depthFrom) * Math.Min(1, 1 - _waterLeft / _waterTime);
                if (_waterLeft <= 0) { Dry(); _water = _waterNext; }
            }
            else if (!fight) _depth = Math.Max(0, _depth - dt / SettleS);

            if (fight && _water != null) Soak(b, dt);
            if (b == null || b.EscapeWaterRadius <= 0 || !Player.IsAlive) return;
            if (AiMath.Dist(Player.Position, b.ArenaCenter(b.Agent)) > b.EscapeWaterRadius) return;
            // It hurts, but it always leaves one life.
            Player.Life.Add(-Math.Max(0, Math.Min(Player.Life.Max * b.EscapeDamagePctPerS / 100 * dt, Player.Life.Current - 1)));
        }

        private static EnemyArenaWaterLevel LevelOf(TideBishopBehaviour b, string id)
        {
            foreach (EnemyArenaWaterLevel l in b.Agent.Profile.Enemy.Arena.Value.WaterLevels) if (l.Id == id) return l;
            throw new KeyNotFoundException("enemies.json " + b.Agent.Profile.Enemy.Id + ".arena.water_levels has no '" + id + "'");
        }

        private void Soak(TideBishopBehaviour b, double dt)
        {
            Position3 middle = b.ArenaCenter(b.Agent);
            bool In(Position3 p) { double d = AiMath.Dist(p, middle); return d > b.DaisRadius && d <= b.ArenaRadius; }
            double shock = _water.LightningTakenPct ?? 0;

            bool wet = Player.IsAlive && In(Player.Position);
            if (wet != _playerWet)
            {
                _playerWet = wet;
                Player.Stats.RemoveModifiersFromSource(WaterSource);
                if (wet && _water.SpeedPct != null) Player.Stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, _water.SpeedPct.Value, WaterSource));
                if (wet && shock > 0) Player.Stats.AddModifier(new StatModifier("lightning_damage_taken_pct", ModifierKind.Flat, shock, WaterSource));
            }
            Player.Dodge.Unprotected = wet && _water.NoIframes == true;
            if (wet && _water.LifeLossPctPerS != null)
                Player.ApplyDamage(new DamageResult { LifeLost = Player.Life.Max * _water.LifeLossPctPerS.Value / 100 * dt, IsDot = true });

            if (shock <= 0) return;
            foreach (AiAgent a in Director.Agents)
            {
                if (a == b.Agent) continue;
                bool stands = a.Monster.IsAlive && !a.IsDespawned && In(a.Position), had = _wet.Contains(a);
                if (stands == had) continue;
                if (stands) { a.Monster.Stats.AddModifier(new StatModifier("lightning_damage_taken_pct", ModifierKind.Flat, shock, WaterSource)); _wet.Add(a); }
                else { a.Monster.Stats.RemoveModifiersFromSource(WaterSource); _wet.Remove(a); }
            }
        }
    }
}

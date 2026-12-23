using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    /// <summary>What a sleepwalker does now.</summary>
    public enum SleepwalkerState
    {
        /// <summary>Stands asleep at the start of the way.</summary>
        Waiting,
        /// <summary>Walks towards the sea.</summary>
        Walking,
        /// <summary>Was woken and goes home, back the way.</summary>
        Woken,
        /// <summary>The sea has them. They are back on the next visit.</summary>
        Lost,
        /// <summary>Awake, and walks ahead of the player.</summary>
        Guiding,
    }

    /// <summary>Someone who walks into the sea in their sleep (zones.json walkers).</summary>
    public sealed class Sleepwalker
    {
        private readonly Position3[] _path;
        private readonly double _length;

        internal Sleepwalker(ZoneDef zone, ZoneWalker data)
        {
            Data = data;
            _path = new Position3[data.Path.Count];
            for (int i = 0; i < _path.Length; i++)
            {
                _path[i] = ZoneMap.Place(zone, data.Submap, data.Path[i].PosM);
                if (i > 0) _length += AiMath.Dist(_path[i - 1], _path[i]);
            }
            Position = _path[0];
            Facing = AiMath.Dir(_path[0], _path[1]);
        }

        /// <summary>The entry in zones.json.</summary>
        public ZoneWalker Data { get; }
        /// <summary>What they do.</summary>
        public SleepwalkerState State { get; internal set; }
        /// <summary>Where they are; the height is the scene's business.</summary>
        public Position3 Position { get; private set; }
        /// <summary>Where they look.</summary>
        public Position3 Facing { get; private set; }
        /// <summary>True while they moved in the last tick.</summary>
        public bool IsMoving { get; internal set; }
        /// <summary>Metres walked from the start.</summary>
        public double Walked { get; private set; }
        /// <summary>Length of the way in metres.</summary>
        public double Length => _length;
        /// <summary>True at the far end.</summary>
        public bool Arrived => Walked >= _length;
        /// <summary>True when a woken one is back at the start and out of sight.</summary>
        public bool IsHome => State == SleepwalkerState.Woken && Walked <= 0;

        internal void Move(double metres)
        {
            Walked = Math.Max(0, Math.Min(_length, Walked + metres));
            IsMoving = true;
            double left = Walked;
            for (int i = 1; i < _path.Length; i++)
            {
                double part = AiMath.Dist(_path[i - 1], _path[i]);
                if (left > part && i < _path.Length - 1) { left -= part; continue; }
                Position3 dir = AiMath.Dir(_path[i - 1], _path[i]);
                Position = AiMath.Offset(_path[i - 1], dir, Math.Min(left, part));
                Facing = metres < 0 ? new Position3(-dir.X, 0, -dir.Z) : dir;
                return;
            }
        }
    }

    // The Tide Marsh: water that comes and goes over the mud, and the people who walk into it.
    public sealed partial class GameSession
    {
        /// <summary>The zone of the lantern-bearers.</summary>
        public const string MarshZone = "z01b_tide_marsh";
        /// <summary>Set when the ferryman is awake.</summary>
        public const string FerrymanFlag = "flag_woke_gage";
        /// <summary>How close the player must come to wake a sleepwalker, in metres.</summary>
        public const double WakeRadius = 2.5;
        private const string TideSource = "tide", LostReason = "sleepwalker_lost";
        // Under water counts from the moment it covers the ankles. A guide waits when the player is further behind than this.
        private const double FloodedFrom = 0.6, GuideWaits = 12, LostSanity = 4, HomeSpeed = 2.2;

        private readonly List<Sleepwalker> _walkers = new List<Sleepwalker>();
        private readonly List<AiAgent> _tideWet = new List<AiAgent>();
        private string _marshZone;
        private ZoneTide _tide;
        private ZoneMap[] _tideMaps;
        private double _tideClock;
        private bool _tideWarned, _playerInTide;

        /// <summary>How far the tide is in: 0 = the mud lies dry, 1 = high water.</summary>
        public double TideShare { get; private set; }
        /// <summary>True while the player stands in the tide.</summary>
        public bool InTide => _playerInTide;
        /// <summary>The sleepwalkers of this zone, as they are on this visit.</summary>
        public IReadOnlyList<Sleepwalker> Sleepwalkers => _walkers;
        /// <summary>A sleepwalker was woken, or is lost (<see cref="Sleepwalker.State"/>).</summary>
        public event Action<Sleepwalker> SleepwalkerChanged;

        /// <summary>True when the tide of this zone covers a place at high water.</summary>
        public bool IsTidal(Position3 at)
        {
            if (_tide == null) return false;
            ZoneMap map = _tideMaps[Math.Max(0, Math.Min(_tideMaps.Length - 1, (int)(at.Z / ZoneMap.SubmapSpacing)))];
            return _tide.DrySymbols.IndexOf(map.At(at)) < 0;
        }

        // Tide and people start anew with every visit.
        private void EnterMarsh()
        {
            _marshZone = World.CurrentZone;
            _walkers.Clear();
            DryTide();
            _tide = null;
            _tideClock = TideShare = 0;
            _tideWarned = false;
            if (_marshZone == null) return;
            ZoneDef zone = Db.Zones.Get(_marshZone);
            _tide = zone.Tide;
            if (_tide != null)
            {
                _tideMaps = new ZoneMap[zone.Submaps.Count];
                for (int i = 0; i < _tideMaps.Length; i++) _tideMaps[i] = new ZoneMap(Db, zone, i);
            }
            foreach (ZoneWalker w in zone.Walkers) if (!Quests.HasFlag(w.Flag)) _walkers.Add(new Sleepwalker(zone, w));
        }

        private void TickMarsh(double dt)
        {
            if (_marshZone != World.CurrentZone) EnterMarsh();
            if (_tide != null) TickTide(dt);
            foreach (Sleepwalker w in _walkers) TickWalker(w, dt);
        }

        // ------------------------------------------------------------------ the tide

        private void TickTide(double dt)
        {
            _tideClock = (_tideClock + dt) % (_tide.LowS + _tide.HighS + 2 * _tide.TurnS);
            double t = _tideClock - _tide.LowS;
            if (t <= 0) TideShare = 0;
            else if (t < _tide.TurnS) TideShare = t / _tide.TurnS;
            else if (t < _tide.TurnS + _tide.HighS) TideShare = 1;
            else TideShare = 1 - (t - _tide.TurnS - _tide.HighS) / _tide.TurnS;
            if (TideShare > 0 && !_tideWarned)
            {
                _tideWarned = true;
                Spoken?.Invoke("", _tide.Warning);
            }

            bool high = TideShare >= FloodedFrom, wet = high && Player.IsAlive && IsTidal(Player.Position);
            if (wet != _playerInTide)
            {
                _playerInTide = wet;
                Player.Stats.RemoveModifiersFromSource(TideSource);
                if (wet)
                {
                    Player.Stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, _tide.SpeedPct, TideSource));
                    Player.Stats.AddModifier(new StatModifier("lightning_damage_taken_pct", ModifierKind.Flat, _tide.LightningTakenPct, TideSource));
                }
            }
            foreach (AiAgent a in Director.Agents)
            {
                bool stands = high && a.Monster.IsAlive && !a.IsDespawned && IsTidal(a.Position), had = _tideWet.Contains(a);
                if (stands == had) continue;
                if (stands) { a.Monster.Stats.AddModifier(new StatModifier("lightning_damage_taken_pct", ModifierKind.Flat, _tide.LightningTakenPct, TideSource)); _tideWet.Add(a); }
                else { a.Monster.Stats.RemoveModifiersFromSource(TideSource); _tideWet.Remove(a); }
            }
        }

        private void DryTide()
        {
            foreach (AiAgent a in _tideWet) a.Monster.Stats.RemoveModifiersFromSource(TideSource);
            _tideWet.Clear();
            if (_playerInTide) Player.Stats.RemoveModifiersFromSource(TideSource);
            _playerInTide = false;
        }

        // ------------------------------------------------------------------ the sleepwalkers

        private void TickWalker(Sleepwalker w, double dt)
        {
            w.IsMoving = false;
            double near = AiMath.Dist(Player.Position, w.Position);
            bool guide = w.Data.Guide == true;
            switch (w.State)
            {
                case SleepwalkerState.Waiting when guide:
                    // The conversation wakes a guide.
                    if (Quests.HasFlag(w.Data.Flag)) Change(w, SleepwalkerState.Guiding);
                    break;
                case SleepwalkerState.Waiting:
                case SleepwalkerState.Walking:
                    if (!Player.IsAlive) break;
                    if (near <= WakeRadius) { Wake(w); break; }
                    if (w.State == SleepwalkerState.Waiting)
                    {
                        if (near <= w.Data.StartWithinM) SetOff(w);
                        break;
                    }
                    w.Move(w.Data.SpeedMps * dt);
                    if (!w.Arrived) break;
                    Player.SanitySystem.Lose(LostSanity, LostReason);
                    Change(w, SleepwalkerState.Lost);
                    break;
                case SleepwalkerState.Woken:
                    if (!w.IsHome) w.Move(-HomeSpeed * dt);
                    break;
                case SleepwalkerState.Guiding:
                    if (!w.Arrived && near <= GuideWaits && !Player.InCombat && Player.IsAlive) w.Move(w.Data.SpeedMps * dt);
                    break;
            }
        }

        private void SetOff(Sleepwalker first)
        {
            first.State = SleepwalkerState.Walking;
            foreach (Sleepwalker w in _walkers)
                if (w.State == SleepwalkerState.Waiting && w.Data.StartsWith == first.Data.Npc) w.State = SleepwalkerState.Walking;
        }

        private void Wake(Sleepwalker w)
        {
            // Who sets off together does so even when the first is woken at once.
            if (w.State == SleepwalkerState.Waiting) SetOff(w);
            Quests.SetFlag(w.Data.Flag);
            Progression.AddXp((long)Math.Round(Progression.XpForThisLevel * w.Data.XpPctOfLevel / 100));
            Spoken?.Invoke(Db.Npcs.Get(w.Data.Npc).Name, w.Data.WakeLine);
            Change(w, SleepwalkerState.Woken);
        }

        private void Change(Sleepwalker w, SleepwalkerState to)
        {
            w.State = to;
            SleepwalkerChanged?.Invoke(w);
        }

        // Characters who came to town before the road went under have crossed it; the ferryman is safe.
        private void PassMarsh(SaveGame save)
        {
            WorldSave w = save.World;
            const string quest = "quest_m01_dead_mans_letter";
            if (w.ZonesVisited.Contains(MarshZone) || !w.ZonesVisited.Contains("z00_marrow_harbor")) return;
            if (!w.Quests.TryGetValue(quest, out QuestSave q)) return;
            foreach (string id in new[] { "obj_m01_follow_lanterns", "obj_m01_lantern_bearer" })
                if (!q.CompletedObjectives.Contains(id)) q.CompletedObjectives.Add(id);
            if (!w.Flags.Contains(FerrymanFlag)) w.Flags.Add(FerrymanFlag);
        }
    }
}

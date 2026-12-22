using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    /// <summary>Something an enemy left on the ground: fire, water, salt or a grey patch.</summary>
    public sealed class GroundHazard
    {
        /// <summary>Hazard id (<c>burning_ground</c>, <c>brine_puddle</c>, <c>grey_patch</c>, ...).</summary>
        public string Id { get; internal set; }
        /// <summary>Middle.</summary>
        public Position3 Position { get; internal set; }
        /// <summary>Direction of a strip (unit).</summary>
        public Position3 Direction { get; internal set; }
        /// <summary>Half the length of a strip; 0 for a circle.</summary>
        public double HalfLength { get; internal set; }
        /// <summary>Radius of a circle, or half the width of a strip.</summary>
        public double Radius { get; internal set; }
        /// <summary>Seconds left; infinite for what lasts as long as its maker.</summary>
        public double Remaining { get; internal set; }
        /// <summary>Slow on the player, percent.</summary>
        public double SlowPct { get; internal set; }
        /// <summary>Fire damage per second before mitigation.</summary>
        public double BurnPerSecond { get; internal set; }
        /// <summary>True once it is gone.</summary>
        public bool Done { get; internal set; }

        /// <summary>Share of the maximum Life it takes per second, percent. Never the last point.</summary>
        public double DrainPct { get; internal set; }
        /// <summary>True for what belongs to the zone and stays.</summary>
        public bool Lasting { get; internal set; }

        internal AiAgent Maker;

        /// <summary>True when a point lies in it.</summary>
        public bool Contains(Position3 point) => HalfLength <= 0 ? AiMath.Dist(Position, point) <= Radius
            : AiMath.DistToSegment(point, AiMath.Offset(Position, Direction, -HalfLength), AiMath.Offset(Position, Direction, HalfLength)) <= Radius;
    }

    /// <summary>A thing in the level that any Rite of the player can hit, such as a kerosene drum.</summary>
    public sealed class Breakable
    {
        private readonly Func<bool> _onHit;

        /// <summary>Creates it; <paramref name="onHit"/> does what happens and returns false when nothing did.</summary>
        public Breakable(Position3 position, double radius, Func<bool> onHit)
        {
            Position = position;
            Radius = radius;
            _onHit = onHit ?? throw new ArgumentNullException(nameof(onHit));
        }

        /// <summary>Middle.</summary>
        public Position3 Position { get; }
        /// <summary>How close a hit must come.</summary>
        public double Radius { get; }

        internal void Hit() => _onHit();
    }

    public sealed partial class GameSession
    {
        private const string HazardSource = "ground_hazard";
        private readonly List<GroundHazard> _hazards = new List<GroundHazard>();
        private readonly List<Breakable> _breakables = new List<Breakable>();
        private readonly List<Breakable> _crates = new List<Breakable>();
        private readonly List<Breakable> _cracks = new List<Breakable>();
        private double _breakClock;
        private double _hazardTick, _hazardSlow;

        /// <summary>What lies on the ground now.</summary>
        public IReadOnlyList<GroundHazard> Hazards => _hazards;

        /// <summary>Things Rites can hit besides monsters.</summary>
        public IReadOnlyList<Breakable> Breakables => _breakables;

        /// <summary>Gives the Orchard-Father's fight its kerosene drums; a hit on one only counts while he fights.</summary>
        public void PlaceDrums(OrchardFatherBehaviour boss, Position3[] drums)
        {
            if (boss == null) throw new ArgumentNullException(nameof(boss));
            boss.SetDrums(drums);
            _breakables.Clear();
            for (int i = 0; i < drums.Length; i++)
            {
                int index = i;
                _breakables.Add(new Breakable(drums[i], Db.Constants.Hazards.BreakableRadiusM,
                    () => boss.Encounter.Started && boss.Agent.Monster.IsAlive && !boss.Agent.IsDespawned && boss.ExplodeDrum(index)));
            }
        }

        /// <summary>Gives the Lantern-Deacon's fight its salt barrels. Each breaks once, and its line shields the wall behind it from him.</summary>
        public void PlaceSaltBarrels(LanternDeaconBehaviour boss, Position3[] barrels, Action<int> broken)
        {
            if (boss == null) throw new ArgumentNullException(nameof(boss));
            _breakables.Clear();
            for (int i = 0; i < barrels.Length; i++)
            {
                int index = i;
                bool whole = true;
                _breakables.Add(new Breakable(barrels[i], Db.Constants.Hazards.BreakableRadiusM, () =>
                {
                    if (!whole || !boss.Encounter.Started || !boss.Agent.Monster.IsAlive || boss.Agent.IsDespawned) return false;
                    whole = false;
                    Position3 to = AiMath.Dir(barrels[index], boss.Agent.Position);
                    boss.BreakSaltBarrel(barrels[index], new Position3(-to.Z, 0, to.X));
                    broken?.Invoke(index);
                    return true;
                }));
            }
        }

        /// <summary>Crates of the zone that are still whole.</summary>
        public IReadOnlyList<Breakable> Crates => _crates;

        /// <summary>Puts a crate or barrel in the level. Any hit of the player breaks it and drops what is in it.</summary>
        public void PlaceCrate(Position3 at, string lootTable, int areaLevel, Action broken)
        {
            Db.LootTables.Get(lootTable);
            Breakable crate = null;
            crate = new Breakable(at, Db.Constants.Hazards.CrateRadiusM, () =>
            {
                if (!_crates.Remove(crate)) return false;
                broken?.Invoke();
                Loot.Drop(lootTable, ContainerContext(areaLevel), _lootRng, Bus, at, "crate");
                return true;
            });
            _crates.Add(crate);
        }

        /// <summary>Forgets the crates and rat cracks of the zone that was left.</summary>
        public void ClearCrates()
        {
            _crates.Clear();
            _cracks.Clear();
        }

        /// <summary>Rat cracks of the zone that are still open.</summary>
        public IReadOnlyList<Breakable> Cracks => _cracks;

        /// <summary>
        /// Puts the Gnawed Crack of a rat pack in the level. Some hits of the player close it; one Rite counts once per moment.
        /// Closing it keeps the rats still inside and gives XP. <paramref name="hit"/> gets true when it closed.
        /// </summary>
        public void PlaceRatCrack(AiPack pack, Position3 at, Action<bool> hit)
        {
            if (pack == null) throw new ArgumentNullException(nameof(pack));
            ConstantsHazards rules = Db.Constants.Hazards;
            int left = (int)rules.RatCrackHits;
            double nextAt = 0;
            Breakable crack = null;
            crack = new Breakable(at, rules.RatCrackRadiusM, () =>
            {
                if (left <= 0 || _breakClock < nextAt) return false;
                nextAt = _breakClock + rules.RatCrackHitGapS;
                if (--left > 0) { hit?.Invoke(false); return true; }
                _cracks.Remove(crack);
                Monster rat = pack.Members[pack.Members.Count - 1].Monster;
                pack.DestroySpawner();
                Progression.AddXp((long)rules.RatCrackXpRats * KillXp(rat, MonsterRarity.Normal, false));
                hit?.Invoke(true);
                return true;
            });
            _cracks.Add(crack);
        }

        /// <summary>A Rite of the player passed along a line: breaks what lies within <paramref name="radius"/> of it.</summary>
        public void HitBreakables(Position3 from, Position3 to, double radius)
        {
            foreach (Breakable b in _breakables) if (AiMath.DistToSegment(b.Position, from, to) <= radius + b.Radius) b.Hit();
            for (int i = _crates.Count - 1; i >= 0; i--) if (AiMath.DistToSegment(_crates[i].Position, from, to) <= radius + _crates[i].Radius) _crates[i].Hit();
            for (int i = _cracks.Count - 1; i >= 0; i--) if (AiMath.DistToSegment(_cracks[i].Position, from, to) <= radius + _cracks[i].Radius) _cracks[i].Hit();
        }

        internal void HitBreakables(Func<Position3, double, bool> area)
        {
            foreach (Breakable b in _breakables) if (area(b.Position, b.Radius)) b.Hit();
            for (int i = _crates.Count - 1; i >= 0; i--) if (area(_crates[i].Position, _crates[i].Radius)) _crates[i].Hit();
            for (int i = _cracks.Count - 1; i >= 0; i--) if (area(_cracks[i].Position, _cracks[i].Radius)) _cracks[i].Hit();
        }

        private void ClearHazards()
        {
            foreach (GroundHazard h in _hazards) h.Done = !h.Lasting;
            _hazards.RemoveAll(h => h.Done);
            Slow(0);
        }

        /// <summary>Puts a pool of black ooze on the floor for as long as the zone lasts. It slows, and eats at whoever stands in it.</summary>
        public GroundHazard PlaceOoze(Position3 at, double radius)
        {
            var h = new GroundHazard
            {
                Id = "black_ooze", Position = at, Radius = radius, Remaining = double.PositiveInfinity, Lasting = true,
                SlowPct = Db.Constants.Hazards.OozeSlowPct, DrainPct = Db.Constants.Hazards.OozeLifePctPerS,
            };
            _hazards.Add(h);
            return h;
        }

        /// <summary>Forgets everything on the ground: the zone was left.</summary>
        public void ClearGround()
        {
            foreach (GroundHazard h in _hazards) h.Lasting = false;
            ClearHazards();
        }

        private void AddHazard(in AiEvent e)
        {
            var h = new GroundHazard
            {
                Id = e.Id, Position = e.Position, Direction = e.Direction, Maker = e.Agent,
                HalfLength = e.HalfWidth > 0 ? e.Value : 0, Radius = e.HalfWidth > 0 ? e.HalfWidth : e.Value,
                Remaining = e.Duration > 0 ? e.Duration : double.PositiveInfinity, SlowPct = e.SlowPct,
            };
            if (e.Id == "burning_ground" || e.Id == "burning_trail")
            {
                AiAttack attack = e.Text == null ? null : e.Agent?.Profile.FindAttack(e.Text);
                if (attack != null) h.BurnPerSecond = e.Agent.Monster.BuildAttackSpec(attack.Def, CombatRng).BaseDamage.Total * Db.Constants.Hazards.BurningPctOfHitPerS / 100;
            }
            _hazards.Add(h);
        }

        // Hazards hurt on a clock of their own; the invulnerable part of a dodge does not help (constants.movement.dodge).
        private void TickHazards(double dt)
        {
            _breakClock += dt;
            foreach (AiEvent e in Director.Events)
            {
                if (e.Kind == AiEventKind.Hazard) AddHazard(e);
                else if (e.Kind == AiEventKind.HazardCleared)
                    foreach (GroundHazard h in _hazards) if (h.Id == e.Id && AiMath.Dist(h.Position, e.Position) < 0.01) h.Done = true;
            }
            _hazardTick -= dt;
            bool tick = _hazardTick <= 0;
            if (tick) _hazardTick = Db.Constants.Hazards.TickS;
            double slow = 0, drain = 0;
            GroundHazard fire = null;
            foreach (GroundHazard h in _hazards)
            {
                h.Remaining -= dt;
                bool orphan = !h.Lasting && double.IsPositiveInfinity(h.Remaining) && (h.Maker == null || h.Maker.IsDespawned || !h.Maker.Monster.IsAlive);
                h.Done |= h.Remaining <= 0 || orphan;
                if (h.Done || !Player.IsAlive || !h.Contains(Player.Position)) continue;
                slow = Math.Max(slow, h.SlowPct);
                drain = Math.Max(drain, h.DrainPct);
                if (h.BurnPerSecond > 0 && (fire == null || h.BurnPerSecond > fire.BurnPerSecond)) fire = h;
            }
            _hazards.RemoveAll(h => h.Done);
            Slow(slow);
            if (drain > 0) Player.Life.Add(-Math.Max(0, Math.Min(Player.Life.Current - 1, Player.Life.Max * drain / 100 * dt)));
            if (tick && fire != null) Combat.Ailments.Apply(fire.Maker.Monster, Player, AilmentType.Burn, fire.BurnPerSecond, Db.Constants.Hazards.BurningLingerS);
        }

        // Overlapping puddles do not add up: the strongest counts.
        private void Slow(double pct)
        {
            if (Math.Abs(pct - _hazardSlow) < 1e-9) return;
            _hazardSlow = pct;
            Player.Stats.RemoveModifiersFromSource(HazardSource);
            if (pct > 0) Player.Stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, -pct, HazardSource));
        }
    }
}

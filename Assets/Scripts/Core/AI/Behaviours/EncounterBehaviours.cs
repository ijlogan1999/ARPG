using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>A circular light (brazier) the player can light; shared by the Deacon and the Tide-Bishop.</summary>
    public struct ArenaLight
    {
        /// <summary>Position.</summary>
        public Position3 Position;
        /// <summary>Lit.</summary>
        public bool Lit;
    }

    /// <summary>A fight in which the player can light braziers that keep the dark away.</summary>
    public interface IBrazierFight
    {
        /// <summary>The braziers.</summary>
        IReadOnlyList<ArenaLight> Braziers { get; }
        /// <summary>Seconds of standing still that lighting one takes.</summary>
        double BrazierLightSeconds { get; }
        /// <summary>Radius of the lit circle in metres.</summary>
        double BrazierRadius { get; }
        /// <summary>The player finished lighting brazier <paramref name="index"/>.</summary>
        void LightBrazier(int index);
    }

    /// <summary>
    /// The Wreck-Captain (ENEMIES.md 6): melee/ranged kit from data plus the Lamp Beam arena hazard. After the lens
    /// shutters clank (<c>beam_shutter_s</c> warning telegraph) a 20 x 3 m beam rotates from the lens at
    /// <c>beam_deg_per_s[phase]</c> (P2 reverses every <c>beam_reverse_every_s</c>). Every <c>beam_tick_s</c> it hits
    /// the player (blocked by pillars: line of sight from the lens) for <c>beam_hit_mult</c> x a captain hit and
    /// <c>beam_sanity_per_tick</c> Sanity, and hits the captain himself for <c>beam_self_life_pct</c>% max life with a
    /// <c>beam_self_stagger_s</c> stagger.
    /// </summary>
    public sealed class WreckCaptainBehaviour : EncounterBehaviour
    {
        /// <summary>Radius of the impassable lens at the beam origin (ENEMIES.md: 4 m across).</summary>
        public const double LensRadiusM = 2.0;

        private AiAttack _beam;
        private double _length, _width, _shutter, _tick, _mult, _sanity, _selfPct, _selfStagger, _reverseEvery;
        private double _shutterLeft, _tickTimer, _reverseTimer, _selfCooldown, _sign = 1;
        private bool _beamOn, _warned;
        private int _beamSeq;

        /// <summary>Beam angle in degrees (0 = +Z, counter-clockwise).</summary>
        public double BeamAngleDeg { get; private set; }

        /// <summary>True once the shutter warning has elapsed and the beam sweeps.</summary>
        public bool BeamActive => _beamOn;

        /// <summary>Beam ticks that hit the player.</summary>
        public int BeamPlayerHits { get; private set; }

        /// <summary>Beam ticks that hit the captain.</summary>
        public int BeamSelfHits { get; private set; }

        /// <inheritdoc/>
        protected override void Setup(AiAgent a)
        {
            AiProfile p = a.Profile;
            _length = p.Param("beam_length_m");
            _width = p.Param("beam_width_m");
            _shutter = p.Param("beam_shutter_s");
            _tick = p.Param("beam_tick_s");
            _mult = p.Param("beam_hit_mult");
            _sanity = p.Param("beam_sanity_per_tick");
            _selfPct = p.Param("beam_self_life_pct");
            _selfStagger = p.Param("beam_self_stagger_s");
            _reverseEvery = p.Param("beam_reverse_every_s");
            p.ParamAt("beam_deg_per_s", 0);
            _beam = AiAttack.FromSynthetic(new EnemyAttackDef
            {
                Id = "atk_wreck_lamp_beam", Name = "The Lamp Beam", Tags = new List<string> { "spell", "area" }, RangeM = _length,
                WindupS = new NumberList(new[] { _shutter }), RecoveryS = 0, Telegraph = "lens shutters clank; beam path glows ahead",
                Colour = "eldritch", DamageType = "eldritch", DamageMult = new NumberList(new[] { 1.0 }),
                Counterplay = "Hide behind a pillar and lure him into the beam.",
                Telegraphs = new List<EnemyAttackTelegraph> { new EnemyAttackTelegraph { Shape = "line", Anchor = "arena", LengthM = _length, WidthM = _width } },
                Use = new EnemyAttackUse { Trigger = "continuous" },
            });
        }

        /// <summary>The beam's current area.</summary>
        public AttackShape BeamArea(AiAgent a) => new AttackShape
        {
            Shape = TelegraphShape.Line, Anchor = TelegraphAnchor.Arena, Origin = ArenaCenter(a),
            Direction = AiMath.Rotate(new Position3(0, 0, 1), BeamAngleDeg), Length = _length, Width = _width,
        };

        /// <inheritdoc/>
        protected override void TickEncounter(AiAgent a, double dt)
        {
            if (!_warned)
            {
                _warned = true;
                _shutterLeft = _shutter;
                AttackShape warn = BeamArea(a);
                _beamSeq = a.EmitTelegraph(_beam.Id, warn, TelegraphColour.Eldritch, _shutter, false);
                a.Emit(new AiEvent { Kind = AiEventKind.ArenaWarning, Id = "lamp_beam", Duration = _shutter });
                return;
            }
            if (!_beamOn)
            {
                _shutterLeft -= dt;
                if (_shutterLeft > 1e-9) return;
                _beamOn = true;
            }
            double speed = a.Profile.ParamAt("beam_deg_per_s", Encounter.PhaseIndex);
            if (Encounter.PhaseIndex > 0)
            {
                _reverseTimer += dt;
                if (_reverseTimer >= _reverseEvery) { _reverseTimer = 0; _sign = -_sign; }
            }
            BeamAngleDeg = (BeamAngleDeg + _sign * speed * dt) % 360.0;
            if (_selfCooldown > 0) _selfCooldown -= dt;
            _tickTimer += dt;
            while (_tickTimer >= _tick - 1e-9)
            {
                _tickTimer -= _tick;
                BeamTick(a);
            }
        }

        private void BeamTick(AiAgent a)
        {
            AttackShape area = BeamArea(a);
            IAiWorld w = a.World;
            if (w.PlayerAlive && TelegraphGeometry.Contains(area, w.PlayerPosition) && w.HasLineOfSight(area.Origin, w.PlayerPosition))
            {
                BeamPlayerHits++;
                a.EmitDirectHit(_beam, area, _mult, _sanity, false, _beamSeq);
            }
            if (_selfCooldown <= 0 && !a.Monster.Invulnerable && AiMath.Dist(area.Origin, a.Position) > LensRadiusM && TelegraphGeometry.Contains(area, a.Position) && w.HasLineOfSight(area.Origin, a.Position))
            {
                BeamSelfHits++;
                double lost = a.Monster.Life.Max * _selfPct / 100.0;
                a.Monster.ApplyDamage(new DamageResult { LifeLost = lost });
                a.Emit(new AiEvent { Kind = AiEventKind.SelfDamage, Id = "lamp_beam", Value = lost });
                a.ForceStagger(_selfStagger);
                _selfCooldown = _selfStagger;
            }
        }
    }

    /// <summary>
    /// Jonas Thessaly, the Orchard-Father (ENEMIES.md 6): P1 stays near the well (leash 6 m); 3 s invulnerable
    /// transition into P2, rooted on the well. P2 greys a patch of ground every <c>patch_every_s</c> (max
    /// <c>patch_max</c>, Sanity drain and slow). Kerosene drums (<see cref="SetDrums"/>) explode when hit
    /// (<see cref="ExplodeDrum"/>): fire circle, <c>drum_self_life_pct</c> to Jonas if in range, burns patches inside,
    /// respawn after <c>drum_respawn_s</c>. Grey Husk waves come from the data (Grey Call at 80/40%).
    /// </summary>
    public sealed class OrchardFatherBehaviour : EncounterBehaviour
    {
        /// <summary>P1 leash from the well, metres.</summary>
        public const double FarmerLeashM = 6.0;

        private readonly List<Position3> _patches = new List<Position3>();
        private Position3[] _drums = Array.Empty<Position3>();
        private double[] _drumRespawn = Array.Empty<double>();
        private double _patchTimer;
        private double _every, _radius, _max, _drain, _slow, _drumRadius, _drumPct, _drumRespawnS, _arenaRadius;

        /// <summary>Grey patches on the ground.</summary>
        public IReadOnlyList<Position3> Patches => _patches;

        /// <summary>Grey patch radius.</summary>
        public double PatchRadius => _radius;

        /// <summary>Slow on a grey patch, percent.</summary>
        public double PatchSlowPct => _slow;

        /// <inheritdoc/>
        protected override void Setup(AiAgent a)
        {
            AiProfile p = a.Profile;
            _every = p.Param("patch_every_s");
            _radius = p.Param("patch_radius_m");
            _max = p.Param("patch_max");
            _drain = p.Param("patch_sanity_per_s");
            _slow = p.Param("patch_slow_pct");
            _drumRadius = p.Param("drum_radius_m");
            _drumPct = p.Param("drum_self_life_pct");
            _drumRespawnS = p.Param("drum_respawn_s");
            _arenaRadius = p.Param("arena_radius_m");
        }

        /// <summary>Registers the kerosene drums (level placement).</summary>
        public void SetDrums(Position3[] drums)
        {
            _drums = drums ?? throw new ArgumentNullException(nameof(drums));
            _drumRespawn = new double[drums.Length];
        }

        /// <summary>True if drum <paramref name="index"/> is standing.</summary>
        public bool DrumReady(int index) => _drumRespawn[index] <= 0;

        /// <summary>
        /// The player hit drum <paramref name="index"/>: 5 m fire burst (Hazard event), Jonas loses
        /// <c>drum_self_life_pct</c> if inside, patches inside burn away. Returns false if the drum is not standing.
        /// </summary>
        public bool ExplodeDrum(int index)
        {
            if (!DrumReady(index)) return false;
            AiAgent a = Agent;
            Position3 at = _drums[index];
            _drumRespawn[index] = _drumRespawnS;
            a.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "drum_explosion", Position = at, Value = _drumRadius, Duration = 0.5 });
            if (a.Monster.IsAlive && !a.Monster.Invulnerable && AiMath.Dist(a.Position, at) <= _drumRadius)
            {
                double lost = a.Monster.Life.Max * _drumPct / 100.0;
                a.Monster.ApplyDamage(new DamageResult { LifeLost = lost });
                a.Emit(new AiEvent { Kind = AiEventKind.SelfDamage, Id = "drum_explosion", Value = lost });
            }
            for (int i = _patches.Count - 1; i >= 0; i--)
                if (AiMath.Dist(_patches[i], at) <= _drumRadius)
                {
                    a.Emit(new AiEvent { Kind = AiEventKind.HazardCleared, Id = "grey_patch", Position = _patches[i] });
                    _patches.RemoveAt(i);
                }
            return true;
        }

        /// <summary>Sanity drain per second from grey patches at a point.</summary>
        public double PatchDrainAt(Position3 point)
        {
            foreach (Position3 p in _patches) if (AiMath.Dist(p, point) <= _radius) return _drain;
            return 0;
        }

        /// <inheritdoc/>
        public override double SanityRateAt(Position3 point) => base.SanityRateAt(point) - PatchDrainAt(point);

        /// <inheritdoc/>
        protected override double Leash(AiAgent a) => Encounter.PhaseIndex == 0 ? FarmerLeashM : 0;

        /// <inheritdoc/>
        protected override void TickEncounter(AiAgent a, double dt)
        {
            for (int i = 0; i < _drumRespawn.Length; i++)
                if (_drumRespawn[i] > 0)
                {
                    _drumRespawn[i] -= dt;
                    if (_drumRespawn[i] <= 0) a.Emit(new AiEvent { Kind = AiEventKind.Cue, Id = "drum_respawn", Position = _drums[i] });
                }
            if (Encounter.InTransition || Encounter.PhaseIndex == 0) return;
            _patchTimer += dt;
            if (_patchTimer < _every) return;
            _patchTimer = 0;
            if (_patches.Count >= _max) return;
            Position3 c = ArenaCenter(a);
            Position3 at = AiMath.Offset(c, AiMath.Rotate(new Position3(0, 0, 1), a.Rng.Range(0, 360)), a.Rng.Range(2.5, Math.Max(3, _arenaRadius - _radius / 2)));
            _patches.Add(at);
            a.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "grey_patch", Position = at, Value = _radius, Duration = 0, SlowPct = _slow });
        }
    }

    /// <summary>
    /// Deacon Absalom Hurd, the Lantern-Deacon (ENEMIES.md 6). Lights Out (data hp_threshold 66/33): all braziers out
    /// for <c>lights_out_s</c>; each living niche Hearer chants and heals him <c>lights_out_heal_pct_per_s</c>; relighting
    /// all braziers (<see cref="RelightBrazier"/>) ends it early; Sanity <c>-lights_out_sanity_per_s</c> outside lit
    /// brazier circles. P3 Hue-Flame: fire attacks become <c>hue_flame_eldritch_pct</c>% eldritch and Flame Spill trails
    /// last <c>flame_trail_s[phase]</c>. Salt barrels (<see cref="BreakSaltBarrel"/>) lay 6 m salt lines he will not
    /// cross for <c>salt_block_s</c> (he paths around the end).
    /// </summary>
    public sealed class LanternDeaconBehaviour : EncounterBehaviour, IBrazierFight
    {
        private struct SaltLine
        {
            public Position3 A, B;
            public double Left;
        }

        private const string LightsOutId = "atk_deacon_lights_out";
        private const string FlameSpillId = "atk_deacon_flame_spill";
        private const string SaltSource = "salt_line";
        private readonly HashSet<AiAgent> _slowed = new HashSet<AiAgent>();
        private readonly List<SaltLine> _salt = new List<SaltLine>();
        private readonly List<AiAgent> _scratch = new List<AiAgent>();
        private ArenaLight[] _braziers = Array.Empty<ArenaLight>();
        private double _darkLeft;
        private double _darkS, _healPct, _darkSanity, _brazierRadius, _saltLen, _saltBlock, _saltSlow, _hue;

        /// <summary>True during Lights Out.</summary>
        public bool LightsOut => _darkLeft > 0;

        /// <summary>Seconds of darkness left.</summary>
        public double LightsOutLeft => _darkLeft;

        /// <summary>Braziers.</summary>
        public IReadOnlyList<ArenaLight> Braziers => _braziers;

        /// <summary>Player light radius during darkness.</summary>
        public double PlayerLightRadius { get; private set; }

        /// <inheritdoc/>
        public double BrazierLightSeconds { get; private set; }
        /// <inheritdoc/>
        public double BrazierRadius => _brazierRadius;
        /// <inheritdoc/>
        public void LightBrazier(int index) => RelightBrazier(index);

        /// <summary>Slow applied to adds standing on a salt line, percent.</summary>
        public double SaltSlowPct => _saltSlow;

        /// <summary>Number of Lights Out events so far.</summary>
        public int LightsOutCount { get; private set; }

        /// <inheritdoc/>
        protected override void Setup(AiAgent a)
        {
            AiProfile p = a.Profile;
            _darkS = p.Param("lights_out_s");
            _healPct = p.Param("lights_out_heal_pct_per_s");
            PlayerLightRadius = p.Param("lights_out_light_radius_m");
            _darkSanity = p.Param("lights_out_sanity_per_s");
            _brazierRadius = p.Param("brazier_radius_m");
            BrazierLightSeconds = p.Param("brazier_relight_s");
            _saltLen = p.Param("salt_line_m");
            _saltBlock = p.Param("salt_block_s");
            _saltSlow = p.Param("salt_add_slow_pct");
            _hue = p.Param("hue_flame_eldritch_pct");
            p.ParamAt("flame_trail_s", 0);
            int n = (int)p.Param("brazier_count");
            _braziers = new ArenaLight[n];
            for (int i = 0; i < n; i++) _braziers[i] = new ArenaLight { Position = a.Home, Lit = true };
        }

        /// <summary>Places the braziers (level). Count must equal <c>brazier_count</c>.</summary>
        public void SetBraziers(Position3[] positions)
        {
            if (positions == null || positions.Length != _braziers.Length)
                throw new ArgumentException("expected " + _braziers.Length + " brazier positions", nameof(positions));
            for (int i = 0; i < positions.Length; i++) _braziers[i].Position = positions[i];
        }

        /// <summary>The player finished relighting brazier <paramref name="index"/> (1.0 s interact in the adapter).</summary>
        public void RelightBrazier(int index)
        {
            if (_braziers[index].Lit) return;
            _braziers[index].Lit = true;
            Agent.Emit(new AiEvent { Kind = AiEventKind.Lights, Id = "lit", Position = _braziers[index].Position, Value = 1 });
            foreach (ArenaLight b in _braziers) if (!b.Lit) return;
            EndLightsOut(Agent);
        }

        /// <summary>A salt barrel broke at <paramref name="at"/>: a salt line along <paramref name="along"/>.</summary>
        public void BreakSaltBarrel(Position3 at, Position3 along)
        {
            Position3 half = AiMath.Offset(new Position3(0, 0, 0), along, _saltLen / 2);
            var line = new SaltLine
            {
                A = new Position3(at.X - half.X, at.Y, at.Z - half.Z), B = new Position3(at.X + half.X, at.Y, at.Z + half.Z), Left = _saltBlock,
            };
            _salt.Add(line);
            Agent.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "salt_line", Position = at, Value = _saltLen / 2, Duration = _saltBlock, Direction = along, HalfWidth = 0.4 });
        }

        /// <summary>True if a live salt line crosses the segment <paramref name="from"/> → <paramref name="to"/>.</summary>
        public bool IsSaltBlocked(Position3 from, Position3 to)
        {
            foreach (SaltLine s in _salt) if (AiMath.SegmentsIntersect(from, to, s.A, s.B)) return true;
            return false;
        }

        /// <summary>True when a point is within 0.75 m of a live salt line (adds slowed).</summary>
        public bool OnSalt(Position3 point)
        {
            foreach (SaltLine s in _salt) if (AiMath.DistToSegment(point, s.A, s.B) <= 0.75) return true;
            return false;
        }

        /// <summary>True when a point is inside a lit brazier circle.</summary>
        public bool InLitBrazier(Position3 point)
        {
            foreach (ArenaLight b in _braziers) if (b.Lit && AiMath.Dist(b.Position, point) <= _brazierRadius) return true;
            return false;
        }

        /// <inheritdoc/>
        public override double SanityRateAt(Position3 point)
        {
            double r = base.SanityRateAt(point);
            if (LightsOut && !InLitBrazier(point)) r -= _darkSanity;
            return r;
        }

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            base.OnAttackFinished(a, attack, interrupted);
            if (!interrupted && attack.Id == LightsOutId) StartLightsOut(a);
        }

        private void StartLightsOut(AiAgent a)
        {
            _darkLeft = _darkS;
            LightsOutCount++;
            for (int i = 0; i < _braziers.Length; i++) _braziers[i].Lit = false;
            a.Emit(new AiEvent { Kind = AiEventKind.Lights, Value = _braziers.Length });
            a.Emit(new AiEvent { Kind = AiEventKind.LightsOut, Duration = _darkS, Value = PlayerLightRadius });
            foreach (AiAgent h in Encounter.Waves.MembersTagged("niche", _scratch))
                if (!h.Engaged && h.State == AiState.Dormant) h.SetState(AiState.Dormant, "chant");
        }

        private void EndLightsOut(AiAgent a)
        {
            if (_darkLeft <= 0) return;
            _darkLeft = 0;
            a.Emit(new AiEvent { Kind = AiEventKind.LightsOut, Duration = 0 });
            foreach (AiAgent h in Encounter.Waves.MembersTagged("niche", _scratch))
                if (h.BehaviourState == "chant") h.SetState(AiState.Dormant, "kneel_passive");
        }

        /// <summary>Hearers chanting right now.</summary>
        public int Chanting
        {
            get
            {
                int n = 0;
                foreach (AiAgent h in Encounter.Waves.MembersTagged("niche", _scratch)) if (h.BehaviourState == "chant") n++;
                return n;
            }
        }

        /// <inheritdoc/>
        protected override void TickEncounter(AiAgent a, double dt)
        {
            for (int i = _salt.Count - 1; i >= 0; i--)
            {
                SaltLine s = _salt[i];
                s.Left -= dt;
                if (s.Left <= 0) _salt.RemoveAt(i);
                else _salt[i] = s;
            }
            SlowOnSalt(a);
            if (_darkLeft <= 0) return;
            int chanting = Chanting;
            if (chanting > 0) a.HealPct(_healPct * chanting * dt, "chant");
            _darkLeft -= dt;
            if (_darkLeft <= 0) { _darkLeft = 1e-9; EndLightsOut(a); }
        }

        private void SlowOnSalt(AiAgent boss)
        {
            if (_salt.Count == 0 && _slowed.Count == 0) return;
            foreach (AiAgent add in boss.Director.Agents)
            {
                if (add == boss || OnSalt(add.Position) == _slowed.Contains(add)) continue;
                if (_slowed.Remove(add)) add.Monster.Stats.RemoveModifiersFromSource(SaltSource);
                else
                {
                    _slowed.Add(add);
                    add.Monster.Stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, -_saltSlow, SaltSource));
                }
            }
        }

        /// <inheritdoc/>
        protected override void Fight(AiAgent a, double dt)
        {
            if (_salt.Count > 0 && !a.IsAttacking && IsSaltBlocked(a.Position, a.World.PlayerPosition))
            {
                if (a.TryForcedAttack()) return;
                // Path around the nearer end of the first blocking line.
                foreach (SaltLine s in _salt)
                {
                    if (!AiMath.SegmentsIntersect(a.Position, a.World.PlayerPosition, s.A, s.B)) continue;
                    Position3 end = AiMath.Dist(a.Position, s.A) + AiMath.Dist(s.A, a.World.PlayerPosition) <= AiMath.Dist(a.Position, s.B) + AiMath.Dist(s.B, a.World.PlayerPosition) ? s.A : s.B;
                    Position3 dir = AiMath.Dir(AiMath.Dist(end, s.A) < 1e-6 ? s.B : s.A, end);
                    a.SetState(AiState.Chase, "salt_detour");
                    a.Move(AiMath.Offset(end, dir, 1.0), a.Profile.ChaseSpeed, Locomotion.Run);
                    return;
                }
            }
            base.Fight(a, dt);
        }

        /// <inheritdoc/>
        public override void ModifyHit(AiAgent a, ref AttackRequest request)
        {
            if (Encounter.PhaseIndex >= 2 && request.Attack?.DamageType == "fire") request.EldritchConversionPct = _hue;
        }

        /// <inheritdoc/>
        public override double HazardDuration(AiAgent a, AiAttack attack, double dataSeconds) =>
            attack.Id == FlameSpillId ? a.Profile.ParamAt("flame_trail_s", Encounter.PhaseIndex) : dataSeconds;
    }

    /// <summary>
    /// Father Josiah Crane, the Tide-Bishop (ENEMIES.md 7). Phases, invulnerable transitions, add waves and phase water
    /// come from data via <see cref="EncounterController"/>; this class adds the P1 tide rise (Baptism Wave, 75% life or
    /// 60 s), the drain over <c>drain_s</c>, the two braziers (Sermon and Star Notices immunity, +2 Sanity/s and no ambient
    /// drain inside; extinguished by Tidal Surge, Return of the Tide and the first transition; lit by The Star Notices,
    /// during which Crane takes +30% damage), Root Spears rotating 45° per cast, the soft enrage (+25% attack speed, w3
    /// flood, Return of the Tide every 12 s), the hard enrage (-5 Sanity/s everywhere), and the 20 s post-kill escape.
    /// </summary>
    public sealed class TideBishopBehaviour : EncounterBehaviour, IBrazierFight
    {
        private const string SurgeId = "atk_crane_tidal_surge";
        private const string ReturnId = "atk_crane_return_of_the_tide";
        private const string SermonId = "atk_crane_sermon_of_the_deep";
        private const string NoticesId = "atk_crane_the_star_notices";
        private const string SpearId = "atk_crane_root_spear";
        private const string LashId = "atk_crane_brine_lash";
        private const string NoticesSource = "ai:star_notices";

        private ArenaLight[] _braziers = { new ArenaLight(), new ArenaLight() };
        private double _softS, _softPhaseS, _softSpeed, _softRise, _softTide, _hardS, _hardSanity, _escapeS, _riseHp, _riseS, _drainS;
        private double _noticesPct, _brazierRadius, _brazierSanity, _daisRadius;
        private string _softPhase, _softWater, _riseAttack;
        private int _spearCasts, _lashCasts;
        private bool _risen;

        /// <summary>Soft enrage reached.</summary>
        public bool SoftEnraged { get; private set; }

        /// <summary>Hard enrage reached.</summary>
        public bool HardEnraged { get; private set; }

        /// <summary>Seconds left on the post-kill escape (0 when not running).</summary>
        public double EscapeLeft { get; private set; }

        /// <summary>True once the escape timer ran out.</summary>
        public bool EscapeFinished { get; private set; }

        /// <summary>How far the water has come back from the dais since he died, in metres (0 when it does not).</summary>
        public double EscapeWaterRadius => EscapeLeft > 0 ? (_escapeS - EscapeLeft) * EscapeWaterMps : 0;

        /// <summary>The stone that stays dry, and the whole cavern, as radii around the arena centre.</summary>
        public double DaisRadius => _daisRadius;
        /// <summary>Radius of the cavern the water levels work in.</summary>
        public double ArenaRadius { get; private set; }
        /// <summary>How close the player comes before he speaks.</summary>
        public double TalkRadius { get; private set; }

        /// <summary>Escape water speed (m/s) and damage (% life/s, cannot kill) for the level.</summary>
        public double EscapeWaterMps { get; private set; }

        /// <summary>Escape water damage in % max life per second (cannot kill).</summary>
        public double EscapeDamagePctPerS { get; private set; }

        /// <inheritdoc/>
        public double BrazierLightSeconds { get; private set; }
        /// <inheritdoc/>
        public double BrazierRadius => _brazierRadius;
        /// <summary>The two braziers (east, west).</summary>
        public IReadOnlyList<ArenaLight> Braziers => _braziers;

        /// <inheritdoc/>
        protected override void Setup(AiAgent a)
        {
            AiProfile p = a.Profile;
            _softS = p.Param("soft_enrage_s");
            _softPhase = p.ParamText("soft_enrage_phase");
            _softPhaseS = p.Param("soft_enrage_phase_s");
            _softSpeed = p.Param("soft_attack_speed_pct");
            _softWater = p.ParamText("soft_water_level");
            _softRise = p.Param("soft_water_rise_s");
            _softTide = p.Param("soft_tide_interval_s");
            _hardS = p.Param("hard_enrage_s");
            _hardSanity = p.Param("hard_sanity_per_s");
            _escapeS = p.Param("escape_s");
            EscapeWaterMps = p.Param("escape_water_mps");
            EscapeDamagePctPerS = p.Param("escape_damage_pct_per_s");
            _riseAttack = p.ParamText("p1_rise_attack");
            p.GetAttack(_riseAttack);
            _riseHp = p.Param("p1_rise_by_hp_pct");
            _riseS = p.Param("p1_rise_by_s");
            _drainS = p.Param("drain_s");
            _noticesPct = p.Param("star_notices_damage_taken_pct");
            _brazierRadius = p.Param("brazier_radius_m");
            _brazierSanity = p.Param("brazier_sanity_per_s");
            BrazierLightSeconds = p.Param("brazier_relight_s");
            _daisRadius = p.Param("dais_radius_m");
            ArenaRadius = p.Param("arena_radius_m");
            TalkRadius = p.Param("talk_radius_m");
            _braziers[0].Position = AiMath.Offset(a.Home, new Position3(1, 0, 0), 24);
            _braziers[1].Position = AiMath.Offset(a.Home, new Position3(-1, 0, 0), 24);
            Encounter.TransitionStarted += OnTransition;
            Encounter.PhaseStarted += OnPhase;
        }

        /// <summary>Places the braziers (level).</summary>
        public void SetBraziers(Position3 east, Position3 west)
        {
            _braziers[0].Position = east;
            _braziers[1].Position = west;
        }

        /// <summary>The player lit brazier <paramref name="index"/> (1.5 s interact in the adapter).</summary>
        public void LightBrazier(int index)
        {
            if (_braziers[index].Lit) return;
            _braziers[index].Lit = true;
            Agent.Emit(new AiEvent { Kind = AiEventKind.Lights, Id = "lit", Position = _braziers[index].Position, Value = 1 });
        }

        private void ExtinguishBraziers(AiAgent a)
        {
            int n = 0;
            for (int i = 0; i < _braziers.Length; i++) if (_braziers[i].Lit) { _braziers[i].Lit = false; n++; }
            if (n > 0) a.Emit(new AiEvent { Kind = AiEventKind.Lights, Value = n });
        }

        /// <summary>True when a point is inside a lit brazier circle.</summary>
        public bool InLitBrazier(Position3 point)
        {
            foreach (ArenaLight b in _braziers) if (b.Lit && AiMath.Dist(b.Position, point) <= _brazierRadius) return true;
            return false;
        }

        /// <inheritdoc/>
        public override double SanityRateAt(Position3 point)
        {
            if (!Encounter.Started || !Agent.Monster.IsAlive) return 0;
            if (HardEnraged) return -_hardSanity;
            return InLitBrazier(point) ? _brazierSanity : -Encounter.AmbientSanity;
        }

        private void OnTransition(EncounterPhase p)
        {
            AiAgent a = Agent;
            if (Encounter.PhaseIndex == 1) ExtinguishBraziers(a);
            if (p.TransitionWater != null && p.TransitionWater != Encounter.Water)
            {
                // Low Tide drains in one breath (drain_s), not over the whole transition.
                bool drain = Encounter.Phases[Encounter.PhaseIndex].Water == p.TransitionWater && Encounter.PhaseIndex == Encounter.Phases.Count - 1;
                Encounter.SetWater(p.TransitionWater, drain ? _drainS : p.TransitionS);
            }
        }

        private void OnPhase(EncounterPhase p)
        {
            if (SoftEnraged) Encounter.RefreshAttackSpeed();
        }

        /// <summary>P1 tide step: ankle to knee (the first transition's water, <c>w1</c>), once, over 2 s.</summary>
        private void RiseTide()
        {
            _risen = true;
            Encounter.SetWater(Encounter.Phases[1].TransitionWater ?? Encounter.Phases[1].Water, 2.0);
        }

        /// <inheritdoc/>
        protected override double Leash(AiAgent a) => Encounter.PhaseIndex == 0 ? _daisRadius : 0;

        /// <inheritdoc/>
        protected override void TickEncounter(AiAgent a, double dt)
        {
            if (Encounter.PhaseIndex == 0 && !Encounter.InTransition && !_risen &&
                (a.LifeFraction * 100 <= _riseHp + 1e-9 || Encounter.PhaseTime >= _riseS))
                RiseTide();
            if (!SoftEnraged && (Encounter.FightTime >= _softS || (Encounter.CurrentId == _softPhase && Encounter.PhaseTime >= _softPhaseS)))
            {
                SoftEnraged = true;
                Encounter.ExtraAttackSpeedPct = _softSpeed;
                if (!Encounter.InTransition) Encounter.RefreshAttackSpeed();
                Encounter.SetWater(_softWater, _softRise);
                a.Emit(new AiEvent { Kind = AiEventKind.Enrage, Id = "soft", Value = _softSpeed });
            }
            if (!HardEnraged && Encounter.FightTime >= _hardS)
            {
                HardEnraged = true;
                a.Emit(new AiEvent { Kind = AiEventKind.Enrage, Id = "hard", Value = _hardSanity });
            }
        }

        /// <inheritdoc/>
        public override double IntervalOf(AiAgent a, AiAttack attack) =>
            SoftEnraged && attack.Id == ReturnId ? _softTide : attack.TriggerValues[0];

        /// <inheritdoc/>
        public override void OnAttackStarted(AiAgent a, AiAttack attack)
        {
            if (attack.Id == NoticesId)
            {
                for (int i = 0; i < _braziers.Length; i++) _braziers[i].Lit = true;
                a.Emit(new AiEvent { Kind = AiEventKind.Lights, Id = "lit", Value = _braziers.Length });
                a.AddTimedModifier(new StatModifier("damage_taken_pct", ModifierKind.Flat, _noticesPct, NoticesSource), a.ScaledWindup(attack, 0) + 1.0);
            }
            else if (attack.Id == SpearId) _spearCasts++;
            else if (attack.Id == LashId) _lashCasts++;
        }

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            if (attack.Id == SurgeId || attack.Id == ReturnId) ExtinguishBraziers(a);
            if (attack.Id == _riseAttack && Encounter.PhaseIndex == 0 && !Encounter.InTransition && !_risen) RiseTide();
        }

        /// <inheritdoc/>
        public override bool KeepHit(AiAgent a, ref AttackRequest request)
        {
            string id = request.Attack?.Id;
            if ((id == SermonId || id == NoticesId) && InLitBrazier(a.World.PlayerPosition)) return false;
            return true;
        }

        /// <inheritdoc/>
        public override double RotationOffset(AiAgent a) => 45.0 * Math.Max(0, _spearCasts - 1);

        /// <inheritdoc/>
        public override double SweepSign(AiAgent a) => _lashCasts % 2 == 0 ? -1 : 1;

        /// <inheritdoc/>
        public override void OnDeath(AiAgent a)
        {
            Encounter.Waves.DespawnAll("boss_dead");
            a.RemoveTimedModifier(NoticesSource);
            EscapeLeft = _escapeS;
            a.Emit(new AiEvent { Kind = AiEventKind.Escape, Duration = _escapeS, Value = EscapeWaterMps });
        }

        /// <inheritdoc/>
        public override bool KeepsTicking(AiAgent a) => EscapeLeft > 0;

        /// <inheritdoc/>
        public override void TickDead(AiAgent a, double dt)
        {
            if (EscapeLeft <= 0) return;
            EscapeLeft -= dt;
            if (EscapeLeft <= 0)
            {
                EscapeLeft = 0;
                EscapeFinished = true;
                a.Emit(new AiEvent { Kind = AiEventKind.Escape, Duration = 0 });
            }
        }
    }
}

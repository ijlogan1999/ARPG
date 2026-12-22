using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DrownedStar.Game.Skills
{
    /// <summary>
    /// What a Rite or an enemy attack looks like (rites.json <c>presentation.vfx</c>, ART_DIRECTION 1.3 and 7.3): warnings on
    /// the ground that fill from the edge, projectiles with a trail, zones, and what flies about when something is struck.
    /// Shows Core objects; holds no rules.
    /// </summary>
    public sealed class RiteEffects : IDisposable
    {
        private const float GroundOffset = 0.03f, ImpactFlash = 0.15f, BulletSpeed = 40, TrailStep = 0.45f, WidestSlam = 6, OwnStrength = 0.6f; // the enemy's marks must be the ones that stand out
        /// <summary>Bone white: areas of the player's own Rites.</summary>
        private static readonly Color Bone = new Color32(0xE8, 0xD8, 0xA8, 255);
        private static readonly Color Danger = new Color32(0xFF, 0x5A, 0x1F, 255), Cold = new Color32(0xBF, 0xD6, 0xD8, 255), Lightning = new Color32(0xD8, 0xE8, 0xFF, 255);
        private static readonly Color FireLight = new Color(1, 0.55f, 0.22f), HueLight = new Color32(0x7B, 0x3C, 0xFF, 255), ColdLight = new Color(0.6f, 0.85f, 1);

        private sealed class Warning
        {
            public GroundMark Mark;
            public float Delay, Life, Grow, Age, Strength = 1;
        }

        private sealed class ObjectView
        {
            public GameObject Object;
            public GroundMark Mark;
            public Vector3 Last;
            public float Turn, Next;
            public Action<ObjectView, Vector3> Trail;
        }

        private readonly Transform _root;
        private readonly EffectSet _set;
        private readonly ViewCatalog _views;
        private readonly GameSession _session;
        private readonly List<Warning> _warnings = new List<Warning>();
        private readonly Dictionary<RiteObject, ObjectView> _objects = new Dictionary<RiteObject, ObjectView>();
        private readonly List<RiteObject> _done = new List<RiteObject>();
        private readonly Dictionary<GroundHazard, ObjectView> _hazards = new Dictionary<GroundHazard, ObjectView>();
        private readonly List<GroundHazard> _gone = new List<GroundHazard>();
        private float _bodies;

        /// <summary>Creates the effects and listens to the session.</summary>
        public RiteEffects(Transform root, ViewCatalog views, GameSession session, Particles particles)
        {
            _root = root;
            _views = views;
            _set = views.Effects;
            _session = session;
            Particles = particles;
            Beams = new Beams(_set, root);
            session.Rites.Spawned += OnSpawned;
            session.Rites.Struck += OnStruck;
            session.Rites.AllySpawned += a => AllyView.Create(a, views, particles, root);
            session.Rites.TestifyStarted += OnTestify;
            session.Rites.TestifyStruck += _ => Slam(_session.Player.Position.ToUnity(), 4, false);
            session.MonsterHit += OnMonsterHit;
            session.PlayerHit += OnPlayerHit;
            session.EnemyAttacks.Impact += OnEnemyImpact;
        }

        /// <summary>Lifts every mark on the ground, where water or a step covers it.</summary>
        public float Surface { get; set; }
        /// <summary>Everything that flies about.</summary>
        public Particles Particles { get; }
        /// <summary>Lines of light.</summary>
        public Beams Beams { get; }
        /// <summary>Number of Rite objects and warnings currently shown.</summary>
        public int Shown => _objects.Count + _warnings.Count;

        /// <summary>Stops listening.</summary>
        public void Dispose()
        {
            _session.Rites.Spawned -= OnSpawned;
            _session.Rites.Struck -= OnStruck;
            _session.MonsterHit -= OnMonsterHit;
            _session.PlayerHit -= OnPlayerHit;
            _session.EnemyAttacks.Impact -= OnEnemyImpact;
            Beams.Dispose();
        }

        // ------------------------------------------------------------------ enemies

        /// <summary>Draws an enemy's warning: it fills up and strikes when full.</summary>
        public void ShowTelegraph(in TelegraphRequest t)
        {
            bool eldritch = t.Colour == TelegraphColour.Eldritch, ring = t.Area.Shape == TelegraphShape.Ring || t.Area.Shape == TelegraphShape.SafeRing;
            GroundMark mark = MarkFor("Telegraph " + t.AttackId, t.Area, ColorOf(t.Colour), eldritch ? GroundLook.Eldritch : GroundLook.Plain);
            if (mark == null) return;
            if (t.Unblockable && !eldritch) mark.Rim = new Color(1.6f, 0.25f, 0.2f);
            Vector3 direction = t.Area.Direction.ToUnity();
            AddWarning(mark, t.Area.Origin.ToUnity(), direction, (float)t.Delay, (float)(t.Duration + t.Travel), t.Area.Shape != TelegraphShape.SafeRing);
        }

        private void OnEnemyImpact(AttackRequest a)
        {
            Vector3 at = Ground(a.Area.Origin), along = a.Area.Direction.ToUnity();
            string attack = a.Attack?.Id ?? "";
            float reach = (float)Math.Max(0.6, a.Area.Radius);
            bool gun = attack.Contains("shot") || attack.Contains("gun") || attack.Contains("rifle") || attack.Contains("tommy");
            if (a.Area.Shape == TelegraphShape.Line)
            {
                Vector3 end = at + along * (float)a.Area.Length;
                if (gun)
                {
                    Vector3 muzzle = at + Vector3.up * 1.3f + along * 0.6f;
                    Beams.Draw(muzzle, end + Vector3.up * 1.1f, new Color(1, 0.8f, 0.5f), 0.07f, 0.12f);
                    Particles.Burst(Stuff.Flash, muzzle, 1, scale: 0.7f);
                    Particles.Burst(Stuff.Smoke, muzzle, 2, along, 0.5f);
                    Particles.Burst(Stuff.Sparks, end + Vector3.up * 0.3f, 4);
                    Particles.Flare(muzzle, FireLight, 700, 6, 0.08f);
                }
                else for (float d = 0.6f; d < a.Area.Length; d += 1.3f) Element(ColourOf(a), at + along * d, (float)a.Area.Width * 0.5f, 3);
                return;
            }
            if (a.Area.Shape == TelegraphShape.Cone) at += along * (reach * 0.6f);
            if (reach < 1 && a.Area.Shape == TelegraphShape.Cone) return;
            Element(ColourOf(a), at, reach * 0.7f, Mathf.Clamp(Mathf.RoundToInt(reach * 4), 4, 22));
            if (reach >= 2.5f && a.Area.Shape == TelegraphShape.Circle) Slam(at, reach, ColourOf(a) == DamageType.Eldritch);
        }

        private static DamageType ColourOf(in AttackRequest a)
        {
            switch (a.Attack?.Colour)
            {
                case "fire": return DamageType.Fire;
                case "cold": return DamageType.Cold;
                case "lightning": return DamageType.Lightning;
                case "eldritch": return DamageType.Eldritch;
                default: return DamageType.Physical;
            }
        }

        // ------------------------------------------------------------------ bursts

        // What an element throws about over a round place.
        private void Element(DamageType type, Vector3 at, float radius, int count)
        {
            switch (type)
            {
                case DamageType.Fire:
                    Particles.Burst(Stuff.Flame, at, count / 2 + 1, radius: radius);
                    Particles.Burst(Stuff.Embers, at, count, radius: radius);
                    break;
                case DamageType.Cold:
                    Particles.Burst(Stuff.Water, at, count, radius: radius * 0.6f);
                    Particles.Burst(Stuff.Frost, at, count / 2 + 1, radius: radius);
                    break;
                case DamageType.Lightning:
                    Particles.Burst(Stuff.Arcs, at + Vector3.up * 0.4f, count / 3 + 1, radius: radius);
                    Particles.Burst(Stuff.Sparks, at, count, radius: radius, tint: Lightning);
                    break;
                case DamageType.Eldritch:
                    Particles.Burst(Stuff.HueMotes, at, count, radius: radius);
                    Particles.Burst(Stuff.HueLetters, at + Vector3.up * 0.3f, count / 4, radius: radius);
                    break;
                default:
                    Particles.Burst(Stuff.Dust, at, count, radius: radius);
                    break;
            }
        }

        // Something heavy came down.
        private void Slam(Vector3 at, float radius, bool hue)
        {
            Particles.Burst(Stuff.Cracks, at, scale: Mathf.Min(radius, WidestSlam) * 1.8f);
            // A wider blow is shown by its mark; the ring as a picture would only be a blur across the screen.
            if (radius <= WidestSlam) Particles.Burst(hue ? Stuff.HueRing : Stuff.Ring, at, scale: radius * 2.2f);
            Particles.Burst(Stuff.Dust, at, Mathf.RoundToInt(6 + radius * 4), radius: radius * 0.8f, scale: 1.5f);
        }

        private void Explosion(Vector3 at, float radius)
        {
            Particles.Burst(Stuff.Flash, at + Vector3.up * 0.6f, scale: radius * 1.6f);
            Particles.Burst(Stuff.Flame, at, 12, radius: radius * 0.6f, scale: 1.5f);
            Particles.Burst(Stuff.Embers, at, 22, radius: radius * 0.5f, speed: 2.2f);
            Particles.Burst(Stuff.Sparks, at + Vector3.up * 0.2f, 14, speed: 1.2f);
            Particles.Burst(Stuff.Smoke, at + Vector3.up * 0.5f, 8, radius: radius * 0.5f, scale: 1.5f);
            Particles.Burst(Stuff.Scorch, at, scale: radius * 1.9f);
            Particles.Flare(at + Vector3.up, FireLight, 5000, radius * 4 + 4, 0.35f);
        }

        // An area of the player strikes.
        private void OnStruck(RiteArea a)
        {
            Vector3 at = Ground(a.Position), along = a.Forward.ToUnity();
            float r = (float)a.Reach;
            switch (a.RiteId)
            {
                case "rite_brine_sigil":
                    Particles.Burst(Stuff.Water, at, 34, Vector3.up, 1.3f, 1.5f, r * 0.45f);
                    Particles.Burst(Stuff.Frost, at, 14, radius: r);
                    Particles.Burst(Stuff.Ripple, at, scale: r * 2.2f);
                    Particles.Burst(Stuff.Ring, at, scale: r * 2, tint: ColdLight);
                    Particles.Flare(at + Vector3.up * Mathf.Clamp(r * 0.6f, 1, 4), ColdLight, 1500, r * 3, 0.3f);
                    break;
                case "rite_bathtub_firebomb":
                    Explosion(at, r);
                    Particles.Burst(Stuff.Shards, at + Vector3.up * 0.2f, 10, tint: new Color(0.35f, 0.2f, 0.08f));
                    break;
                case "rite_tripwire_charge":
                    Explosion(at, r);
                    Particles.Burst(Stuff.Dust, at, 14, radius: r * 0.5f, scale: 1.6f, speed: 1.6f);
                    Particles.Burst(Stuff.Shards, at, 12, tint: new Color(0.3f, 0.22f, 0.14f));
                    break;
                case "rite_impossible_angle":
                    Particles.Burst(Stuff.HueFlash, at + Vector3.up, scale: r);
                    Particles.Burst(Stuff.HueRing, at, scale: r * 2);
                    Particles.Burst(Stuff.Shards, at + Vector3.up, 12, tint: new Color(0.12f, 0.08f, 0.17f));
                    Particles.Flare(at + Vector3.up * Mathf.Clamp(r * 0.6f, 1, 4), HueLight, 2500, r * 3, 0.25f);
                    break;
                case "rite_open_the_eye":
                    if (r > 4) break;
                    Beams.Draw(at, at + Vector3.up * 14, Color.white, Particles.Gentle ? 0.5f : 1.1f, Particles.Gentle ? 0.6f : 0.3f, true);
                    Particles.Burst(Stuff.HueRing, at, scale: r * 2.4f);
                    Particles.Burst(Stuff.HueMotes, at, 10, radius: r * 0.6f, speed: 1.6f);
                    Particles.Burst(Stuff.Scorch, at, scale: r * 1.6f, life: 0.4f);
                    Particles.Flare(at + Vector3.up * 1.5f, HueLight, 3000, 8, 0.25f);
                    break;
                case "rite_breakwater_slam":
                    Slam(at, r, false);
                    Particles.Burst(Stuff.Water, at, 22, Vector3.up, 1, 1.2f, r * 0.8f);
                    Particles.Burst(Stuff.Shards, at, 12, radius: r * 0.6f, tint: new Color(0.2f, 0.19f, 0.18f));
                    break;
                case "rite_leap_of_faith":
                    Slam(at, r, false);
                    Particles.Burst(Stuff.Gold, at, 24, radius: r * 0.7f, speed: 1.6f);
                    Particles.Burst(Stuff.Ripple, at, scale: r * 2.4f);
                    Particles.Flare(at + Vector3.up * Mathf.Clamp(r * 0.6f, 1, 4), new Color(1, 0.85f, 0.55f), 2500, r * 3, 0.35f);
                    break;
                case "rite_threshold_ward":
                    Particles.Burst(Stuff.Frost, at, 26, radius: r, speed: 1.5f);
                    Particles.Burst(Stuff.Shards, at + Vector3.up, 16, tint: new Color(0.6f, 0.75f, 0.8f));
                    Particles.Burst(Stuff.Ring, at, scale: r * 2, tint: ColdLight);
                    break;
                case "rite_unheard_threnody":
                    for (int i = 0; i < 3; i++)
                    {
                        Vector3 side = Quaternion.Euler(0, UnityEngine.Random.Range(-0.45f, 0.45f) * (float)a.AngleDeg, 0) * along;
                        Beams.Draw(at + Vector3.up * 1.2f + side * 0.5f, at + Vector3.up + side * r, i == 0 ? Lightning : Color.white, 0.09f, 0.22f, i > 0, 0.16f);
                    }
                    break;
                case "rite_call_the_undertow":
                    Particles.Burst(Stuff.Water, at, 20, Vector3.up, 1.1f, 1, r * 0.7f);
                    Particles.Burst(Stuff.Ichor, at, 14, Vector3.up, 1.5f, 1.2f, r * 0.7f);
                    Particles.Burst(Stuff.Ripple, at, scale: r * 2.2f);
                    break;
                case "rite_driftwood_saint":
                    Particles.Burst(Stuff.Ring, at, scale: r * 2, tint: FireLight);
                    Particles.Burst(Stuff.Embers, at, 10, radius: r * 0.5f);
                    break;
                case "rite_tolling_bell":
                    Particles.Burst(Stuff.Ring, at, scale: r * 2, life: 1.8f, tint: new Color(1, 0.8f, 0.4f));
                    Particles.Burst(Stuff.Ring, at, scale: r * 1.3f, life: 1.8f, tint: new Color(1, 0.8f, 0.4f));
                    break;
                case "rite_anchor_sweep":
                case "rite_knuckle_sermon":
                    Swing(at, along, r, (float)a.AngleDeg, a.RiteId == "rite_anchor_sweep");
                    break;
                default:
                    Element(ElementOf(a.Spawn?.Hit), at, r * 0.7f, Mathf.Clamp(Mathf.RoundToInt(r * 5), 5, 22));
                    break;
            }
        }

        // The arc a fist or an anchor drew through the air.
        private void Swing(Vector3 at, Vector3 along, float reach, float angle, bool heavy)
        {
            Vector3 last = Vector3.zero;
            int n = heavy ? 9 : 5;
            for (int i = 0; i <= n; i++)
            {
                Vector3 p = at + Vector3.up * 1.1f + Quaternion.Euler(0, (i / (float)n - 0.5f) * Mathf.Min(angle, 200), 0) * along * (reach * 0.8f);
                if (i > 0) Beams.Draw(last, p, heavy ? new Color(0.45f, 0.75f, 0.72f) : new Color(1, 0.82f, 0.55f) * 0.6f, heavy ? 0.3f : 0.12f, 0.14f + i * 0.012f);
                if (heavy) Particles.Burst(Stuff.Water, p, 2, along, 0.8f, 0.6f);
                last = p;
            }
            if (heavy) Particles.Burst(Stuff.Dust, at + along * (reach * 0.6f), 8, radius: reach * 0.5f);
        }

        private void OnMonsterHit(MonsterHitInfo h)
        {
            if (h.Result.Ignored || h.Result.HitDamage.Total <= 0) return;
            string who = h.Target.Profile.Enemy.Id;
            Vector3 at = h.Target.Position.ToUnity() + Vector3.up * Mathf.Clamp((float)RiteExecutor.BodyRadius(h.Target) * 2, 0.35f, 1.2f);
            Vector3 away = at - _session.Player.Position.ToUnity();
            away.y = 0.3f;
            bool much = h.Result.IsCrit || h.Result.Killed;
            Particles.Burst(Inside(who), at, much ? 12 : 6, away, much ? 1.3f : 1, much ? 1.3f : 1, tint: InsideTint(who));
            if (h.Result.Killed) Particles.Burst(Stuff.Stain, Ground(h.Target.Position), scale: 1.6f, tint: Inside(who) == Stuff.Blood ? (Color?)null : new Color(0.02f, 0.03f, 0.03f));
            DamageType type = Strongest(t => h.Result.HitDamage[t]);
            switch (h.Template.RiteId)
            {
                case "rite_torn_page":
                    Particles.Burst(Stuff.AshLetters, at, 8);
                    Particles.Burst(Stuff.HueMotes, at, 3);
                    break;
                case "rite_wrong_coloured_round":
                    Particles.Burst(Stuff.HueFlash, at, scale: 1.4f);
                    Particles.Burst(Stuff.HueMotes, at, 12, speed: 2);
                    Particles.Flare(at, HueLight, 1500, 6, 0.2f);
                    break;
                case "rite_knuckle_sermon":
                    Particles.Burst(Stuff.Flash, at, scale: much ? 0.8f : 0.5f);
                    Particles.Burst(Stuff.Dust, at, 3, away, 0.6f);
                    break;
                case "rite_unheard_threnody": Particles.Burst(Stuff.Arcs, at, 1); break;
                default:
                    if (type != DamageType.Physical) Element(type, at, 0.25f, 5);
                    else if ((h.Template.Tags & SkillTags.Melee) == 0) Particles.Burst(Stuff.Sparks, at, 4, -away);
                    break;
            }
            if (h.Result.IsCrit) Particles.Burst(Stuff.Glint, at, scale: 1.3f);
        }

        private void OnPlayerHit(AttackRequest request, Core.Combat.DamageResult result)
        {
            if (result.Damage.Total <= 0) return;
            Vector3 at = _session.Player.Position.ToUnity() + Vector3.up * 1.1f;
            Particles.Burst(Stuff.Blood, at, result.Damage.Total > _session.Player.Life.Max * 0.15 ? 10 : 4);
            DamageType type = Strongest(t => result.Damage[t]);
            if (type != DamageType.Physical) Element(type, at, 0.3f, 5);
        }

        // What comes out of them.
        private static Stuff Inside(string enemy)
        {
            if (enemy.Contains("scarecrow") || enemy.Contains("husk") || enemy.Contains("angle")) return Stuff.Shards;
            if (enemy.Contains("moth") || enemy.Contains("colour")) return Stuff.HueMotes;
            return enemy.Contains("gunman") || enemy.Contains("rats") || enemy.Contains("heifer") || enemy.Contains("deacon") || enemy.Contains("orchard") ? Stuff.Blood : Stuff.Ichor;
        }

        private static Color? InsideTint(string enemy) =>
            enemy.Contains("scarecrow") ? new Color(0.5f, 0.42f, 0.22f) : enemy.Contains("husk") ? new Color(0.4f, 0.4f, 0.41f) : enemy.Contains("angle") ? new Color(0.12f, 0.08f, 0.17f) : (Color?)null;

        // ------------------------------------------------------------------ every frame

        /// <summary>Moves the visuals and removes finished ones.</summary>
        public void Tick(float dt)
        {
            for (int i = _warnings.Count - 1; i >= 0; i--)
            {
                Warning w = _warnings[i];
                if (w.Delay > 0) { w.Delay -= dt; continue; }
                if (!w.Mark.Object.activeSelf) w.Mark.Object.SetActive(true);
                w.Age += dt;
                if (w.Grow > 0) w.Mark.Fill = Mathf.Clamp01(w.Age / w.Grow);
                if (w.Age > w.Life - ImpactFlash) w.Mark.Alpha = Mathf.Clamp01((w.Life - w.Age) / ImpactFlash) * w.Strength;
                if (w.Age < w.Life) continue;
                w.Mark.Destroy();
                _warnings.RemoveAt(i);
            }
            ShowHazards(dt);
            Bodies(dt);
            _done.Clear();
            foreach (KeyValuePair<RiteObject, ObjectView> v in _objects)
            {
                ObjectView view = v.Value;
                Vector3 at = Place(v.Key);
                view.Object.transform.position = at;
                if (view.Turn != 0) view.Object.transform.Rotate(view.Turn * dt, 0, 0, Space.Self);
                if (view.Trail != null)
                    if (v.Key is RiteProjectile)
                        for (int k = 0; k < 8 && (at - view.Last).magnitude > TrailStep; k++) { view.Last = Vector3.MoveTowards(view.Last, at, TrailStep); view.Trail(view, view.Last); }
                    else if ((view.Next -= dt) <= 0) { view.Next = 0.12f; view.Trail(view, at); }
                if (v.Key.Done) _done.Add(v.Key);
            }
            foreach (RiteObject o in _done)
            {
                Remove(_objects[o]);
                _objects.Remove(o);
            }
            Particles.Tick(dt);
            Beams.Tick(dt);
        }

        private static void Remove(ObjectView v)
        {
            if (v.Mark != null) v.Mark.Destroy();
            else Object.Destroy(v.Object);
        }

        // Burning, frozen, cursed: seen on the body for as long as it lasts.
        private void Bodies(float dt)
        {
            if ((_bodies -= dt) > 0) return;
            _bodies = 0.14f;
            Core.Combat.AilmentSystem ailments = _session.Combat.Ailments;
            foreach (AiAgent a in _session.Director.Agents)
            {
                if (!a.Monster.IsAlive || a.DistToPlayer > 26) continue;
                float r = Mathf.Max(0.25f, (float)RiteExecutor.BodyRadius(a));
                Vector3 feet = a.Position.ToUnity(), middle = feet + Vector3.up * r * 1.8f;
                Ail(ailments, a.Monster, feet, middle, r);
                foreach (StatusApplication s in _session.Statuses.On(a.Monster.Stats)) Cursed(s.StatusId, feet + Vector3.up * (1.2f + r * 2.2f));
            }
            Vector3 me = _session.Player.Position.ToUnity();
            Ail(ailments, _session.Player, me, me + Vector3.up, 0.3f);
        }

        private void Ail(Core.Combat.AilmentSystem ailments, IDamageable who, Vector3 feet, Vector3 middle, float r)
        {
            if (ailments.Has(who, AilmentType.Burn)) { Particles.Burst(Stuff.Flame, middle, 1, radius: r, scale: 0.6f); Particles.Burst(Stuff.Embers, middle, 1, radius: r); }
            if (ailments.Has(who, AilmentType.Bleed) && UnityEngine.Random.value < 0.5f) Particles.Burst(Stuff.Blood, middle, 1, Vector3.down, 0.7f, 0.3f, r);
            if (ailments.Has(who, AilmentType.Freeze)) Particles.Burst(Stuff.Frost, middle, 2, radius: r * 1.3f, speed: 0.3f);
            else if (ailments.Has(who, AilmentType.Chill) && UnityEngine.Random.value < 0.6f) Particles.Burst(Stuff.Frost, feet + Vector3.up * 0.3f, 1, radius: r, speed: 0.4f, scale: 0.7f);
            if (ailments.Has(who, AilmentType.Shock) && UnityEngine.Random.value < 0.5f) Particles.Burst(Stuff.Arcs, middle, 1, scale: 0.7f);
            if (ailments.Has(who, AilmentType.Dread)) Particles.Burst(Stuff.HueMotes, middle, 1, radius: r, scale: 0.7f);
        }

        private void Cursed(string status, Vector3 over)
        {
            if (status.Contains("unwritten")) Particles.Burst(Stuff.HueLetters, over, 1, speed: 0.25f, radius: 0.3f, scale: 0.9f, life: 0.6f);
            else if (status.Contains("mark")) Particles.Burst(Stuff.Glint, over, 1, scale: 0.9f, tint: new Color(1.4f, 1.4f, 1.35f));
            else if (status.Contains("toll")) Particles.Burst(Stuff.Gold, over, 1, speed: 0.3f, radius: 0.2f);
        }

        // What enemies left on the ground, for as long as it works.
        private void ShowHazards(float dt)
        {
            foreach (GroundHazard h in _session.Hazards)
            {
                if (_hazards.TryGetValue(h, out ObjectView shown))
                {
                    if ((shown.Next -= dt) > 0) continue;
                    shown.Next = 0.16f;
                    float along = UnityEngine.Random.Range(-1f, 1f) * (float)h.HalfLength;
                    Vector3 spot = Ground(h.Position) + h.Direction.ToUnity() * along;
                    if (h.Id.StartsWith("burning")) { Particles.Burst(Stuff.Flame, spot, 1, radius: (float)h.Radius * 0.8f); Particles.Burst(Stuff.Embers, spot, 1, radius: (float)h.Radius); }
                    else if (h.Id == "grey_patch") Particles.Burst(Stuff.HueMotes, spot, 1, radius: (float)h.Radius, scale: 0.7f, speed: 0.4f);
                    continue;
                }
                bool strip = h.HalfLength > 0;
                (GroundLook look, Color color) = HazardLook(h.Id);
                GroundMark mark = strip ? GroundMark.Strip("Hazard " + h.Id, (float)h.Radius * 2, (float)h.HalfLength * 2, color, look, _set.Ground, _root)
                    : GroundMark.Sector("Hazard " + h.Id, (float)h.Radius, 0, 360, color, look, _set.Ground, _root);
                Vector3 way = h.Direction.ToUnity(), at = h.Position.ToUnity();
                if (strip) mark.Object.transform.rotation = Quaternion.LookRotation(way);
                mark.Object.transform.position = (strip ? at - way * (float)h.HalfLength : at) + Vector3.up * (Surface + GroundOffset * 0.7f);
                _hazards[h] = new ObjectView { Object = mark.Object, Mark = mark };
                if (h.Id == "drum_explosion") Explosion(at, (float)h.Radius);
            }
            _gone.Clear();
            foreach (GroundHazard h in _hazards.Keys) if (h.Done) _gone.Add(h);
            foreach (GroundHazard h in _gone)
            {
                Remove(_hazards[h]);
                _hazards.Remove(h);
            }
        }

        private static (GroundLook, Color) HazardLook(string id)
        {
            switch (id)
            {
                case "burning_ground":
                case "burning_trail":
                case "drum_explosion": return (GroundLook.Fire, Color.white);
                case "grey_patch": return (GroundLook.Blight, new Color(0.35f, 0.35f, 0.36f, 0.7f));
                case "salt_line": return (GroundLook.Salt, new Color(0.9f, 0.9f, 0.85f, 0.85f));
                default: return (GroundLook.Water, new Color(0.05f, 0.17f, 0.17f, 0.75f)); // brine and flood water
            }
        }

        private Vector3 Ground(Position3 p)
        {
            Vector3 at = p.ToUnity();
            if (Surface > 0) at.y = Surface;
            return at;
        }

        private static Vector3 Place(RiteObject o) =>
            o.Position.ToUnity() + Vector3.up * (o is RiteProjectile p ? (float)p.Height : o is RiteTrap ? 0.1f : GroundOffset);

        // ------------------------------------------------------------------ the player's Rites

        private void OnSpawned(RiteObject o)
        {
            switch (o)
            {
                case RiteProjectile p: Projectile(p); break;
                case RiteArea a:
                    if (a.DelayS < 0.05) break; // struck at once: nothing to warn of
                    GroundMark mark = a.Shape == RiteShape.Line ? GroundMark.Strip("Rite area " + a.RiteId, (float)a.WidthM, (float)a.Reach, Bone, GroundLook.Plain, _set.Ground, _root)
                        : GroundMark.Sector("Rite area " + a.RiteId, (float)a.Reach, 0, a.Shape == RiteShape.Cone ? (float)a.AngleDeg : 360, Bone, GroundLook.Plain, _set.Ground, _root);
                    mark.Base = 0.05f;
                    mark.Alpha = OwnStrength;
                    AddWarning(mark, a.Position.ToUnity(), a.Forward.ToUnity(), 0, (float)a.DelayS, true, OwnStrength);
                    if (a.RiteId == "rite_brine_sigil") Particles.Burst(Stuff.Circle, Ground(a.Position), scale: (float)a.Reach * 2);
                    break;
                case RiteZone z:
                    bool burns = z.RiteId == "rite_bathtub_firebomb";
                    float r = (float)z.Radius;
                    ObjectView zone = Disc(z, r, z.RiteId == "rite_colour_blight" ? GroundLook.Blight : burns ? GroundLook.Fire : GroundLook.Water,
                        z.RiteId == "rite_call_the_undertow" ? new Color(0.02f, 0.06f, 0.07f, 0.9f) : new Color(0.08f, 0.2f, 0.2f, 0.7f));
                    if (burns) zone.Trail = (_, at) => { Particles.Burst(Stuff.Flame, at, 2, radius: r * 0.8f); Particles.Burst(Stuff.Embers, at, 1, radius: r); };
                    else if (z.RiteId == "rite_colour_blight") zone.Trail = (_, at) => Particles.Burst(Stuff.HueMotes, at, 1, radius: r, speed: 0.4f);
                    else zone.Trail = (_, at) => { Particles.Burst(Stuff.Ripple, at, 1, radius: r * 0.7f, scale: 1.1f); Particles.Burst(Stuff.Ichor, at, 1, Vector3.up, radius: r * 0.8f, speed: 0.7f); };
                    break;
                case RiteBarrage b:
                    GroundMark ring = GroundMark.Sector("Ground " + b.RiteId, (float)b.Radius, (float)b.Radius - 0.14f, 360, Bone, GroundLook.Eldritch, _set.Ground, _root);
                    Track(b, ring.Object, ring);
                    break;
                case RiteLight l:
                    ObjectView light = Disc(l, (float)l.Radius, GroundLook.Light, new Color(1, 0.7f, 0.35f, 0.3f));
                    light.Trail = (_, at) => Particles.Burst(Stuff.Gold, at, 1, radius: (float)l.Radius * 0.6f, speed: 0.5f);
                    break;
                case RiteTrap t:
                    GameObject trap = Solid(PrimitiveType.Cylinder, "Trap " + t.RiteId, new Color(0.35f, 0.05f, 0.04f), new Vector3(0.22f, 0.16f, 0.22f), _root);
                    ObjectView set = Track(t, trap, null);
                    set.Trail = (v, at) => { v.Next = 0.7f; if (t.ArmLeft <= 0) Particles.Burst(Stuff.Glint, at + Vector3.up * 0.25f, scale: 0.7f, tint: new Color(1.5f, 0.25f, 0.15f)); };
                    GroundMark reach = GroundMark.Sector("Trigger", (float)t.TriggerRadius, (float)t.TriggerRadius - 0.08f, 360, Bone, GroundLook.Plain, _set.Ground, _root);
                    reach.Object.transform.position = Ground(t.Position) + Vector3.up * GroundOffset;
                    reach.Object.transform.SetParent(trap.transform, true);
                    break;
            }
        }

        private void Projectile(RiteProjectile p)
        {
            Vector3 way = p.Direction.ToUnity();
            GameObject go;
            Action<ObjectView, Vector3> trail = null;
            float turn = 0;
            if (p.Spawn.Behaviour.SpeedMps >= BulletSpeed)
            {
                go = new GameObject("Projectile " + p.RiteId); // a bullet is only seen as a streak
                bool wrong = p.RiteId == "rite_wrong_coloured_round";
                trail = (v, at) => Beams.Draw(at - way * (wrong ? 1.4f : 0.9f), at, new Color(1, 0.78f, 0.5f), wrong ? 0.34f : 0.045f, wrong ? 0.5f : 0.09f, wrong);
            }
            else if (p.RiteId == "rite_torn_page")
            {
                go = Solid(PrimitiveType.Cube, "Projectile " + p.RiteId, new Color(0.75f, 0.68f, 0.5f), new Vector3(0.26f, 0.02f, 0.36f), _root);
                GameObject rim = Solid(PrimitiveType.Cube, "Edge", Color.white, new Vector3(1.18f, 0.6f, 1.14f), go.transform);
                rim.GetComponent<Renderer>().sharedMaterial = _set.HueSolid;
                rim.transform.localPosition = Vector3.down * 0.4f;
                trail = (v, at) => { Particles.Burst(Stuff.AshLetters, at, 1, scale: 0.7f, speed: 0.25f); Particles.Burst(Stuff.HueMotes, at, 1, scale: 0.6f, speed: 0.2f, life: 0.5f); };
            }
            else if (p.RiteId == "rite_bathtub_firebomb")
            {
                go = Solid(PrimitiveType.Capsule, "Projectile " + p.RiteId, new Color(0.22f, 0.11f, 0.04f), new Vector3(0.13f, 0.16f, 0.13f), _root);
                turn = 900;
                trail = (v, at) => { Particles.Burst(Stuff.Flame, at, 1, scale: 0.4f, speed: 0.2f); Particles.Burst(Stuff.Embers, at, 1, speed: 0.4f); };
            }
            else if (p.RiteId == "rite_relic_hurl" && _views.PropPrefab("reliquary") != null)
            {
                go = new GameObject("Projectile " + p.RiteId);
                go.transform.SetParent(_root);
                GameObject relic = Object.Instantiate(_views.PropPrefab("reliquary"), go.transform);
                foreach (Collider c in relic.GetComponentsInChildren<Collider>()) Object.Destroy(c);
                relic.transform.localScale *= 1.3f;
                turn = 1100;
                trail = (v, at) => { Particles.Burst(Stuff.Embers, at, 2, speed: 0.4f); Particles.Burst(Stuff.Smoke, at, 1, scale: 0.35f, speed: 0.2f, life: 0.5f); };
            }
            else
            {
                DamageType type = ElementOf(p.Spawn.Hit);
                float size = Mathf.Max(0.2f, (float)p.Spawn.Behaviour.HitRadiusM * 1.6f);
                go = Solid(PrimitiveType.Sphere, "Projectile " + p.RiteId, new Color(0.1f, 0.1f, 0.1f), new Vector3(size, size, size * 1.7f), _root);
                if (type == DamageType.Eldritch) go.GetComponent<Renderer>().sharedMaterial = _set.HueSolid;
                trail = (v, at) => Element(type, at, 0.05f, 1);
            }
            go.transform.SetParent(_root);
            go.transform.rotation = Quaternion.LookRotation(way);
            ObjectView view = Track(p, go, null);
            view.Trail = trail;
            view.Turn = turn;
        }

        private void OnTestify(TestifyResult t)
        {
            GroundMark mark = GroundMark.Sector("Testify", (float)t.RadiusM, 0, 360, Bone, GroundLook.Plain, _set.Ground, _root);
            AddWarning(mark, _session.Player.Position.ToUnity(), Vector3.forward, 0, (float)t.CastTimeS, true);
        }

        private ObjectView Disc(RiteObject o, float radius, GroundLook look, Color color)
        {
            GroundMark mark = GroundMark.Sector("Ground " + o.RiteId, radius, 0, 360, color, look, _set.Ground, _root);
            return Track(o, mark.Object, mark);
        }

        private ObjectView Track(RiteObject o, GameObject go, GroundMark mark)
        {
            go.transform.position = Place(o);
            return _objects[o] = new ObjectView { Object = go, Mark = mark, Last = Place(o) };
        }

        /// <summary>A small solid thing without a collider, in one colour.</summary>
        public GameObject Solid(PrimitiveType type, string name, Color color, Vector3 size, Transform parent) => Solid(type, name, color, size, parent, _set.Paper);

        /// <summary>A small solid thing without a collider, in one colour.</summary>
        public static GameObject Solid(PrimitiveType type, string name, Color color, Vector3 size, Transform parent, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localScale = size;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = material;
            var block = new MaterialPropertyBlock();
            block.SetColor("_BaseColor", color);
            r.SetPropertyBlock(block);
            return go;
        }

        private void AddWarning(GroundMark mark, Vector3 at, Vector3 direction, float delay, float strikesAfter, bool grows, float strength = 1)
        {
            if (direction.sqrMagnitude < 1e-6f) direction = Vector3.forward;
            mark.Object.transform.SetPositionAndRotation(new Vector3(at.x, Surface > 0 ? Surface + GroundOffset : at.y + GroundOffset, at.z), Quaternion.LookRotation(direction));
            mark.Object.SetActive(delay <= 0);
            _warnings.Add(new Warning { Mark = mark, Delay = delay, Grow = grows ? strikesAfter : 0, Life = strikesAfter + ImpactFlash, Strength = strength });
        }

        // ------------------------------------------------------------------ colours

        private static DamageType Strongest(Func<DamageType, double> amount)
        {
            DamageType best = DamageType.Physical;
            double most = 0;
            foreach (DamageType t in GameIds.DamageTypes)
                if (amount(t) > most) { most = amount(t); best = t; }
            return best;
        }

        private static DamageType ElementOf(HitTemplate hit) => hit == null ? DamageType.Physical : Strongest(t => hit.DamageMax[t] + hit.DotPerSecond[t]);

        private GroundMark MarkFor(string name, in AttackShape a, Color color, GroundLook look)
        {
            switch (a.Shape)
            {
                case TelegraphShape.Cone: return GroundMark.Sector(name, (float)a.Radius, 0, (float)a.AngleDeg, color, look, _set.Ground, _root);
                case TelegraphShape.Circle: return GroundMark.Sector(name, (float)a.Radius, 0, 360, color, look, _set.Ground, _root);
                case TelegraphShape.Ring: return GroundMark.Sector(name, (float)a.Radius, Mathf.Max(0, (float)(a.Radius - a.Thickness)), 360, color, look, _set.Ground, _root);
                case TelegraphShape.SafeRing: return GroundMark.Sector(name, (float)a.InnerRadius, 0, 360, color, look, _set.Ground, _root);
                case TelegraphShape.Line: return GroundMark.Strip(name, (float)a.Width, (float)a.Length, color, look, _set.Ground, _root);
                default: return null;
            }
        }

        private static Color ColorOf(TelegraphColour c)
        {
            switch (c)
            {
                case TelegraphColour.Cold: return Cold;
                case TelegraphColour.Lightning: return Lightning;
                default: return Danger;
            }
        }
    }
}

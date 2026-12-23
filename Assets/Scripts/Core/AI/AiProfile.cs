using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using Newtonsoft.Json.Linq;

namespace DrownedStar.Core.AI
{
    /// <summary>Behaviour class of an enemy (<c>enemies.json ai.archetype</c>).</summary>
    public enum AiArchetype
    {
        /// <summary>Dockhand: dormant → chase → melee.</summary>
        Brute,
        /// <summary>Gutter: orbits and attacks from behind.</summary>
        Flanker,
        /// <summary>Spitter: holds its distance and lobs, fights hand to hand up close.</summary>
        Kiter,
        /// <summary>Wall-Rats: stream from a crack, swarm, scatter.</summary>
        Swarm,
        /// <summary>Lath-Crawler: hides in walls, bursts out.</summary>
        Ambusher,
        /// <summary>Gunman: cover, suppress, reload, flank, pistol up close.</summary>
        Gunner,
        /// <summary>Hearer: holds its distance, buffs/wards allies, claws up close.</summary>
        Caster,
        /// <summary>Scarecrow: disguised until close or hit.</summary>
        Disguised,
        /// <summary>Heifer: line charge, self-stun on walls.</summary>
        Charger,
        /// <summary>Grey Husk: shambling crowd, bursts on death.</summary>
        Horde,
        /// <summary>Moth swarm: engulf, lured by light, splits.</summary>
        Moth,
        /// <summary>Diver: slow heavy, long stagger, enrage.</summary>
        Heavy,
        /// <summary>Pale Usher: stalks, steps behind the player.</summary>
        Stalker,
        /// <summary>Angle-Whelp: 90° movement, recedes into corners.</summary>
        AngleHunter,
        /// <summary>The Colour That Walks: drifts through walls, drains lights.</summary>
        Drifter,
        /// <summary>Wreck-Captain encounter.</summary>
        WreckCaptain,
        /// <summary>Orchard-Father encounter.</summary>
        OrchardFather,
        /// <summary>Lantern-Deacon encounter.</summary>
        LanternDeacon,
        /// <summary>Tide-Bishop encounter.</summary>
        TideBishop,
        /// <summary>The museum's great skeleton.</summary>
        GreatSkeleton,
    }

    /// <summary>One telegraph spec of an attack (<c>attacks[].telegraphs[]</c>).</summary>
    public sealed class AiTelegraphSpec
    {
        /// <summary>Shape.</summary>
        public TelegraphShape Shape;
        /// <summary>Anchor.</summary>
        public TelegraphAnchor Anchor;
        /// <summary>Radius.</summary>
        public double Radius;
        /// <summary>Cone arc.</summary>
        public double AngleDeg;
        /// <summary>Line/band length.</summary>
        public double Length;
        /// <summary>Line width.</summary>
        public double Width;
        /// <summary>Ring/band thickness.</summary>
        public double Thickness;
        /// <summary>Safe-ring inner radius.</summary>
        public double InnerRadius;
        /// <summary>Decal count.</summary>
        public int Count = 1;
        /// <summary>Delay between decals.</summary>
        public double Interval;
        /// <summary>Spacing between parallel/ahead decals.</summary>
        public double Spacing;
        /// <summary>Travel after the fill.</summary>
        public double Travel;
        /// <summary>Sweep degrees.</summary>
        public double SweepDeg;
        /// <summary>Closing ring.</summary>
        public bool Closing;
        /// <summary>Grab.</summary>
        public bool Grab;
        /// <summary>White rim.</summary>
        public bool Unblockable;

        /// <summary>True for ground decals (not tell/none): the 0.35 s wind-up floor applies.</summary>
        public bool IsDecal => Shape != TelegraphShape.Tell && Shape != TelegraphShape.None;

        internal static AiTelegraphSpec From(EnemyAttackTelegraph t, string attackId)
        {
            return new AiTelegraphSpec
            {
                Shape = ParseShape(t.Shape, attackId),
                Anchor = ParseAnchor(t.Anchor, attackId),
                Radius = t.RadiusM ?? 0,
                AngleDeg = t.AngleDeg ?? 0,
                Length = t.LengthM ?? 0,
                Width = t.WidthM ?? 0,
                Thickness = t.ThicknessM ?? 0,
                InnerRadius = t.InnerRadiusM ?? 0,
                Count = Math.Max(1, t.Count ?? 1),
                Interval = t.IntervalS ?? 0,
                Spacing = t.SpacingM ?? 0,
                Travel = t.TravelS ?? 0,
                SweepDeg = t.SweepDeg ?? 0,
                Closing = t.Closing ?? false,
                Grab = t.Grab ?? false,
                Unblockable = t.Unblockable ?? false,
            };
        }

        private static TelegraphShape ParseShape(string s, string id)
        {
            switch (s)
            {
                case "cone": return TelegraphShape.Cone;
                case "circle": return TelegraphShape.Circle;
                case "line": return TelegraphShape.Line;
                case "ring": return TelegraphShape.Ring;
                case "band": return TelegraphShape.Band;
                case "safe_ring": return TelegraphShape.SafeRing;
                case "tell": return TelegraphShape.Tell;
                case "none": return TelegraphShape.None;
                default: throw new InvalidOperationException("enemies.json " + id + ": unknown telegraph shape '" + s + "'");
            }
        }

        private static TelegraphAnchor ParseAnchor(string s, string id)
        {
            switch (s)
            {
                case "self": return TelegraphAnchor.Self;
                case "target": return TelegraphAnchor.Target;
                case "landing": return TelegraphAnchor.Landing;
                case "behind_target": return TelegraphAnchor.BehindTarget;
                case "wall": return TelegraphAnchor.Wall;
                case "corner": return TelegraphAnchor.Corner;
                case "corpse": return TelegraphAnchor.Corpse;
                case "arena": return TelegraphAnchor.Arena;
                case "ally": return TelegraphAnchor.Ally;
                case "ahead": return TelegraphAnchor.Ahead;
                default: throw new InvalidOperationException("enemies.json " + id + ": unknown telegraph anchor '" + s + "'");
            }
        }
    }

    /// <summary>Runtime view of one enemy attack for the AI (wind-ups, telegraphs, trigger, cooldown).</summary>
    public sealed class AiAttack
    {
        /// <summary>Index in the profile's attack list (cooldown slot).</summary>
        public int Index;
        /// <summary>Data.</summary>
        public EnemyAttackDef Def;
        /// <summary>Id.</summary>
        public string Id => Def.Id;
        /// <summary>Wind-up per step (combo attacks have several).</summary>
        public double[] Windups;
        /// <summary>Telegraph per step (the last one repeats when there are fewer than steps).</summary>
        public AiTelegraphSpec[] Telegraphs;
        /// <summary>Recovery after the last hit.</summary>
        public double Recovery;
        /// <summary>Cooldown after use.</summary>
        public double Cooldown;
        /// <summary>Channel after the wind-up (damage at the end).</summary>
        public double Channel;
        /// <summary>Maximum range.</summary>
        public double Range;
        /// <summary>Minimum range.</summary>
        public double MinRange;
        /// <summary>Selection weight.</summary>
        public double Weight = 1;
        /// <summary>Use trigger.</summary>
        public AttackTrigger Trigger;
        /// <summary>Trigger parameters.</summary>
        public double[] TriggerValues = Array.Empty<double>();
        /// <summary>Once per value.</summary>
        public bool Once;
        /// <summary>Zone gate (monster_mods zone order index), -1 = none.</summary>
        public int MinZoneOrder = -1;
        /// <summary>Rare+ ignore the zone gate.</summary>
        public bool RareAnywhere;
        /// <summary>Hits after the last wind-up (multi-hit bursts).</summary>
        public int ExtraHits;
        /// <summary>Seconds between extra hits.</summary>
        public double HitInterval;
        /// <summary>Damaging (damage type and a positive multiplier).</summary>
        public bool IsDamaging;
        /// <summary>Projectile-tagged.</summary>
        public bool IsProjectile;
        /// <summary>Extra Sanity lost on hit.</summary>
        public double SanityLossOnHit;
        /// <summary>Phase restriction (null = any).</summary>
        public string Phase;
        /// <summary>Follow-up attack id, or null.</summary>
        public string FollowUpId;
        /// <summary>Follow-up wind-up override.</summary>
        public double FollowUpWindup;
        /// <summary>Telegraph colour.</summary>
        public TelegraphColour Colour;

        /// <summary>Total fill time of step <paramref name="step"/> (wind-up + channel on the last step), unscaled.</summary>
        public double StepFill(int step) => Windups[Math.Min(step, Windups.Length - 1)] + (step == Windups.Length - 1 ? Channel : 0);

        /// <summary>Telegraph of step <paramref name="step"/>.</summary>
        public AiTelegraphSpec TelegraphOf(int step) => Telegraphs[Math.Min(step, Telegraphs.Length - 1)];

        internal static AiAttack From(EnemyAttackDef a, int index, GameDatabase db)
        {
            if (a.Telegraphs == null || a.Telegraphs.Count == 0)
                throw new InvalidOperationException("enemies.json attack " + a.Id + " has no structured telegraphs");
            var r = new AiAttack { Index = index, Def = a };
            var w = a.WindupS?.Values;
            r.Windups = new double[w == null || w.Count == 0 ? 1 : w.Count];
            for (int i = 0; i < r.Windups.Length; i++) r.Windups[i] = w == null || w.Count == 0 ? 0 : w[i];
            r.Telegraphs = new AiTelegraphSpec[a.Telegraphs.Count];
            for (int i = 0; i < a.Telegraphs.Count; i++) r.Telegraphs[i] = AiTelegraphSpec.From(a.Telegraphs[i], a.Id);
            r.Recovery = a.RecoveryS ?? 0.8;
            r.Cooldown = a.CooldownS ?? 0;
            r.Channel = a.ChannelS ?? 0;
            r.Range = a.RangeM;
            r.MinRange = a.MinRangeM ?? 0;
            r.Weight = a.Weight ?? 1;
            r.SanityLossOnHit = a.SanityLossOnHit ?? 0;
            r.Phase = a.Phase == "both" ? null : a.Phase;
            int dmCount = a.DamageMult?.Count ?? 1;
            int hits = (int)Math.Round(a.Hits ?? 1);
            r.ExtraHits = r.Windups.Length > 1 ? 0 : Math.Max(0, Math.Max(hits, dmCount) - 1);
            r.HitInterval = a.HitIntervalS ?? 0.1;
            r.IsDamaging = a.DamageType != null && a.DamageMult != null && Max(a.DamageMult) > 0;
            r.IsProjectile = a.Tags != null && a.Tags.Contains("projectile");
            r.Colour = ParseColour(a.Colour);
            if (a.Use != null)
            {
                r.Trigger = ParseTrigger(a.Use.Trigger, a.Id);
                if (a.Use.Values != null) r.TriggerValues = a.Use.Values.ToArray();
                r.Once = a.Use.Once ?? false;
                if (a.Use.MinZone != null && db != null) r.MinZoneOrder = db.MonsterModsData.ZoneOrder.IndexOf(a.Use.MinZone);
                r.RareAnywhere = a.Use.RareAnywhere ?? false;
            }
            if (a.FollowUp != null) { r.FollowUpId = a.FollowUp.Attack; r.FollowUpWindup = a.FollowUp.WindupS; }
            return r;
        }

        /// <summary>Builds an attack that is not in enemies.json (mod bursts, arena effects); index -1 (no cooldown slot).</summary>
        public static AiAttack FromSynthetic(EnemyAttackDef def) => From(def, -1, null);

        private static double Max(NumberList l)
        {
            double m = 0;
            foreach (double v in l.Values) m = Math.Max(m, v);
            return m;
        }

        internal static TelegraphColour ParseColour(string c)
        {
            switch (c)
            {
                case "fire": return TelegraphColour.Fire;
                case "cold": return TelegraphColour.Cold;
                case "lightning": return TelegraphColour.Lightning;
                case "eldritch": return TelegraphColour.Eldritch;
                default: return TelegraphColour.Physical;
            }
        }

        private static AttackTrigger ParseTrigger(string s, string id)
        {
            switch (s)
            {
                case "default": return AttackTrigger.Default;
                case "opener": return AttackTrigger.Opener;
                case "on_death": return AttackTrigger.OnDeath;
                case "hp_threshold": return AttackTrigger.HpThreshold;
                case "interval": return AttackTrigger.Interval;
                case "life_below_pct": return AttackTrigger.LifeBelowPct;
                case "after_attacks": return AttackTrigger.AfterAttacks;
                case "swarm": return AttackTrigger.Swarm;
                case "target_disabled": return AttackTrigger.TargetDisabled;
                case "support_buff": return AttackTrigger.SupportBuff;
                case "support_ward": return AttackTrigger.SupportWard;
                case "lights_nearby": return AttackTrigger.LightsNearby;
                case "continuous": return AttackTrigger.Continuous;
                case "teleport": return AttackTrigger.Teleport;
                case "charge": return AttackTrigger.Charge;
                default: throw new InvalidOperationException("enemies.json " + id + ": unknown use.trigger '" + s + "'");
            }
        }
    }

    /// <summary>
    /// AI view of one <see cref="EnemyDef"/>: archetype, perception, speeds and attacks (from <c>based_on</c> when the
    /// enemy lists none). Built once per enemy by <see cref="AiCatalog"/>.
    /// </summary>
    public sealed class AiProfile
    {
        /// <summary>Data.</summary>
        public EnemyDef Enemy { get; }
        /// <summary>AI tuning block.</summary>
        public EnemyAi Ai { get; }
        /// <summary>Archetype.</summary>
        public AiArchetype Archetype { get; }
        /// <summary>Attacks in data order.</summary>
        public IReadOnlyList<AiAttack> Attacks { get; }
        /// <summary>Aggro radius (∞ for "always aware").</summary>
        public double AggroRadius { get; }
        /// <summary>Leash distance from home (∞ when none).</summary>
        public double Leash { get; }
        /// <summary>Walk speed.</summary>
        public double WalkSpeed { get; }
        /// <summary>Chase speed.</summary>
        public double ChaseSpeed { get; }
        /// <summary>Charge speed (chase when absent).</summary>
        public double ChargeSpeed { get; }
        /// <summary>Preferred range [min, max] (0, 0 = melee).</summary>
        public double PreferredMin { get; }
        /// <summary>Preferred range max.</summary>
        public double PreferredMax { get; }
        /// <summary>Always knows where the player is (Unseen, encounters).</summary>
        public bool AlwaysAware { get; }
        /// <summary>Start state id (idle, dormant, hidden, disguised, guard, kneel_passive).</summary>
        public string StartState { get; }

        /// <summary>Builds the profile.</summary>
        public AiProfile(GameDatabase db, EnemyDef enemy)
        {
            Enemy = enemy ?? throw new ArgumentNullException(nameof(enemy));
            Ai = enemy.Ai ?? throw new InvalidOperationException("enemies.json " + enemy.Id + " has no ai block");
            Archetype = ParseArchetype(Ai.Archetype, enemy.Id);
            EnemyDef attackSource = enemy;
            if ((enemy.Attacks == null || enemy.Attacks.Count == 0) && enemy.BasedOn != null) attackSource = db.Enemies.Get(enemy.BasedOn);
            var list = new List<AiAttack>();
            if (attackSource.Attacks != null)
                for (int i = 0; i < attackSource.Attacks.Count; i++) list.Add(AiAttack.From(attackSource.Attacks[i], i, db));
            Attacks = list;
            AlwaysAware = enemy.Tier == "unseen" || enemy.Tier == "elite" || enemy.Tier == "mini_boss" || enemy.Tier == "boss";
            AggroRadius = enemy.AggroRadiusM?.Number ?? double.PositiveInfinity;
            Leash = enemy.LeashM ?? double.PositiveInfinity;
            WalkSpeed = enemy.MoveSpeedMps.Walk;
            ChaseSpeed = enemy.MoveSpeedMps.Chase;
            ChargeSpeed = enemy.MoveSpeedMps.Charge ?? enemy.MoveSpeedMps.Chase;
            if (enemy.PreferredRangeM != null && enemy.PreferredRangeM.Count >= 2)
            {
                PreferredMin = enemy.PreferredRangeM[0];
                PreferredMax = enemy.PreferredRangeM[1];
            }
            StartState = Ai.StartState ?? "idle";
        }

        /// <summary>The attack with this id.</summary>
        /// <exception cref="KeyNotFoundException">Not an attack of this enemy.</exception>
        public AiAttack GetAttack(string id)
        {
            foreach (AiAttack a in Attacks) if (a.Id == id) return a;
            throw new KeyNotFoundException("enemy " + Enemy.Id + " has no attack '" + id + "'");
        }

        /// <summary>Finds the attack with this id, or null.</summary>
        public AiAttack FindAttack(string id)
        {
            foreach (AiAttack a in Attacks) if (a.Id == id) return a;
            return null;
        }

        /// <summary>Reads a required number from <c>encounter_params</c>.</summary>
        /// <exception cref="KeyNotFoundException">Missing key (fails loudly, naming the enemy).</exception>
        public double Param(string key)
        {
            JToken t = Enemy.EncounterParams?[key];
            if (t == null || (t.Type != JTokenType.Float && t.Type != JTokenType.Integer))
                throw new KeyNotFoundException("enemies.json " + Enemy.Id + ".encounter_params." + key + " missing or not a number");
            return t.Value<double>();
        }

        /// <summary>Reads element <paramref name="index"/> of a number array from <c>encounter_params</c> (clamped to the last).</summary>
        public double ParamAt(string key, int index)
        {
            if (!(Enemy.EncounterParams?[key] is JArray arr) || arr.Count == 0)
                throw new KeyNotFoundException("enemies.json " + Enemy.Id + ".encounter_params." + key + " missing or not an array");
            return arr[Math.Max(0, Math.Min(index, arr.Count - 1))].Value<double>();
        }

        /// <summary>Reads a required string from <c>encounter_params</c>.</summary>
        public string ParamText(string key)
        {
            JToken t = Enemy.EncounterParams?[key];
            if (t == null || t.Type != JTokenType.String)
                throw new KeyNotFoundException("enemies.json " + Enemy.Id + ".encounter_params." + key + " missing or not a string");
            return t.Value<string>();
        }

        /// <summary>An optional ai number, or the fallback when absent.</summary>
        public static double Or(double? value, double fallback) => value ?? fallback;

        /// <summary>A required ai number (throws naming the enemy and key).</summary>
        public double Need(double? value, string key)
        {
            if (!value.HasValue) throw new KeyNotFoundException("enemies.json " + Enemy.Id + ".ai." + key + " is required for archetype " + Ai.Archetype);
            return value.Value;
        }

        private static AiArchetype ParseArchetype(string s, string id)
        {
            switch (s)
            {
                case "brute": return AiArchetype.Brute;
                case "flanker": return AiArchetype.Flanker;
                case "kiter": return AiArchetype.Kiter;
                case "swarm": return AiArchetype.Swarm;
                case "ambusher": return AiArchetype.Ambusher;
                case "gunner": return AiArchetype.Gunner;
                case "caster": return AiArchetype.Caster;
                case "disguised": return AiArchetype.Disguised;
                case "charger": return AiArchetype.Charger;
                case "horde": return AiArchetype.Horde;
                case "moth": return AiArchetype.Moth;
                case "heavy": return AiArchetype.Heavy;
                case "stalker": return AiArchetype.Stalker;
                case "angle_hunter": return AiArchetype.AngleHunter;
                case "drifter": return AiArchetype.Drifter;
                case "wreck_captain": return AiArchetype.WreckCaptain;
                case "orchard_father": return AiArchetype.OrchardFather;
                case "lantern_deacon": return AiArchetype.LanternDeacon;
                case "tide_bishop": return AiArchetype.TideBishop;
                case "great_skeleton": return AiArchetype.GreatSkeleton;
                default: throw new InvalidOperationException("enemies.json " + id + ": unknown ai.archetype '" + s + "'");
            }
        }
    }

    /// <summary>Builds and caches one <see cref="AiProfile"/> per enemy (load time; read-only afterwards).</summary>
    public sealed class AiCatalog
    {
        private readonly Dictionary<string, AiProfile> _profiles = new Dictionary<string, AiProfile>();

        /// <summary>Builds every profile (fails loudly on bad AI data).</summary>
        public AiCatalog(GameDatabase db)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            foreach (EnemyDef e in db.EnemiesData.Enemies) _profiles[e.Id] = new AiProfile(db, e);
        }

        /// <summary>Data.</summary>
        public GameDatabase Db { get; }

        /// <summary>Profile of an enemy.</summary>
        /// <exception cref="KeyNotFoundException">Unknown enemy id.</exception>
        public AiProfile Get(string enemyId)
        {
            if (enemyId != null && _profiles.TryGetValue(enemyId, out AiProfile p)) return p;
            throw new KeyNotFoundException("no AI profile for enemy '" + enemyId + "'");
        }
    }
}

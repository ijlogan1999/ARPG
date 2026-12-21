using System;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Tests
{
    /// <summary>Shared fixtures for the Skills / ClassMechanics tests.</summary>
    internal static class SkillTestKit
    {
        private static readonly Lazy<StatRegistry> _registry = new Lazy<StatRegistry>(() => StatRegistry.FromDatabase(TestData.Db));
        private static readonly Lazy<SanityRules> _rules = new Lazy<SanityRules>(() => new SanityRules(TestData.Db));

        public static GameDatabase Db => TestData.Db;
        public static StatRegistry Registry => _registry.Value;
        public static SanityRules Rules => _rules.Value;

        public static TestUser User(string classId, int level = 1, double sanity = 100) =>
            new TestUser(CharacterStatsFactory.CreatePlayer(Db, Registry, classId, level), level, sanity);

        public static StatCollection Stats(string classId = "occult_scholar", int level = 1) =>
            CharacterStatsFactory.CreatePlayer(Db, Registry, classId, level);

        public static WeaponProfile Weapon(string baseId) => WeaponProfile.FromBase(Db.ItemBases.Get(baseId));

        public static WeaponProfile WeaponFor(RiteDef rite)
        {
            switch (rite.Use.RequiresWeapon)
            {
                case "firearm":
                    return Weapon(rite.Use.WeaponProp == "tommy_gun" ? "base_drum_tommy_gun" : rite.Use.WeaponProp == "shotgun" ? "base_coach_gun" : "base_service_revolver");
                default: return null;
            }
        }

        /// <summary>A runtime with the rite in slot 0 at a character level and sanity.</summary>
        public static (SkillRuntime rt, TestUser user) RuntimeWith(string riteId, int level = 20, double sanity = 100, params string[] glyphs)
        {
            RiteDef rite = Db.Rites.Get(riteId);
            TestUser user = User(rite.ClassId, level, sanity);
            var panel = new RitePanel(Db, rite.ClassId) { CharacterLevel = level };
            if (panel.SetRite(0, riteId) != RitePanelResult.Ok) throw new InvalidOperationException("cannot slot " + riteId);
            for (int i = 0; i < glyphs.Length; i++)
                if (panel.SetGlyph(0, i, glyphs[i]) != RitePanelResult.Ok) throw new InvalidOperationException("cannot socket " + glyphs[i]);
            SkillRuntime rt = SkillRuntime.CreateForClass(Db, panel, user, Rules);
            rt.MainHand = WeaponFor(rite);
            return (rt, user);
        }

        /// <summary>Sanity value in the middle of a state.</summary>
        public static double SanityFor(SanityState s)
        {
            switch (s)
            {
                case SanityState.Lucid: return 90;
                case SanityState.Unsettled: return 60;
                case SanityState.Fractured: return 35;
                case SanityState.Mad: return 15;
                default: return 0;
            }
        }

        public static SkillInstance Resolve(string riteId, int level, int insight = 0, StatCollection stats = null, params string[] glyphs)
        {
            RiteDef rite = Db.Rites.Get(riteId);
            var gl = new System.Collections.Generic.List<GlyphDef>();
            foreach (string g in glyphs) gl.Add(Db.Glyphs.Get(g));
            return new SkillResolver(Db).Resolve(new SkillResolveInput { Rite = rite, Level = level, StateInsightLevel = insight, Stats = stats, Glyphs = gl });
        }
    }

    internal sealed class TestUser : ICombatant
    {
        public TestUser(StatCollection stats, int level, double sanity)
        {
            Stats = stats;
            Level = level;
            Life = new Resource(Math.Max(1, stats.Get("max_life")));
            Will = new Resource(1000);
            Ward = new Resource(0);
            Sanity = new Resource(100, sanity);
            Conditions = new ConditionState();
        }

        public string EntityId => "player";
        public Team Team => Team.Player;
        public int Level { get; }
        public StatCollection Stats { get; }
        public Resource Life { get; }
        public Resource Will { get; }
        public Resource Ward { get; }
        public Resource Sanity { get; }
        public Position3 Position { get; set; }
        public bool IsAlive => !Life.IsEmpty;
        public bool IsInvulnerable => false;
        public MonsterRarity Rarity => MonsterRarity.Normal;
        public double EvasionEntropy { get; set; }
        public void ApplyDamage(in DamageResult result) { }
        public IEntity Owner => this;
        public StatCollection SourceStats => Stats;
        public string SourceId => "player";
        public ConditionState Conditions { get; }
    }

    /// <summary>Pass-through pipeline: the hit is the base damage; crit when base crit ≥ 100.</summary>
    internal sealed class PassThroughPipeline : IDamagePipeline
    {
        public DamageByType LastBase;
        public double LastEffectiveness;
        public double LastBaseCrit;

        public Hit BuildHit(IDamageSource source, DamageByType baseDamage, double damageEffectiveness, SkillTags tags, double baseCritChancePct)
        {
            LastBase = baseDamage;
            LastEffectiveness = damageEffectiveness;
            LastBaseCrit = baseCritChancePct;
            return new Hit { Source = source, Damage = baseDamage, RawPhysical = baseDamage.Physical, Tags = tags, IsCrit = baseCritChancePct >= 100 };
        }

        public Hit BuildHit(IDamageSource source, in HitSpec spec) =>
            BuildHit(source, spec.BaseDamage, spec.DamageEffectiveness, spec.Tags, spec.BaseCritChancePct);

        public DamageResult Resolve(in Hit hit, IDamageable target) => new DamageResult { Damage = hit.Damage, Target = target };

        public DamageResult ResolveDot(IDamageSource source, IDamageable target, DamageType type, double amount) =>
            new DamageResult { Damage = DamageByType.Of(type, amount), Target = target, IsDot = true };
    }
}

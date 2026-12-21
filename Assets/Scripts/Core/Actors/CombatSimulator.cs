using System;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Actors
{
    /// <summary>Settings for one <see cref="CombatSimulator"/> duel.</summary>
    public sealed class DuelOptions
    {
        /// <summary>Player class id.</summary>
        public string ClassId = "gunfighter";
        /// <summary>Player and monster level.</summary>
        public int Level = 1;
        /// <summary>Monster level (0 = same as <see cref="Level"/>).</summary>
        public int MonsterLevel;
        /// <summary>Enemy archetype id.</summary>
        public string EnemyId = "enemy_tidebound_dockhand";
        /// <summary>Monster rarity.</summary>
        public MonsterRarity Rarity = MonsterRarity.Normal;
        /// <summary>
        /// Base damage per player hit (before the player's own modifiers). Null = the Balance reference:
        /// <c>ref_player_dps(L) = ref_dps_base × ref_dps_growth^(L−1)</c> (constants.json ttk_targets) as physical, divided by <see cref="PlayerAttacksPerSecond"/>.
        /// </summary>
        public DamageByType? PlayerHitDamage;
        /// <summary>Player hits per second.</summary>
        public double PlayerAttacksPerSecond = 1.0;
        /// <summary>Player hit tags.</summary>
        public SkillTags PlayerTags = SkillTags.Attack | SkillTags.Projectile;
        /// <summary>Player base crit chance (weapon/skill).</summary>
        public double PlayerBaseCritPct = 5;
        /// <summary>Monster attack id (null = the first attack with damage).</summary>
        public string MonsterAttackId;
        /// <summary>Seconds between monster attacks (MECHANICS 2.7 baseline 1.4 s).</summary>
        public double MonsterAttackInterval = 1.4;
        /// <summary>Monster attack tags override, or null (default) for the attack's data tags.</summary>
        public SkillTags? MonsterTags;
        /// <summary>Player sanity for the run (threshold bonuses/penalties apply).</summary>
        public double PlayerSanity = 100;
        /// <summary>Extra modifiers for the player (gear stand-ins), source <c>sim</c>.</summary>
        public StatModifier[] PlayerModifiers;
        /// <summary>Simulation step in seconds.</summary>
        public double TimeStep = 0.05;
        /// <summary>Give up after this many seconds.</summary>
        public double MaxSeconds = 600;
        /// <summary>RNG seed.</summary>
        public ulong Seed = 12345;
    }

    /// <summary>Outcome of a duel.</summary>
    public struct DuelResult
    {
        /// <summary>Seconds for the player to kill the monster (it doesn't fight back); +∞ if it never died.</summary>
        public double TimeToKill;
        /// <summary>Seconds for the monster to kill the player (the player doesn't fight back or drink); +∞ if never.</summary>
        public double TimeToDie;
        /// <summary>Monster max Life.</summary>
        public double MonsterLife;
        /// <summary>Player max Life.</summary>
        public double PlayerLife;
        /// <summary>Player hits landed in the TTK run.</summary>
        public int PlayerHits;
        /// <summary>Player crits in the TTK run.</summary>
        public int PlayerCrits;
        /// <summary>Monster attacks in the TTD run.</summary>
        public int MonsterAttacks;
        /// <summary>Monster attacks evaded in the TTD run.</summary>
        public int Evaded;
        /// <summary>Average Life + Ward lost per monster attack that landed.</summary>
        public double AverageMonsterHit;
        /// <summary>Reference DPS used for the player (when <see cref="DuelOptions.PlayerHitDamage"/> was null).</summary>
        public double ReferencePlayerDps;

        /// <inheritdoc/>
        public override string ToString() =>
            "TTK " + TimeToKill.ToString("0.00") + " s, TTD " + TimeToDie.ToString("0.0") + " s (monster life " + MonsterLife.ToString("0.0")
            + ", player life " + PlayerLife.ToString("0") + ", avg monster hit " + AverageMonsterHit.ToString("0.0") + ", evaded " + Evaded + "/" + MonsterAttacks + ")";
    }

    /// <summary>
    /// Headless player-versus-monster duels for the Balance Analyst: builds a real <see cref="Character"/> and
    /// <see cref="Monster"/> from data, runs the real <see cref="DamagePipeline"/> and <see cref="AilmentSystem"/>
    /// on a fixed step, and reports time-to-kill and time-to-die. Deterministic for a given seed.
    /// </summary>
    public sealed class CombatSimulator
    {
        private readonly GameDatabase _db;
        private readonly StatRegistry _registry;

        /// <summary>Creates a simulator over loaded data.</summary>
        public CombatSimulator(GameDatabase db, StatRegistry registry = null)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _registry = registry ?? StatRegistry.FromDatabase(db);
        }

        /// <summary>Balance reference single-target DPS: <c>ref_dps_base × ref_dps_growth^(L−1)</c> (constants.json ttk_targets; 14 × 1.17^(L−1)).</summary>
        public double ReferencePlayerDps(int level) => ReferencePlayerDps(_db.Constants.TtkTargets, level);

        /// <summary>Reference DPS for explicit ttk targets (see <see cref="ReferencePlayerDps(int)"/>).</summary>
        public static double ReferencePlayerDps(ConstantsTtkTargets ttk, int level)
        {
            if (ttk == null) throw new ArgumentNullException(nameof(ttk));
            return ttk.RefDpsBase * Math.Pow(ttk.RefDpsGrowth, Math.Max(1, level) - 1);
        }

        /// <summary>Runs both halves of a duel (TTK and TTD) and returns the result.</summary>
        public DuelResult Run(DuelOptions o)
        {
            if (o == null) throw new ArgumentNullException(nameof(o));
            var result = new DuelResult();
            RunKill(o, ref result);
            RunDie(o, ref result);
            return result;
        }

        private (Character player, Monster monster, CombatSystems combat, IRandom rng) Setup(DuelOptions o, ulong stream)
        {
            var root = new Pcg32(o.Seed, stream);
            var bus = new EventBus();
            var combat = new CombatSystems(_db, root.Fork(1), bus);
            Character player = Character.Create(_db, _registry, o.ClassId, o.Level, root);
            if (o.PlayerModifiers != null)
                foreach (StatModifier m in o.PlayerModifiers) player.Stats.AddModifier(new StatModifier(m.Stat, m.Kind, m.Value, "sim", m.TagsRequired, m.Condition, m.Priority));
            player.Ailments = combat.Ailments;
            player.AttachSanity(bus, root.Fork(2));
            player.SyncPools();
            player.Life.Fill();
            player.Ward.Fill();
            player.Sanity.Set(o.PlayerSanity);
            EnemyDef enemy = _db.Enemies.Get(o.EnemyId);
            int ml = o.MonsterLevel > 0 ? o.MonsterLevel : o.Level;
            Monster monster = Monster.Create(_db, _registry, enemy, ml, o.Rarity, "sim_monster", root);
            return (player, monster, combat, root.Fork(3));
        }

        private void RunKill(DuelOptions o, ref DuelResult res)
        {
            var (player, monster, combat, _) = Setup(o, 11);
            res.MonsterLife = monster.Life.Max;
            DamageByType perHit;
            if (o.PlayerHitDamage.HasValue) perHit = o.PlayerHitDamage.Value;
            else
            {
                res.ReferencePlayerDps = ReferencePlayerDps(o.Level);
                perHit = DamageByType.Of(DamageType.Physical, res.ReferencePlayerDps / Math.Max(0.01, o.PlayerAttacksPerSecond));
            }
            double interval = 1.0 / Math.Max(0.01, o.PlayerAttacksPerSecond);
            double t = 0, nextAttack = 0;
            while (monster.IsAlive && t < o.MaxSeconds)
            {
                if (t >= nextAttack - 1e-9)
                {
                    HitSpec spec = HitSpec.Create(perHit, o.PlayerTags, o.PlayerBaseCritPct);
                    spec.Target = monster;
                    Hit hit = combat.Pipeline.BuildHit(player, spec);
                    DamageResult r = combat.Pipeline.Resolve(hit, monster);
                    res.PlayerHits++;
                    if (r.IsCrit) res.PlayerCrits++;
                    nextAttack += interval;
                    if (!monster.IsAlive) break;
                }
                combat.Tick(o.TimeStep);
                monster.Tick(o.TimeStep);
                player.Tick(o.TimeStep);
                t += o.TimeStep;
            }
            res.TimeToKill = monster.IsAlive ? double.PositiveInfinity : t;
        }

        private void RunDie(DuelOptions o, ref DuelResult res)
        {
            var (player, monster, combat, rng) = Setup(o, 22);
            res.PlayerLife = player.Life.Max;
            EnemyAttackDef attack = null;
            if (o.MonsterAttackId != null) attack = _db.GetAttack(o.MonsterAttackId).attack;
            else if (monster.Enemy != null)
                foreach (EnemyAttackDef a in monster.Enemy.Attacks)
                    if (a.DamageType != null && a.DamageMult != null && a.DamageMult.First > 0) { attack = a; break; }

            double t = 0, nextAttack = 0, landed = 0, total = 0;
            player.EnemiesNearby = true;
            while (player.IsAlive && t < o.MaxSeconds)
            {
                if (t >= nextAttack - 1e-9)
                {
                    HitSpec spec = monster.BuildAttackSpec(attack, rng, o.MonsterTags);
                    spec.Target = player;
                    Hit hit = combat.Pipeline.BuildHit(monster, spec);
                    DamageResult r = combat.Pipeline.Resolve(hit, player);
                    res.MonsterAttacks++;
                    if (r.Evaded) res.Evaded++;
                    else if (!r.Ignored && !r.Blocked) { landed++; total += r.TotalTaken; }
                    nextAttack += o.MonsterAttackInterval;
                    if (!player.IsAlive) break;
                }
                combat.Tick(o.TimeStep);
                player.SanitySystem.Tick(o.TimeStep);
                player.Tick(o.TimeStep);
                monster.Tick(o.TimeStep);
                t += o.TimeStep;
            }
            res.TimeToDie = player.IsAlive ? double.PositiveInfinity : t;
            res.AverageMonsterHit = landed > 0 ? total / landed : 0;
        }
    }
}

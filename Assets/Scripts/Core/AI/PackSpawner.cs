using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.AI
{
    /// <summary>One member of a planned pack.</summary>
    public sealed class PackMemberPlan
    {
        /// <summary>Archetype.</summary>
        public EnemyDef Enemy;
        /// <summary>Rarity.</summary>
        public MonsterRarity Rarity;
        /// <summary>Monster mods rolled for it.</summary>
        public List<MonsterModDef> Mods = new List<MonsterModDef>();
        /// <summary>Rare leader.</summary>
        public bool IsLeader;
        /// <summary>Generated rare name, or null.</summary>
        public string Name;
    }

    /// <summary>A rolled pack: who spawns, at what rarity, with which mods (ENEMIES.md 3, MECHANICS 11).</summary>
    public sealed class PackPlan
    {
        /// <summary>Pack template id.</summary>
        public string TemplateId;
        /// <summary>Zone id.</summary>
        public string ZoneId;
        /// <summary>Monster level.</summary>
        public int Level;
        /// <summary>Normal, Magic (whole pack magic, capped) or Rare (rare-led).</summary>
        public MonsterRarity PackRarity;
        /// <summary>Members, leader first when rare-led.</summary>
        public List<PackMemberPlan> Members = new List<PackMemberPlan>();
        /// <summary>Kneeling (passive) pack, from the template note (<c>kneel_passive</c>).</summary>
        public bool Kneeling;
    }

    /// <summary>
    /// Rolls packs from <c>zones.json pack_templates</c>: member counts, magic packs (one mod for the whole pack,
    /// at most <c>pack_rules.magic_pack_max_members</c> magic), rare-led packs (leader from <c>rare_leader</c> or the
    /// first member, <c>random_mods_min..max</c> distinct mods, a generated name), zone-gated mod eligibility
    /// (<c>min_zone</c> over <c>monster_mods.zone_order</c>, <c>zones</c>).
    /// </summary>
    public sealed class PackSpawner
    {
        private readonly GameDatabase _db;

        /// <summary>Creates a spawner over loaded data.</summary>
        public PackSpawner(GameDatabase db) => _db = db ?? throw new ArgumentNullException(nameof(db));

        /// <summary>Rolls a pack.</summary>
        /// <param name="templateId">Pack template.</param>
        /// <param name="zoneId">Zone (mod gating).</param>
        /// <param name="level">Monster level.</param>
        /// <param name="magicChancePct">Chance of a magic pack.</param>
        /// <param name="rareChancePct">Chance of a rare-led pack (checked first).</param>
        /// <param name="rng">Roll source.</param>
        /// <param name="forceRare">Elite (<c>E</c>) packs are always rare-led.</param>
        public PackPlan Plan(string templateId, string zoneId, int level, double magicChancePct, double rareChancePct, IRandom rng, bool forceRare = false)
        {
            if (rng == null) throw new ArgumentNullException(nameof(rng));
            PackTemplateDef t = _db.PackTemplates.Get(templateId);
            var plan = new PackPlan { TemplateId = t.Id, ZoneId = zoneId, Level = level, Kneeling = t.Note != null && t.Note.Contains("kneel_passive") };
            bool rare = forceRare || t.RareLeader != null || rng.ChancePct(rareChancePct);
            bool magic = !rare && rng.ChancePct(magicChancePct);
            plan.PackRarity = rare ? MonsterRarity.Rare : magic ? MonsterRarity.Magic : MonsterRarity.Normal;

            if (rare)
            {
                string leaderId = t.RareLeader ?? t.Members[0].Enemy;
                var leader = new PackMemberPlan { Enemy = _db.Enemies.Get(leaderId), Rarity = MonsterRarity.Rare, IsLeader = true };
                MonsterRarityDef rd = _db.MonsterRarities.Get("rare");
                int n = rng.RangeInclusive((int)rd.RandomModsMin, (int)rd.RandomModsMax);
                RollDistinctMods(MonsterRarity.Rare, zoneId, n, rng, leader.Mods);
                leader.Name = RareName(rng);
                plan.Members.Add(leader);
            }
            MonsterModDef packMod = null;
            if (magic)
            {
                var one = new List<MonsterModDef>(1);
                RollDistinctMods(MonsterRarity.Magic, zoneId, 1, rng, one);
                packMod = one.Count > 0 ? one[0] : null;
            }
            int magicLeft = (int)_db.Progression.PackRules.MagicPackMaxMembers;
            bool skipOneForLeader = rare && t.RareLeader == null;
            foreach (PackTemplateMember m in t.Members)
            {
                int count = rng.RangeInclusive(m.Count.MinInt, m.Count.MaxInt);
                EnemyDef e = _db.Enemies.Get(m.Enemy);
                for (int i = 0; i < count; i++)
                {
                    if (skipOneForLeader && m.Enemy == plan.Members[0].Enemy.Id) { skipOneForLeader = false; continue; }
                    var mp = new PackMemberPlan { Enemy = e, Rarity = MonsterRarity.Normal };
                    if (magic && magicLeft > 0)
                    {
                        mp.Rarity = MonsterRarity.Magic;
                        if (packMod != null) mp.Mods.Add(packMod);
                        magicLeft--;
                    }
                    plan.Members.Add(mp);
                }
            }
            return plan;
        }

        /// <summary>Rolls a zone's fixed pack (<c>zones[].fixed_packs[]</c>).</summary>
        public PackPlan PlanFixed(ZoneDef zone, ZoneFixedPack pack, IRandom rng) =>
            Plan(pack.Template, zone.Id, pack.MonsterLevel, pack.MagicChancePct, pack.RareChancePct, rng);

        /// <summary>Rolls a zone's elite pack (<c>E</c> markers are always rare-led).</summary>
        public PackPlan PlanElite(ZoneDef zone, ZoneElitePack pack, IRandom rng) =>
            Plan(pack.Template, zone.Id, pack.MonsterLevel, 0, 0, rng, forceRare: true);

        /// <summary>Rolls one random pack for a zone (template from <c>random_packs.pool</c>, level mid-range, zone chances).</summary>
        public PackPlan PlanRandom(ZoneDef zone, IRandom rng)
        {
            if (zone.RandomPacks == null || zone.RandomPacks.Pool.Count == 0) throw new InvalidOperationException("zone " + zone.Id + " has no random pack pool");
            string tid = zone.RandomPacks.Pool[rng.NextInt(0, zone.RandomPacks.Pool.Count)];
            int level = rng.RangeInclusive(zone.LevelRange.MinInt, zone.LevelRange.MaxInt);
            return Plan(tid, zone.Id, level, zone.MagicPackChancePct, zone.RarePackChancePct, rng);
        }

        /// <summary>Mods a monster of this rarity may roll in this zone.</summary>
        public List<MonsterModDef> EligibleMods(MonsterRarity rarity, string zoneId)
        {
            var list = new List<MonsterModDef>();
            string r = rarity.ToId();
            int zoneOrder = zoneId != null ? _db.MonsterModsData.ZoneOrder.IndexOf(zoneId) : -1;
            foreach (MonsterModDef m in _db.MonsterMods)
            {
                if (!m.AllowedRarities.Contains(r)) continue;
                if (m.MinZone != null && (zoneOrder < 0 || zoneOrder < _db.MonsterModsData.ZoneOrder.IndexOf(m.MinZone))) continue;
                if (m.Zones != null && m.Zones.Count > 0 && (zoneId == null || !m.Zones.Contains(zoneId))) continue;
                list.Add(m);
            }
            return list;
        }

        private void RollDistinctMods(MonsterRarity rarity, string zoneId, int count, IRandom rng, List<MonsterModDef> into)
        {
            List<MonsterModDef> pool = EligibleMods(rarity, zoneId);
            for (int i = 0; i < count && pool.Count > 0; i++)
            {
                MonsterModDef pick = rng.PickWeighted(pool, m => m.Weight);
                into.Add(pick);
                pool.Remove(pick);
            }
        }

        private string RareName(IRandom rng)
        {
            NameListsFile n = _db.NameLists;
            if (n?.RareMonsterPrefix == null || n.RareMonsterSuffix == null || n.RareMonsterPrefix.Count == 0 || n.RareMonsterSuffix.Count == 0) return null;
            return rng.Pick(n.RareMonsterPrefix) + " " + rng.Pick(n.RareMonsterSuffix);
        }
    }
}

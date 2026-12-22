using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Loot
{
    /// <summary>Dollars fell on the ground (not an item: the wallet picks them up, ITEMS §9.7).</summary>
    public readonly struct OnDollarsDropped : IGameEvent
    {
        /// <summary>Amount in dollars.</summary>
        public readonly long Amount;
        /// <summary>Where.</summary>
        public readonly Position3 Position;
        /// <summary>Enemy id, chest id or loot table id that produced it.</summary>
        public readonly string SourceId;

        /// <summary>Creates the event.</summary>
        public OnDollarsDropped(long amount, Position3 position, string sourceId) { Amount = amount; Position = position; SourceId = sourceId; }
    }

    /// <summary>Everything one loot-table roll produced.</summary>
    public sealed class LootResult
    {
        /// <summary>Table rolled.</summary>
        public string TableId;
        /// <summary>Item level used.</summary>
        public int ItemLevel;
        /// <summary>Equipment, uniques, reagents, tonics, Rites, Glyphs and quest items, in roll order.</summary>
        public List<ItemInstance> Items = new List<ItemInstance>();
        /// <summary>Dollars dropped (0 = none).</summary>
        public long Dollars;
    }

    /// <summary>
    /// Rolls loot tables (loot_tables.json; ITEMS §9): per-pull item chance × quantity, guaranteed rarity floors,
    /// rarity bonuses (table + player + Unseen + sanity state D29), reagents (Unseen ×2 and Shard weight ×5), tonics,
    /// dollars, Hue-Lit Cache shards, encounter unique pools with first-kill rules, Rite drops from the player's class
    /// pool only (D41) and Glyph drops (rites.json acquisition).
    /// </summary>
    public sealed class LootDropper
    {
        private const int MaxItemLevel = 100;
        private const string HueShardRule = "hue_touch";

        private readonly ItemGenerator _gen;
        private GameDatabase Db => _gen.Db;

        /// <summary>Creates a dropper using the generator for every item.</summary>
        public LootDropper(ItemGenerator generator) { _gen = generator ?? throw new ArgumentNullException(nameof(generator)); }

        /// <summary>The generator.</summary>
        public ItemGenerator Generator => _gen;

        /// <summary>Standard table id for a monster rarity (<c>lt_monster_&lt;rarity&gt;</c>).</summary>
        public static string MonsterTableId(MonsterRarity rarity) => "lt_monster_" + rarity.ToId();

        /// <summary>
        /// Table for a killed enemy: its own <c>loot_table</c> (elites, bosses, named, special Unseen) replaces the
        /// rarity table; otherwise <c>lt_monster_&lt;rarity&gt;</c>.
        /// </summary>
        public string TableForEnemy(string enemyId, MonsterRarity rarity)
        {
            if (!string.IsNullOrEmpty(enemyId) && Db.Enemies.TryGet(enemyId, out EnemyDef e) && !string.IsNullOrEmpty(e.LootTable))
                return e.LootTable;
            return MonsterTableId(rarity);
        }

        /// <summary>Item level for a table: area level, +1 for unique/boss tables (cap 100).</summary>
        public int ItemLevelFor(LootTableDef t, int areaLevel)
        {
            int lvl = Math.Max(1, areaLevel);
            if (t.MonsterRarity == "unique" || t.MonsterRarity == "boss") lvl += 1;
            return Math.Min(MaxItemLevel, lvl);
        }

        /// <summary>D29 sanity-state rarity bonus in percent.</summary>
        public double SanityRarityBonus(SanityState state)
        {
            string id = state.ToId();
            foreach (var e in Db.LootTablesData.Rules.SanityStateRarityBonusPct) if (e.SanityState == id) return e.Pct;
            return 0;
        }

        /// <summary>Total increased rarity for a table roll: table + player + Unseen + sanity state.</summary>
        public double TotalRarityPct(LootTableDef t, in LootContext ctx)
        {
            double r = t.RarityBonusPct + ctx.ItemRarityPct + SanityRarityBonus(ctx.SanityState);
            if (ctx.IsUnseen) r += Db.LootTablesData.Rules.UnseenBonus.RarityBonusPct;
            return r;
        }

        /// <summary>True when a table's container is visible at a sanity state (Hue-Lit Cache: Fractured or lower).</summary>
        public bool IsVisible(string tableId, SanityState state)
        {
            LootTableDef t = Db.LootTables.Get(tableId);
            if (string.IsNullOrEmpty(t.VisibleAtOrBelow)) return true;
            // SanityState is ordered from lucid (highest sanity) to breakdown (lowest).
            return (int)state >= (int)GameIds.ParseSanityState(t.VisibleAtOrBelow);
        }

        /// <summary>Rolls a table and publishes <see cref="OnItemDropped"/> per item (rarity is on the item, for beams) and <see cref="OnDollarsDropped"/>.</summary>
        public LootResult Drop(string tableId, in LootContext ctx, IRandom rng, IEventBus bus, Position3 position, string sourceId)
        {
            LootResult r = Roll(tableId, ctx, rng);
            if (bus != null)
            {
                string src = sourceId ?? tableId;
                foreach (ItemInstance it in r.Items) bus.Publish(new OnItemDropped(it, position, src));
                if (r.Dollars > 0) bus.Publish(new OnDollarsDropped(r.Dollars, position, src));
            }
            return r;
        }

        /// <summary>Rolls every drop of one table.</summary>
        public LootResult Roll(string tableId, in LootContext ctx, IRandom rng)
        {
            LootTableDef t = Db.LootTables.Get(tableId);
            var rules = Db.LootTablesData.Rules;
            var ub = rules.UnseenBonus;
            int ilvl = ItemLevelFor(t, ctx.AreaLevel);
            var res = new LootResult { TableId = t.Id, ItemLevel = ilvl };
            double rarity = TotalRarityPct(t, ctx);
            double qty = 1 + (t.QuantityBonusPct + ctx.ItemQuantityPct + (ctx.IsUnseen ? ub.QuantityBonusPct : 0)) / 100.0;
            string floor = ctx.IsUnseen ? ub.MinDropRarity : RarityIds.Common;
            double uniqueMult = t.UniqueWeightMult ?? 1;

            // Guaranteed items, then independent pulls.
            foreach (LootTableGuaranteed g in t.Guaranteed)
            {
                for (int i = 0; i < g.Count; i++)
                {
                    var req = new ItemRollRequest
                    {
                        ItemLevel = ilvl, RarityBonusPct = rarity, MinRarity = RarityIds.Max(g.MinRarity, floor),
                        Category = g.Category, ClassId = ctx.PlayerClassId, ClassAppropriate = g.ClassAppropriate == true,
                        UniqueWeightMult = uniqueMult,
                    };
                    res.Items.Add(_gen.Generate(req, rng));
                }
            }
            for (int i = 0; i < t.ItemPulls; i++)
            {
                if (!rng.ChancePct(t.ItemChancePct * qty)) continue;
                var req = new ItemRollRequest { ItemLevel = ilvl, RarityBonusPct = rarity, MinRarity = floor, ClassId = ctx.PlayerClassId, UniqueWeightMult = uniqueMult };
                res.Items.Add(_gen.Generate(req, rng));
            }

            // Reagents.
            double rc = t.ReagentChancePct * (ctx.IsUnseen ? ub.ReagentChanceMult : 1);
            for (int i = 0; i < (t.ReagentGuaranteed ?? 0); i++) res.Items.Add(_gen.CreateReagent(RollReagent(ilvl, ctx.IsUnseen, rng), 1, rng));
            for (int i = 0; i < t.ReagentPulls; i++)
                if (rng.ChancePct(rc)) res.Items.Add(_gen.CreateReagent(RollReagent(ilvl, ctx.IsUnseen, rng), 1, rng));
            if (t.HueShardChancePct.HasValue && rng.ChancePct(t.HueShardChancePct.Value))
                res.Items.Add(_gen.CreateReagent(HueShardId(), 1, rng));

            // Dollars and tonics.
            if (rng.ChancePct(t.GoldChancePct)) res.Dollars = RollDollars(ilvl, t.GoldMult, rng);
            if (rng.ChancePct(t.TonicChancePct)) res.Items.Add(_gen.CreateRandomTonic(ilvl, rng));

            // Encounter unique pool: first kill uses the higher of the first-kill and repeat chances, plus extra rolls.
            if (t.UniquePool != null && t.UniquePool.Entries.Count > 0)
            {
                double chance = ctx.FirstKill ? Math.Max(t.UniquePool.FirstKillChancePct, t.UniquePool.ChancePct) : t.UniquePool.ChancePct;
                if (rng.ChancePct(chance)) res.Items.Add(RollPoolUnique(t.UniquePool, ilvl, rng));
                if (ctx.FirstKill)
                    for (int i = 0; i < (t.FirstKillExtraUniqueRolls ?? 0); i++)
                        if (rng.ChancePct(t.UniquePool.ChancePct)) res.Items.Add(RollPoolUnique(t.UniquePool, ilvl, rng));
            }

            // Rites (class pool only, D41) and Glyphs (rites.json acquisition).
            var acq = Db.RitesData.Acquisition;
            double unseenMult = ctx.IsUnseen ? acq.RiteDropChancePct.UnseenEnemyBonusMult : 1;
            double riteChance = RiteChanceFor(t) * unseenMult;
            if (!ctx.NoMagic && !string.IsNullOrEmpty(ctx.PlayerClassId) && rng.ChancePct(riteChance))
            {
                string rite = RollRite(ctx.PlayerClassId, Math.Max(1, ctx.AreaLevel), ctx.OwnedRiteIds, rng);
                if (rite != null) res.Items.Add(_gen.CreateRite(rite, rng));
            }
            int glyphs = ctx.NoMagic ? 0 : t.GuaranteedGlyphs ?? 0;
            if (glyphs == 0 && !ctx.NoMagic && rng.ChancePct(GlyphChanceFor(t) * (ctx.IsUnseen ? acq.GlyphDropChancePct.UnseenEnemyBonusMult : 1))) glyphs = 1;
            for (int i = 0; i < glyphs; i++)
            {
                string g = RollGlyph(Math.Max(1, ctx.AreaLevel), rng);
                if (g != null) res.Items.Add(_gen.CreateGlyph(g, rng));
            }

            // Quest items: once, on the first kill.
            foreach (string q in t.QuestItems) if (ctx.NeedsQuestItem != null ? ctx.NeedsQuestItem(q) : ctx.FirstKill) res.Items.Add(_gen.CreateQuestItem(q, rng));
            return res;
        }

        private ItemInstance RollPoolUnique(LootTableUniquePool pool, int ilvl, IRandom rng)
        {
            LootTableUniquePoolEntry e = rng.PickWeighted(pool.Entries, x => x.Weight);
            return _gen.CreateUnique(e.Unique, ilvl, rng);
        }

        /// <summary>Rite drop chance (percent) for a table, before the Unseen multiplier.</summary>
        public double RiteChanceFor(LootTableDef t)
        {
            var c = Db.RitesData.Acquisition.RiteDropChancePct;
            if (t.Kind == "chest") return c.Chest;
            switch (t.MonsterRarity)
            {
                case "magic": return c.Magic;
                case "rare": return c.Rare;
                case "unique": return c.UniqueMonster;
                case "boss": return c.ActBoss;
                default: return c.Normal;
            }
        }

        /// <summary>Glyph drop chance (percent) for a table, before the Unseen multiplier.</summary>
        public double GlyphChanceFor(LootTableDef t)
        {
            var c = Db.RitesData.Acquisition.GlyphDropChancePct;
            if (t.Kind == "chest") return c.Chest;
            switch (t.MonsterRarity)
            {
                case "magic": return c.Magic;
                case "rare": return c.Rare;
                case "unique": return c.UniqueMonster;
                case "boss": return c.ActBoss;
                default: return c.Normal;
            }
        }

        /// <summary>Dollars: max(1, round((base + per_ilvl·ilvl) × mult × U(roll))) from loot_tables.json <c>rules.gold</c> ((1 + 0.8·ilvl) × mult × U(0.6, 1.4)).</summary>
        public long RollDollars(int itemLevel, double goldMult, IRandom rng) => RollDollars(Db.LootTablesData.Rules.Gold, itemLevel, goldMult, rng);

        /// <summary>Dollars for explicit gold rules (see <see cref="RollDollars(int, double, IRandom)"/>).</summary>
        public static long RollDollars(LootTablesRulesGold gold, int itemLevel, double goldMult, IRandom rng)
        {
            if (gold == null) throw new ArgumentNullException(nameof(gold));
            double v = (gold.Base + gold.PerIlvl * itemLevel) * goldMult * rng.Range(gold.Roll.Min, gold.Roll.Max);
            return Math.Max(1, (long)Math.Round(v, MidpointRounding.AwayFromZero));
        }

        /// <summary>A reagent id among those with min_ilvl ≤ ilvl by drop_weight (× unseen_weight_mult for Unseen kills).</summary>
        public string RollReagent(int itemLevel, bool unseen, IRandom rng)
        {
            var pool = new List<ReagentDef>();
            foreach (ReagentDef r in Db.Reagents) if (r.MinIlvl <= itemLevel) pool.Add(r);
            if (pool.Count == 0) throw new InvalidOperationException("no reagent can drop at ilvl " + itemLevel);
            return rng.PickWeighted(pool, r => r.DropWeight * (unseen ? (r.UnseenWeightMult ?? 1) : 1)).Id;
        }

        private string HueShardId()
        {
            foreach (ReagentDef r in Db.Reagents) if (r.Rule == HueShardRule) return r.Id;
            throw new InvalidOperationException("reagents.json has no hue_touch reagent");
        }

        /// <summary>
        /// A Rite from the class pool (D41) with unlock_level ≤ area level + <c>rite_unlock_level_slack</c> (2), weight
        /// <c>unowned_rite_weight_mult</c> (×4) on Rites not owned (rites.json acquisition).
        /// Null when the pool is empty.
        /// </summary>
        public string RollRite(string classId, int areaLevel, ICollection<string> owned, IRandom rng)
        {
            ClassDef cls = Db.Classes.Get(classId);
            RitesAcquisition acq = Db.RitesData.Acquisition;
            double unownedWeight = acq.UnownedRiteWeightMult;
            var pool = new List<RiteDef>();
            foreach (string id in cls.RitePool)
            {
                RiteDef r = Db.Rites.Get(id);
                if (r.ClassId == classId && r.UnlockLevel <= areaLevel + acq.RiteUnlockLevelSlack) pool.Add(r);
            }
            if (pool.Count == 0) return null;
            return rng.PickWeighted(pool, r => owned != null && owned.Contains(r.Id) ? 1 : unownedWeight).Id;
        }

        /// <summary>A Glyph uniform among those with min_drop_level ≤ area level, or null.</summary>
        public string RollGlyph(int areaLevel, IRandom rng)
        {
            var pool = new List<GlyphDef>();
            foreach (GlyphDef g in Db.Glyphs) if (g.MinDropLevel <= areaLevel) pool.Add(g);
            return pool.Count == 0 ? null : rng.Pick(pool).Id;
        }
    }
}

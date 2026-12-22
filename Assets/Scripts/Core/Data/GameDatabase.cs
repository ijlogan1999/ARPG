using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;

namespace DrownedStar.Core.Data
{
    /// <summary>
    /// All game data from <c>Assets/Data</c>, parsed into the typed models in this namespace, validated,
    /// cross-referenced and indexed by id. Immutable after load: treat every model as read-only.
    /// </summary>
    /// <remarks>
    /// <para>Load once at boot with <see cref="LoadFromDirectory"/> (tests, tools, Unity editor) or
    /// <see cref="LoadFromSources"/> (Unity runtime: TextAssets or StreamingAssets text).</para>
    /// <para>Loading fails loudly: every parse error, unknown/missing field, bad enum value, duplicate id and
    /// unresolved reference is collected and thrown together as one <see cref="DataLoadException"/>.
    /// The full schema rules (ranges, patterns, balance sanity) are still checked by
    /// <c>tools/validate_data.py</c>; this loader enforces the subset that would break code.</para>
    /// </remarks>
    public sealed class GameDatabase
    {
        /// <summary>The top-level data files the loader requires (paths relative to the data root).</summary>
        public static readonly IReadOnlyList<string> RequiredFiles = new[]
        {
            "stats.json", "constants.json", "progression.json", "classes.json", "constellation.json", "rites.json",
            "glyphs.json", "item_bases.json", "affixes.json", "uniques.json", "reagents.json", "tonics.json",
            "loot_tables.json", "vendors.json", "monster_mods.json", "enemies.json", "zones.json", "npcs.json",
            "quests.json", "lore_pickups.json", "name_lists.json", "keybinds.json", "sounds.json",
        };

        /// <summary>Folder (relative to the data root) holding one dialogue scene per file.</summary>
        public const string DialogueFolder = "dialogue/";

        // ------------------------------------------------------------------ raw files

        /// <summary><c>stats.json</c>: the stat registry.</summary>
        public StatsFile StatsData { get; private set; }
        /// <summary><c>constants.json</c>: global mechanics constants.</summary>
        public ConstantsFile Constants { get; private set; }
        /// <summary><c>progression.json</c>: XP table and monster scaling.</summary>
        public ProgressionFile Progression { get; private set; }
        /// <summary><c>classes.json</c>.</summary>
        public ClassesFile ClassesData { get; private set; }
        /// <summary><c>constellation.json</c>: the passive tree.</summary>
        public ConstellationFile ConstellationData { get; private set; }
        /// <summary><c>rites.json</c>.</summary>
        public RitesFile RitesData { get; private set; }
        /// <summary><c>glyphs.json</c>.</summary>
        public GlyphsFile GlyphsData { get; private set; }
        /// <summary><c>item_bases.json</c>.</summary>
        public ItemBasesFile ItemBasesData { get; private set; }
        /// <summary><c>affixes.json</c>.</summary>
        public AffixesFile AffixesData { get; private set; }
        /// <summary><c>uniques.json</c>.</summary>
        public UniquesFile UniquesData { get; private set; }
        /// <summary><c>reagents.json</c>.</summary>
        public ReagentsFile ReagentsData { get; private set; }
        /// <summary><c>tonics.json</c>.</summary>
        public TonicsFile TonicsData { get; private set; }
        /// <summary><c>loot_tables.json</c>.</summary>
        public LootTablesFile LootTablesData { get; private set; }
        /// <summary><c>vendors.json</c>.</summary>
        public VendorsFile VendorsData { get; private set; }
        /// <summary><c>monster_mods.json</c>.</summary>
        public MonsterModsFile MonsterModsData { get; private set; }
        /// <summary><c>enemies.json</c>.</summary>
        public EnemiesFile EnemiesData { get; private set; }
        /// <summary><c>zones.json</c>.</summary>
        public ZonesFile ZonesData { get; private set; }
        /// <summary><c>npcs.json</c>.</summary>
        public NpcsFile NpcsData { get; private set; }
        /// <summary><c>quests.json</c>.</summary>
        public QuestsFile QuestsData { get; private set; }
        /// <summary><c>lore_pickups.json</c>.</summary>
        public LorePickupsFile LorePickupsData { get; private set; }
        /// <summary><c>name_lists.json</c>.</summary>
        public NameListsFile NameLists { get; private set; }
        /// <summary><c>sounds.json</c>: sound events, music, ambience and what uses them.</summary>
        public SoundsFile SoundsData { get; private set; }
        /// <summary><c>keybinds.json</c>.</summary>
        public KeybindsFile KeybindsData { get; private set; }

        // ------------------------------------------------------------------ indexes

        /// <summary>Stat definitions by id.</summary>
        public IdIndex<StatDef> Stats { get; private set; }
        /// <summary>Classes by id.</summary>
        public IdIndex<ClassDef> Classes { get; private set; }
        /// <summary>Constellation nodes by id.</summary>
        public IdIndex<ConstellationNodeDef> Nodes { get; private set; }
        /// <summary>Rites by id.</summary>
        public IdIndex<RiteDef> Rites { get; private set; }
        /// <summary>Rite statuses by id.</summary>
        public IdIndex<RiteStatusDef> RiteStatuses { get; private set; }
        /// <summary>Insight ops by id.</summary>
        public IdIndex<InsightOpDef> InsightOps { get; private set; }
        /// <summary>Glyphs by id.</summary>
        public IdIndex<GlyphDef> Glyphs { get; private set; }
        /// <summary>Item classes by id.</summary>
        public IdIndex<ItemClassDef> ItemClasses { get; private set; }
        /// <summary>Item base types by id.</summary>
        public IdIndex<ItemBaseDef> ItemBases { get; private set; }
        /// <summary>Item affixes by id.</summary>
        public IdIndex<AffixDef> Affixes { get; private set; }
        /// <summary>Eldritch Uniques by id.</summary>
        public IdIndex<UniqueDef> Uniques { get; private set; }
        /// <summary>Unique effect handlers by id.</summary>
        public IdIndex<UniqueEffectDef> UniqueEffects { get; private set; }
        /// <summary>Reagents by id.</summary>
        public IdIndex<ReagentDef> Reagents { get; private set; }
        /// <summary>Tonic base types by id.</summary>
        public IdIndex<TonicBaseDef> Tonics { get; private set; }
        /// <summary>Tonic affixes by id.</summary>
        public IdIndex<TonicAffixDef> TonicAffixes { get; private set; }
        /// <summary>Loot tables by id.</summary>
        public IdIndex<LootTableDef> LootTables { get; private set; }
        /// <summary>Vendors by id.</summary>
        public IdIndex<VendorDef> Vendors { get; private set; }
        /// <summary>Monster modifiers by id.</summary>
        public IdIndex<MonsterModDef> MonsterMods { get; private set; }
        /// <summary>Monster rarities (normal, magic, rare, unique, boss) by id.</summary>
        public IdIndex<MonsterRarityDef> MonsterRarities { get; private set; }
        /// <summary>Enemies, elites and bosses by id.</summary>
        public IdIndex<EnemyDef> Enemies { get; private set; }
        /// <summary>Zones by id.</summary>
        public IdIndex<ZoneDef> Zones { get; private set; }
        /// <summary>Pack templates by id.</summary>
        public IdIndex<PackTemplateDef> PackTemplates { get; private set; }
        /// <summary>NPCs by id.</summary>
        public IdIndex<NpcDef> Npcs { get; private set; }
        /// <summary>Quests by id.</summary>
        public IdIndex<QuestDef> Quests { get; private set; }
        /// <summary>World flags by id.</summary>
        public IdIndex<QuestFlagDef> QuestFlags { get; private set; }
        /// <summary>Quest items by id.</summary>
        public IdIndex<QuestItemDef> QuestItems { get; private set; }
        /// <summary>Lore pickups by id.</summary>
        public IdIndex<LorePickupDef> LorePickups { get; private set; }
        /// <summary>Input actions by id.</summary>
        public IdIndex<KeybindActionDef> Actions { get; private set; }
        /// <summary>Dialogue scenes by scene id.</summary>
        public IdIndex<DialogueScene> DialogueScenes { get; private set; }
        /// <summary>Dialogue lines by line id (unique across all scenes).</summary>
        public IdIndex<DialogueLine> DialogueLines { get; private set; }

        /// <summary>The constellation as an adjacency graph.</summary>
        public ConstellationGraph Constellation { get; private set; }

        private readonly Dictionary<string, DialogueScene> _sceneOfLine = new Dictionary<string, DialogueScene>(StringComparer.Ordinal);
        private readonly Dictionary<string, (EnemyDef enemy, EnemyAttackDef attack)> _attacks = new Dictionary<string, (EnemyDef, EnemyAttackDef)>(StringComparer.Ordinal);
        private readonly Dictionary<string, (QuestDef quest, QuestObjective objective)> _objectives = new Dictionary<string, (QuestDef, QuestObjective)>(StringComparer.Ordinal);

        private GameDatabase() { }

        // ------------------------------------------------------------------ resolved lookups

        /// <summary>The scene a dialogue line belongs to.</summary>
        public DialogueScene GetSceneOfLine(string lineId)
        {
            if (lineId != null && _sceneOfLine.TryGetValue(lineId, out var s)) return s;
            throw new KeyNotFoundException("Unknown line id '" + lineId + "'.");
        }

        /// <summary>An enemy attack and its owner by attack id (attack ids are unique across enemies).</summary>
        public (EnemyDef enemy, EnemyAttackDef attack) GetAttack(string attackId)
        {
            if (attackId != null && _attacks.TryGetValue(attackId, out var a)) return a;
            throw new KeyNotFoundException("Unknown attack id '" + attackId + "'.");
        }

        /// <summary>A quest objective and its quest by objective id.</summary>
        public (QuestDef quest, QuestObjective objective) GetObjective(string objectiveId)
        {
            if (objectiveId != null && _objectives.TryGetValue(objectiveId, out var o)) return o;
            throw new KeyNotFoundException("Unknown objective id '" + objectiveId + "'.");
        }

        /// <summary>Monster scaling row for a monster level (1..100).</summary>
        public MonsterScalingRow GetMonsterScaling(int level)
        {
            var rows = Progression.MonsterScaling;
            if (level < 1 || level > rows.Count)
                throw new ArgumentOutOfRangeException(nameof(level), level, "Monster level must be 1.." + rows.Count + ".");
            return rows[level - 1];
        }

        // ------------------------------------------------------------------ loading

        /// <summary>
        /// Loads every <c>*.json</c> under <paramref name="dataDirectory"/> (recursively, skipping <c>_schemas</c>).
        /// </summary>
        /// <exception cref="DataLoadException">Any file is missing, malformed or inconsistent.</exception>
        public static GameDatabase LoadFromDirectory(string dataDirectory)
        {
            if (!Directory.Exists(dataDirectory))
                throw new DataLoadException(new[] { "data directory not found: " + dataDirectory });
            string root = Path.GetFullPath(dataDirectory);
            var sources = new List<DataSource>();
            foreach (string file in Directory.GetFiles(root, "*.json", SearchOption.AllDirectories).OrderBy(f => f, StringComparer.Ordinal))
            {
                string rel = file.Substring(root.Length).TrimStart(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar).Replace('\\', '/');
                if (rel.StartsWith("_schemas/", StringComparison.Ordinal)) continue;
                sources.Add(new DataSource(rel, File.ReadAllText(file)));
            }
            return LoadFromSources(sources);
        }

        /// <summary>
        /// Loads from in-memory file texts. Paths are relative to the data root
        /// (<c>rites.json</c>, <c>dialogue/intro_arrival.json</c>). Files under <c>_schemas/</c> are ignored.
        /// </summary>
        /// <exception cref="DataLoadException">Any file is missing, malformed or inconsistent.</exception>
        public static GameDatabase LoadFromSources(IEnumerable<DataSource> sources)
        {
            var errors = new List<string>();
            var byPath = new Dictionary<string, DataSource>(StringComparer.Ordinal);
            foreach (DataSource s in sources)
            {
                if (s == null) continue;
                if (s.RelativePath.StartsWith("_schemas/", StringComparison.Ordinal)) continue;
                if (byPath.ContainsKey(s.RelativePath)) { errors.Add(s.RelativePath + ": supplied twice"); continue; }
                byPath[s.RelativePath] = s;
            }

            var db = new GameDatabase();
            T Load<T>(string path) where T : class
            {
                if (!byPath.TryGetValue(path, out DataSource src)) { errors.Add(path + ": required file missing"); return null; }
                return Parse<T>(src, errors);
            }

            db.StatsData = Load<StatsFile>("stats.json");
            db.Constants = Load<ConstantsFile>("constants.json");
            db.Progression = Load<ProgressionFile>("progression.json");
            db.ClassesData = Load<ClassesFile>("classes.json");
            db.ConstellationData = Load<ConstellationFile>("constellation.json");
            db.RitesData = Load<RitesFile>("rites.json");
            db.GlyphsData = Load<GlyphsFile>("glyphs.json");
            db.ItemBasesData = Load<ItemBasesFile>("item_bases.json");
            db.AffixesData = Load<AffixesFile>("affixes.json");
            db.UniquesData = Load<UniquesFile>("uniques.json");
            db.ReagentsData = Load<ReagentsFile>("reagents.json");
            db.TonicsData = Load<TonicsFile>("tonics.json");
            db.LootTablesData = Load<LootTablesFile>("loot_tables.json");
            db.VendorsData = Load<VendorsFile>("vendors.json");
            db.MonsterModsData = Load<MonsterModsFile>("monster_mods.json");
            db.EnemiesData = Load<EnemiesFile>("enemies.json");
            db.ZonesData = Load<ZonesFile>("zones.json");
            db.NpcsData = Load<NpcsFile>("npcs.json");
            db.QuestsData = Load<QuestsFile>("quests.json");
            db.LorePickupsData = Load<LorePickupsFile>("lore_pickups.json");
            db.NameLists = Load<NameListsFile>("name_lists.json");
            db.KeybindsData = Load<KeybindsFile>("keybinds.json");
            db.SoundsData = Load<SoundsFile>("sounds.json");

            var scenes = new List<DialogueScene>();
            var scenePaths = new List<string>();
            foreach (var kv in byPath.OrderBy(k => k.Key, StringComparer.Ordinal))
            {
                string path = kv.Key;
                if (path.StartsWith(DialogueFolder, StringComparison.Ordinal))
                {
                    var scene = Parse<DialogueScene>(kv.Value, errors);
                    if (scene != null) { scenes.Add(scene); scenePaths.Add(path); }
                }
                else if (!RequiredFiles.Contains(path))
                {
                    errors.Add(path + ": unknown data file (no model for it; add a schema + regenerate, or move it out of the data folder)");
                }
            }

            // Stop before cross-checks if any required file failed: the walk would only add noise.
            if (errors.Count > 0) throw new DataLoadException(errors);

            var w = new DataWalker(errors);
            DataModelWalk.Walk(db.StatsData, "stats.json", w);
            DataModelWalk.Walk(db.Constants, "constants.json", w);
            DataModelWalk.Walk(db.Progression, "progression.json", w);
            DataModelWalk.Walk(db.ClassesData, "classes.json", w);
            DataModelWalk.Walk(db.ConstellationData, "constellation.json", w);
            DataModelWalk.Walk(db.RitesData, "rites.json", w);
            DataModelWalk.Walk(db.GlyphsData, "glyphs.json", w);
            DataModelWalk.Walk(db.ItemBasesData, "item_bases.json", w);
            DataModelWalk.Walk(db.AffixesData, "affixes.json", w);
            DataModelWalk.Walk(db.UniquesData, "uniques.json", w);
            DataModelWalk.Walk(db.ReagentsData, "reagents.json", w);
            DataModelWalk.Walk(db.TonicsData, "tonics.json", w);
            DataModelWalk.Walk(db.LootTablesData, "loot_tables.json", w);
            DataModelWalk.Walk(db.VendorsData, "vendors.json", w);
            DataModelWalk.Walk(db.MonsterModsData, "monster_mods.json", w);
            DataModelWalk.Walk(db.EnemiesData, "enemies.json", w);
            DataModelWalk.Walk(db.ZonesData, "zones.json", w);
            DataModelWalk.Walk(db.NpcsData, "npcs.json", w);
            DataModelWalk.Walk(db.QuestsData, "quests.json", w);
            DataModelWalk.Walk(db.LorePickupsData, "lore_pickups.json", w);
            DataModelWalk.Walk(db.NameLists, "name_lists.json", w);
            DataModelWalk.Walk(db.KeybindsData, "keybinds.json", w);
            DataModelWalk.Walk(db.SoundsData, "sounds.json", w);
            for (int i = 0; i < scenes.Count; i++) DataModelWalk.Walk(scenes[i], scenePaths[i], w);

            // Ids that are derived rather than declared (same rules as tools/validate_data.py).
            foreach (var b in db.ItemBasesData.Bases) foreach (string t in b.Tags) if (!w.HasId("item_tag", t)) w.DefineId("item_tag", t, "item_bases.json " + b.Id);
            foreach (string s in db.NpcsData.SpecialSpeakers) w.DefineId("special_speaker", s, "npcs.json special_speakers");
            w.DefineId("unlock_feature", "stash", "builtin");
            w.DefineId("any", "any", "builtin");
            w.ResolveReferences();

            db.BuildIndexes(scenes);
            db.CheckSemantics(w, errors);

            if (errors.Count > 0) throw new DataLoadException(errors);
            return db;
        }

        private static T Parse<T>(DataSource src, List<string> errors) where T : class
        {
            string file = src.RelativePath;
            if (string.IsNullOrWhiteSpace(src.Json)) { errors.Add(file + ": file is empty"); return null; }
            int before = errors.Count;
            var settings = new JsonSerializerSettings
            {
                MissingMemberHandling = MissingMemberHandling.Error,
                DateParseHandling = DateParseHandling.None,
                FloatParseHandling = FloatParseHandling.Double,
                MetadataPropertyHandling = MetadataPropertyHandling.Ignore,
                TypeNameHandling = TypeNameHandling.None,
                Error = (sender, args) =>
                {
                    if (args.CurrentObject == args.ErrorContext.OriginalObject)
                        errors.Add(file + ": " + args.ErrorContext.Error.Message);
                    args.ErrorContext.Handled = true;
                },
            };
            T result;
            try
            {
                result = JsonConvert.DeserializeObject<T>(src.Json, settings);
            }
            catch (Exception e) // malformed JSON text that the serializer could not recover from
            {
                errors.Add(file + ": cannot parse: " + e.Message);
                return null;
            }
            if (result == null && errors.Count == before) errors.Add(file + ": top-level value is null");
            return errors.Count == before ? result : null;
        }

        private void BuildIndexes(List<DialogueScene> scenes)
        {
            Stats = new IdIndex<StatDef>("stat", StatsData.Stats, x => x.Id);
            Classes = new IdIndex<ClassDef>("class", ClassesData.Classes, x => x.Id);
            Nodes = new IdIndex<ConstellationNodeDef>("node", ConstellationData.Nodes, x => x.Id);
            Rites = new IdIndex<RiteDef>("rite", RitesData.Rites, x => x.Id);
            RiteStatuses = new IdIndex<RiteStatusDef>("status", RitesData.Statuses, x => x.Id);
            InsightOps = new IdIndex<InsightOpDef>("insight_op", RitesData.InsightOps, x => x.Id);
            Glyphs = new IdIndex<GlyphDef>("glyph", GlyphsData.Glyphs, x => x.Id);
            ItemClasses = new IdIndex<ItemClassDef>("item_class", ItemBasesData.ItemClasses, x => x.Id);
            ItemBases = new IdIndex<ItemBaseDef>("base", ItemBasesData.Bases, x => x.Id);
            Affixes = new IdIndex<AffixDef>("affix", AffixesData.Affixes, x => x.Id);
            Uniques = new IdIndex<UniqueDef>("unique", UniquesData.Uniques, x => x.Id);
            UniqueEffects = new IdIndex<UniqueEffectDef>("effect", UniquesData.Effects, x => x.Id);
            Reagents = new IdIndex<ReagentDef>("reagent", ReagentsData.Reagents, x => x.Id);
            Tonics = new IdIndex<TonicBaseDef>("tonic", TonicsData.Bases, x => x.Id);
            TonicAffixes = new IdIndex<TonicAffixDef>("tonic_affix", TonicsData.Affixes, x => x.Id);
            LootTables = new IdIndex<LootTableDef>("loot_table", LootTablesData.Tables, x => x.Id);
            Vendors = new IdIndex<VendorDef>("vendor", VendorsData.Vendors, x => x.Id);
            MonsterMods = new IdIndex<MonsterModDef>("monster_mod", MonsterModsData.Mods, x => x.Id);
            MonsterRarities = new IdIndex<MonsterRarityDef>("monster_rarity", Progression.MonsterRarities, x => x.Id);
            Enemies = new IdIndex<EnemyDef>("enemy", EnemiesData.Enemies, x => x.Id);
            Zones = new IdIndex<ZoneDef>("zone", ZonesData.Zones, x => x.Id);
            PackTemplates = new IdIndex<PackTemplateDef>("pack_template", ZonesData.PackTemplates, x => x.Id);
            Npcs = new IdIndex<NpcDef>("npc", NpcsData.Npcs, x => x.Id);
            Quests = new IdIndex<QuestDef>("quest", QuestsData.Quests, x => x.Id);
            QuestFlags = new IdIndex<QuestFlagDef>("flag", QuestsData.Flags, x => x.Id);
            QuestItems = new IdIndex<QuestItemDef>("quest_item", QuestsData.QuestItems, x => x.Id);
            LorePickups = new IdIndex<LorePickupDef>("lore", LorePickupsData.Pickups, x => x.Id);
            Actions = new IdIndex<KeybindActionDef>("action", KeybindsData.Actions, x => x.Id);
            DialogueScenes = new IdIndex<DialogueScene>("scene", scenes, x => x.Id);
            DialogueLines = new IdIndex<DialogueLine>("line", scenes.SelectMany(s => s.Lines), x => x.Id);

            foreach (DialogueScene s in scenes)
                foreach (DialogueLine l in s.Lines)
                    if (!_sceneOfLine.ContainsKey(l.Id)) _sceneOfLine[l.Id] = s;
            foreach (EnemyDef e in EnemiesData.Enemies)
                foreach (EnemyAttackDef a in e.Attacks)
                    if (!_attacks.ContainsKey(a.Id)) _attacks[a.Id] = (e, a);
            foreach (QuestDef q in QuestsData.Quests)
                foreach (QuestObjective o in q.Objectives)
                    if (!_objectives.ContainsKey(o.Id)) _objectives[o.Id] = (q, o);

            Constellation = new ConstellationGraph(ConstellationData);
        }

        private void CheckSemantics(DataWalker w, List<string> errors)
        {
            // Stat modifiers: MECHANICS §1.2 forbids "increased" on additive stats; skill-local stats never reach a stat sheet.
            foreach (var (stat, kind, location) in w.StatModifiers)
            {
                if (!Stats.TryGet(stat, out StatDef def)) continue; // already reported as unresolved
                if (def.Kind == "additive" && kind == "increased")
                    errors.Add(location + ": stat '" + stat + "' is additive; 'increased' modifiers are not allowed on it (MECHANICS 1.2)");
                if (def.Scope == "skill_local")
                    errors.Add(location + ": skill-local stat '" + stat + "' used as a stat modifier");
            }

            // Progression tables.
            var xp = Progression.XpTable;
            for (int i = 0; i < xp.Count; i++)
            {
                if (xp[i].Level != i + 1) errors.Add("progression.json.xp_table[" + i + "]: levels must run 1..100 in order");
                if (i > 0 && xp[i].TotalXp != xp[i - 1].TotalXp + xp[i - 1].XpToNext)
                    errors.Add("progression.json.xp_table[" + i + "]: total_xp is not cumulative");
            }
            var ms = Progression.MonsterScaling;
            for (int i = 0; i < ms.Count; i++)
                if (ms[i].Level != i + 1) errors.Add("progression.json.monster_scaling[" + i + "]: levels must run 1..100 in order");
            foreach (string r in new[] { "normal", "magic", "rare", "unique", "boss" })
                if (!MonsterRarities.Contains(r)) errors.Add("progression.json.monster_rarities: missing '" + r + "'");

            // Constellation and class starts.
            foreach (ClassDef c in ClassesData.Classes)
            {
                if (Nodes.TryGet(c.StartNode, out var n) && n.ClassStart != c.Id)
                    errors.Add("classes.json " + c.Id + ": start_node " + c.StartNode + " does not have class_start = " + c.Id);
                if (Rites.TryGet(c.StartingRite, out var r) && (r.ClassId != c.Id || r.UnlockLevel != 1))
                    errors.Add("classes.json " + c.Id + ": starting_rite must be a level-1 Rite of the class");
            }
            var unreachable = Constellation.UnreachableFrom(ConstellationData.RootNode);
            if (unreachable.Count > 0)
                errors.Add("constellation.json: graph not connected; unreachable from root: " + string.Join(", ", unreachable.Take(10)));

            // Rite-internal references (payload / behaviour ids are scoped to one Rite).
            foreach (RiteDef r in RitesData.Rites)
            {
                var payloads = new HashSet<string>(r.Payloads.Select(p => p.Id), StringComparer.Ordinal);
                var behaviours = new HashSet<string>(r.Behaviours.Select(b => b.Id), StringComparer.Ordinal);
                foreach (RiteBehaviour b in r.Behaviours)
                {
                    if (b.Payload != null && !payloads.Contains(b.Payload)) errors.Add("rites.json " + r.Id + ": behaviour " + b.Id + " payload '" + b.Payload + "' not defined");
                    if (b.Child != null && !behaviours.Contains(b.Child)) errors.Add("rites.json " + r.Id + ": behaviour " + b.Id + " child '" + b.Child + "' not defined");
                    foreach (string x in b.OnLand) if (!behaviours.Contains(x)) errors.Add("rites.json " + r.Id + ": behaviour " + b.Id + " on_land '" + x + "' not defined");
                }
                foreach (RitePayload p in r.Payloads)
                    if (p.ScaleOf != null && !payloads.Contains(p.ScaleOf)) errors.Add("rites.json " + r.Id + ": payload " + p.Id + " scale_of '" + p.ScaleOf + "' not defined");
                for (int i = 0; i < r.LevelTable.Count; i++)
                {
                    RiteLevelRow row = r.LevelTable[i];
                    if (row.Level != i + 1) errors.Add("rites.json " + r.Id + ": level_table levels must run 1..N in order");
                    foreach (RiteLevelPayload lp in row.Payloads)
                        if (!payloads.Contains(lp.Payload)) errors.Add("rites.json " + r.Id + ": level " + row.Level + " references payload '" + lp.Payload + "'");
                }
            }

            // Dialogue flow.
            foreach (DialogueLine l in DialogueLines)
            {
                string loc = GetSceneOfLine(l.Id).Id + " " + l.Id;
                if ((l.Conditions.Quest == null) != (l.Conditions.State == null)) errors.Add(loc + ": conditions.quest and conditions.state must appear together");
                if (l.Choices.Count > 0 && l.Next != null) errors.Add(loc + ": line has both choices and next");
                if (l.End && (l.Choices.Count > 0 || l.Next != null)) errors.Add(loc + ": end line cannot continue");
            }
        }
    }
}

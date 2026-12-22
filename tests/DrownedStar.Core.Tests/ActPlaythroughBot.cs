using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Dialogue;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>
    /// Headless Act I driver (seed of the QA bot): owns the Core systems, simulates combat as kill events with XP from
    /// <see cref="XpRules"/> (packs from zones.json, as in LEVELS.md §3), and exposes step helpers that assert each action
    /// succeeded so a blocked objective fails loudly at the step that broke.
    /// </summary>
    internal sealed class ActPlaythroughBot
    {
        public readonly GameDatabase Db = TestData.Db;
        public readonly EventBus Bus = new EventBus();
        public readonly XpRules Xp;
        public readonly CharacterProgression Prog;
        public readonly QuestSystem Quests;
        public readonly WorldState World;
        public readonly DialogueRunner Dialogue;
        public readonly StatCollection Stats;
        public readonly ConstellationAllocator Tree;
        public readonly string ClassId;
        public readonly IRandom Rng;
        /// <summary>Which choice to take: 0 = first, 1 = last, 2 = alternate.</summary>
        public readonly int ChoicePolicy;

        public readonly List<string> Log = new List<string>();
        public readonly List<QuestRewardGrant> Rewards = new List<QuestRewardGrant>();
        public readonly List<string> LinesPlayed = new List<string>();
        public double Dollars;
        public double SanityCharged;
        public int Kills;
        private int _choiceCounter;

        public ActPlaythroughBot(string classId, ulong seed, int choicePolicy)
        {
            ClassId = classId;
            ChoicePolicy = choicePolicy;
            Rng = new Pcg32(seed, 1);
            Xp = new XpRules(Db);
            Prog = new CharacterProgression(Xp, Bus);
            Quests = new QuestSystem(Db, Bus, Prog);
            World = new WorldState(Db, Quests, Bus);
            Dialogue = new DialogueRunner(Db, new QuestDialogueContext(Quests, World, classId), Bus, Rng.Fork(7));
            Stats = new StatCollection(StatRegistry.FromDatabase(Db));
            Tree = new ConstellationAllocator(Db, classId, Stats, () => PassivePoints.Total(Xp, Prog.Level, Quests.PassivePointsEarned), () => World.IsInTown);
            Bus.Subscribe<OnQuestRewarded>(e => { Rewards.Add(e.Grant); Dollars += e.Grant.Dollars; });
            Bus.Subscribe<OnLoreRead>(e => SanityCharged += e.SanityCost);
            Bus.Subscribe<OnDialogueLineShown>(e => LinesPlayed.Add(e.LineId));
            Bus.Subscribe<OnQuestUpdated>(e => Log.Add(e.QuestId + " " + e.OldState + "->" + e.NewState + (e.ObjectiveId != null ? " " + e.ObjectiveId : "")));
        }

        public string Keystone => ClassId switch { "occult_scholar" => "node_s_ks", "gunfighter" => "node_g_ks", _ => "node_z_ks" };

        // ------------------------------------------------------------------ dialogue

        private int PickChoice(IReadOnlyList<DialogueChoice> choices)
        {
            int n = choices.Count;
            int k = _choiceCounter++;
            return ChoicePolicy switch { 0 => 0, 1 => n - 1, _ => k % n };
        }

        /// <summary>Runs the running conversation to its end with the bot's choice policy (or a forced choice).</summary>
        public void RunConversation(int? forcedChoice = null)
        {
            int steps = 0;
            while (Dialogue.IsActive)
            {
                Assert.True(++steps < 200, "conversation did not end: " + Dialogue.CurrentLineId);
                Assert.False(string.IsNullOrEmpty(Dialogue.Text), "empty line " + Dialogue.CurrentLineId);
                if (Dialogue.Choices.Count > 0) Dialogue.Choose(forcedChoice ?? PickChoice(Dialogue.Choices));
                else Dialogue.Advance();
            }
        }

        public void Talk(string npcOrScene, int? forcedChoice = null)
        {
            Assert.True(Dialogue.TryStartScene(npcOrScene), "nothing to say: " + npcOrScene + " (" + Describe() + ")");
            RunConversation(forcedChoice);
        }

        public void Trigger(string trigger, string scene, int? forcedChoice = null, string enemy = null)
        {
            Assert.True(Dialogue.TryPlayTrigger(trigger, scene, enemy), "trigger did not play: " + trigger);
            RunConversation(forcedChoice);
        }

        // ------------------------------------------------------------------ world

        public void Enter(string zone)
        {
            Assert.True(World.TryEnterZone(zone), "exit closed: " + World.CurrentZone + " -> " + zone + " (" + Describe() + ")");
            DiscoverWaypoints(zone);
        }

        public void DiscoverWaypoints(string zone)
        {
            foreach (var w in Db.Zones.Get(zone).Waypoints) World.DiscoverWaypoint(w.Id);
        }

        public void TravelTo(string waypoint)
        {
            Assert.True(World.TryTravelToWaypoint(waypoint), "waypoint not available: " + waypoint);
            SpendPoints();
        }

        public void ReadAllLore(string zone)
        {
            foreach (LorePickupDef l in Db.LorePickups)
                if (l.Zone == zone && l.Placement == "slot") World.ReadLore(l.Id);
        }

        public void PickUp(string questItemId)
        {
            Assert.True(Db.QuestItems.Contains(questItemId), questItemId);
            Bus.Publish(new OnItemPickedUp(new ItemInstance { InstanceId = "it_" + questItemId, Kind = ItemKind.QuestItem, DefinitionId = questItemId }, null));
        }

        public void Reach(string location) => World.ReachLocation(location);

        // ------------------------------------------------------------------ combat simulation

        /// <summary>Level with its fraction when each area was cleared.</summary>
        public readonly System.Collections.Generic.List<string> LevelLog = new System.Collections.Generic.List<string>();

        private ZoneDef _zone;

        public void Kill(string enemyId, int monsterLevel, MonsterRarity rarity)
        {
            EnemyDef e = Db.Enemies.Get(enemyId);
            Bus.Publish(new OnEntityKilled(null, null, rarity, enemyId));
            Prog.AddXp(Xp.KillXp(Prog.Level, monsterLevel, rarity, e.XpMult * (_zone == null ? 1 : XpRules.ZoneShare(_zone, rarity))));
            Kills++;
        }

        private void KillPack(PackTemplateDef t, int level, double magicPct, double rarePct)
        {
            bool rare = Rng.ChancePct(rarePct);
            bool magic = !rare && Rng.ChancePct(magicPct);
            int magicLeft = Db.Progression.PackRules.MagicPackMaxMembers;
            bool leaderDone = false;
            if (t.RareLeader != null) { Kill(t.RareLeader, level, MonsterRarity.Rare); leaderDone = true; }
            foreach (var m in t.Members)
            {
                int n = Rng.NextInt((int)m.Count.Min, (int)m.Count.Max + 1);
                for (int i = 0; i < n; i++)
                {
                    MonsterRarity r = MonsterRarity.Normal;
                    if (rare && !leaderDone) { r = MonsterRarity.Rare; leaderDone = true; }
                    else if (magic && magicLeft > 0) { r = MonsterRarity.Magic; magicLeft--; }
                    Kill(m.Enemy, level, r);
                }
            }
        }

        /// <summary>Kills every fixed, elite and random pack of a zone (not its bosses), spending points between packs.</summary>
        public void ClearZone(string zoneId)
        {
            ZoneDef z = Db.Zones.Get(zoneId);
            _zone = z;
            foreach (var p in z.FixedPacks) { KillPack(Db.PackTemplates.Get(p.Template), p.MonsterLevel, p.MagicChancePct, p.RareChancePct); SpendPoints(); }
            foreach (var p in z.ElitePacks) { KillPack(Db.PackTemplates.Get(p.Template), p.MonsterLevel, 0, 0); SpendPoints(); }
            int mid = (int)Math.Round((z.LevelRange.Min + z.LevelRange.Max) / 2.0, MidpointRounding.AwayFromZero);
            for (int i = 0; i < z.RandomPacks.Count; i++)
            {
                string tid = z.RandomPacks.Pool[Rng.NextInt(0, z.RandomPacks.Pool.Count)];
                KillPack(Db.PackTemplates.Get(tid), mid, z.MagicPackChancePct, z.RarePackChancePct);
                SpendPoints();
            }
            LevelLog.Add(zoneId.Substring(0, zoneId.IndexOf('_')) + " " + (Prog.Level + (Prog.TotalXp - Xp.TotalXpForLevel(Prog.Level)) / (double)Xp.XpToNext(Prog.Level)).ToString("F2"));
        }

        public void KillBoss(string enemyId)
        {
            EnemyDef e = Db.Enemies.Get(enemyId);
            Kill(enemyId, e.MonsterLevel.Value, e.FixedRarity == "boss" ? MonsterRarity.Boss : MonsterRarity.Unique);
            SpendPoints();
        }

        // ------------------------------------------------------------------ build

        /// <summary>Spends free points: the class keystone path first, then the cheapest notable/any node.</summary>
        public void SpendPoints()
        {
            while (Tree.PointsAvailable > 0)
            {
                List<string> path = Tree.PathTo(Keystone);
                if (path != null && path.Count > 0) { Assert.True(Tree.TryAllocate(path[0])); continue; }
                string next = Db.ConstellationData.Nodes.Select(n => n.Id).FirstOrDefault(Tree.CanAllocate);
                Assert.NotNull(next);
                Assert.True(Tree.TryAllocate(next));
            }
        }

        // ------------------------------------------------------------------ assertions

        public void AssertState(string quest, QuestState state) =>
            Assert.True(Quests.GetState(quest) == state, quest + " is " + Quests.GetState(quest) + ", expected " + state + " (" + Describe() + ")");

        public string Describe()
        {
            var open = Db.Quests.Where(q => Quests.GetState(q.Id) == QuestState.Active)
                .Select(q => q.Id + "[" + string.Join(",", q.Objectives.Where(o => !Quests.IsObjectiveComplete(o.Id)).Select(o => o.Id)) + "]");
            return "zone=" + World.CurrentZone + " level=" + Prog.Level + " open=" + string.Join(" ", open);
        }
    }
}

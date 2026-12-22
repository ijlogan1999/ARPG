using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    /// <summary>Someone at a quest marker who can be talked round or fought.</summary>
    public sealed class QuestMeeting
    {
        internal QuestMeeting(string marker, string quest, string trigger, string who, string namedFlag, string item, string hostile, bool dropsItem)
        {
            MarkerId = marker;
            QuestId = quest;
            Trigger = trigger;
            Who = who;
            NamedFlag = namedFlag;
            ItemId = item;
            HostileId = hostile;
            HostileDropsItem = dropsItem;
        }

        /// <summary>Quest marker they are at.</summary>
        public string MarkerId { get; }
        /// <summary>Quest during which they are there.</summary>
        public string QuestId { get; }
        /// <summary>Dialogue trigger of the meeting.</summary>
        public string Trigger { get; }
        /// <summary>NPC or enemy id of the person.</summary>
        public string Who { get; }
        /// <summary>Flag the conversation sets when it ends in peace.</summary>
        public string NamedFlag { get; }
        /// <summary>Quest item they hand over.</summary>
        public string ItemId { get; }
        /// <summary>Enemy they turn into when it does not.</summary>
        public string HostileId { get; }
        /// <summary>True when that enemy's loot table holds the item; else it is left at the marker.</summary>
        public bool HostileDropsItem { get; }
    }

    // Bosses, people who may turn hostile, and what is said during a fight.
    public sealed partial class GameSession
    {
        /// <summary>Seconds between two lines of a boss in a fight.</summary>
        public const double BossBarkEveryS = 18;
        /// <summary>Least seconds between two remarks of the player character.</summary>
        public const double RemarkEveryS = 25;
        /// <summary>Life fraction below which the player character remarks on it.</summary>
        public const double LowLife = 0.3;

        private static readonly QuestMeeting[] Meetings =
        {
            new QuestMeeting("z02_q01", "quest_s02_what_the_water_kept", "nell_encounter", "enemy_named_nell_greeley", "flag_nell_named", "qitem_nells_ring", "enemy_named_nell_greeley", true),
            new QuestMeeting("z04_q01", "quest_m04_the_drowned_church", "eben_encounter", "npc_eben_coffin", "flag_eben_named", "qitem_sexton_key", "enemy_tidebound_dockhand", false),
        };

        /// <summary>Every meeting of the act.</summary>
        public static IReadOnlyList<QuestMeeting> AllMeetings => Meetings;

        private readonly Queue<(string trigger, string enemy)> _toSay = new Queue<(string, string)>();
        private readonly HashSet<string> _introduced = new HashSet<string>();
        private double _bossBarkIn, _remarkIn;
        private bool _lowLife;

        /// <summary>Someone says a line in passing (speaker name, text); it is shown as a subtitle.</summary>
        public event Action<string, string> Spoken;

        /// <summary>The encounter that is being fought, or null.</summary>
        public AiAgent Boss
        {
            get
            {
                foreach (AiAgent a in Director.Agents)
                    if (a.Monster.IsAlive && !a.IsDespawned && a.Behaviour is EncounterBehaviour b && b.Encounter.Started) return a;
                return null;
            }
        }

        /// <summary>Puts a boss of the current zone at its place.</summary>
        public AiAgent SpawnBoss(ZoneBoss boss)
        {
            if (boss == null) throw new ArgumentNullException(nameof(boss));
            EnemyDef e = Db.Enemies.Get(boss.Enemy);
            Position3 at = ZoneMap.Place(Db.Zones.Get(World.CurrentZone), boss.Submap, boss.PosM);
            AiSpawnOptions options = boss.ExhibitYawDeg == null ? null : new AiSpawnOptions { StartState = "disguised", ExhibitYaw = boss.ExhibitYawDeg };
            return Director.Spawn(e.Id, BossLevel(e), GameIds.ParseMonsterRarity(e.FixedRarity), at, options);
        }

        /// <summary>True when this boss was killed for good (its <c>dead_flag</c> is set).</summary>
        public bool IsBossGone(ZoneBoss boss) => boss.DeadFlag != null && Quests.HasFlag(boss.DeadFlag);

        private void RememberBoss(string enemyId)
        {
            if (World.CurrentZone == null) return;
            foreach (ZoneBoss b in Db.Zones.Get(World.CurrentZone).Bosses)
                if (b.Enemy == enemyId && b.DeadFlag != null) Quests.SetFlag(b.DeadFlag);
        }

        private int BossLevel(EnemyDef e) => e.MonsterLevel ?? throw new InvalidOperationException("enemies.json " + e.Id + " has no monster_level");

        /// <summary>Sanity the bosses drain per second at the player's place (0 = none).</summary>
        public double BossSanityDrain()
        {
            double rate = 0;
            foreach (AiAgent a in Director.Agents)
                if (a.Monster.IsAlive && !a.IsDespawned && a.Behaviour is EncounterBehaviour b) rate += b.SanityRateAt(Player.Position);
            return Math.Max(0, -rate);
        }

        /// <summary>The meeting that waits at a quest marker now, or null.</summary>
        public QuestMeeting MeetingAt(string markerId)
        {
            foreach (QuestMeeting m in Meetings)
                if (m.MarkerId == markerId && Quests.GetState(m.QuestId) == QuestState.Active && !Quests.HasFlag(m.NamedFlag) && NeedsQuestItem(m.ItemId)) return m;
            return null;
        }

        /// <summary>Starts the conversation of a meeting.</summary>
        public bool StartMeeting(QuestMeeting meeting) => !Dialogue.IsActive && Dialogue.TryPlayTrigger(meeting.Trigger);

        /// <summary>
        /// Ends a meeting after its conversation: they hand the item over (<paramref name="handedOver"/>, false when it must
        /// lie on the ground because there is no room or because the enemy does not carry it), or attack.
        /// </summary>
        /// <returns>The enemy, or null when it ended in peace.</returns>
        public AiAgent EndMeeting(QuestMeeting meeting, Position3 at, out bool handedOver)
        {
            if (Quests.HasFlag(meeting.NamedFlag))
            {
                handedOver = TakeQuestItem(meeting.ItemId);
                return null;
            }
            handedOver = meeting.HostileDropsItem;
            EnemyDef e = Db.Enemies.Get(meeting.HostileId);
            bool named = e.FixedRarity != null;
            return Director.Spawn(e.Id, named ? BossLevel(e) : AreaLevelAt(at), named ? GameIds.ParseMonsterRarity(e.FixedRarity) : MonsterRarity.Normal, at,
                new AiSpawnOptions { Aggro = true });
        }

        /// <summary>True while a running quest still asks for this item and the player does not carry it.</summary>
        public bool NeedsQuestItem(string questItemId)
        {
            if (Items.Inventory.CountOf(questItemId) > 0) return false;
            foreach (QuestDef q in Db.Quests)
            {
                if (Quests.GetState(q.Id) != QuestState.Active) continue;
                foreach (var o in q.Objectives)
                {
                    ObjectiveBinding b = Quests.BindingOf(o.Id);
                    if (b.Kind != ObjectiveKind.PickUp || Quests.IsObjectiveComplete(o.Id)) continue;
                    foreach (string target in b.Targets) if (target == questItemId) return true;
                }
            }
            return false;
        }

        // ------------------------------------------------------------------ things said in passing

        /// <summary>Asks for a line of a dialogue trigger. It waits while a conversation runs.</summary>
        public void Say(string trigger, string enemyId = null) => _toSay.Enqueue((trigger, enemyId));

        // The player character talks to themself now and then, never twice in a short time.
        private void Remark(string trigger)
        {
            if (_remarkIn > 0 || World.CurrentZone == null) return;
            _remarkIn = RemarkEveryS;
            Say(trigger);
        }

        private void ListenForStory()
        {
            _subscriptions.Add(Bus.Subscribe<OnLevelUp>(_ => Remark("level_up")));
            _subscriptions.Add(Bus.Subscribe<OnSanityThresholdChanged>(e => { if (e.Current > e.Previous) Remark("low_sanity"); }));
            _subscriptions.Add(Bus.Subscribe<OnBreakdownEnded>(_ => Remark("breakdown_recover")));
            _subscriptions.Add(Bus.Subscribe<OnHavenLit>(_ => Remark("enter_haven")));
            _subscriptions.Add(Bus.Subscribe<OnLoreRead>(e => { if (e.FirstRead && e.SanityCost > 0) Remark("read_forbidden"); }));
            _subscriptions.Add(Bus.Subscribe<OnItemPickedUp>(e =>
            {
                if (e.Item.Rarity == RarityIds.Unique) Remark("item_found_unique");
                else if (e.Item.Rarity == RarityIds.Rare) Remark("item_found_rare");
            }));
            _subscriptions.Add(Bus.Subscribe<OnEntityKilled>(e =>
            {
                if (!e.IsHallucination) RememberBoss(e.EnemyId);
                string kind = e.IsHallucination ? null : BossKind(e.EnemyId);
                if (kind != null) Say(kind + "_death", e.EnemyId);
            }));
        }

        private string BossKind(string enemyId)
        {
            if (enemyId == null || !Db.Enemies.TryGet(enemyId, out EnemyDef e)) return null;
            switch (e.Tier)
            {
                case "elite": return "elite";
                case "mini_boss": return "miniboss";
                case "boss": return "boss";
                default: return null;
            }
        }

        // What the monsters did to the player's mind this frame, and what is said about it.
        private void TickStory(double dt)
        {
            foreach (AiEvent e in Director.Events)
            {
                if (e.Kind == AiEventKind.SanityLoss) Player.SanitySystem.Lose(e.Value, e.Id);
                else if (e.Kind == AiEventKind.PhaseStarted) OnBossPhase(e);
            }
            if (_remarkIn > 0) _remarkIn -= dt;
            bool low = Player.IsAlive && Player.Life.Current < Player.Life.Max * LowLife;
            if (low && !_lowLife) Remark("low_life");
            _lowLife = low;

            AiAgent boss = Boss;
            if (boss == null || !Player.IsAlive) _bossBarkIn = BossBarkEveryS;
            else if ((_bossBarkIn -= dt) <= 0)
            {
                _bossBarkIn = BossBarkEveryS;
                string kind = BossKind(boss.Profile.Enemy.Id);
                Say(kind == "boss" ? "boss_phase_" + (((EncounterBehaviour)boss.Behaviour).Encounter.PhaseIndex + 1) : kind + "_bark", boss.Profile.Enemy.Id);
            }
            if (_toSay.Count == 0 || Dialogue.IsActive) return;
            (string trigger, string enemy) = _toSay.Dequeue();
            if (!Dialogue.TryPlayTrigger(trigger, null, enemy)) return;
            while (Dialogue.IsActive)
            {
                Spoken?.Invoke(Dialogue.SpeakerName, Dialogue.Text);
                if (Dialogue.Choices.Count > 0) Dialogue.Cancel(); // a question needs a conversation, not a remark
                else Dialogue.Advance();
            }
        }

        private void OnBossPhase(in AiEvent e)
        {
            string id = e.Agent.Profile.Enemy.Id, kind = BossKind(id);
            if (kind == null) return;
            _bossBarkIn = BossBarkEveryS;
            int phase = ((EncounterBehaviour)e.Agent.Behaviour).Encounter.PhaseIndex;
            if (phase == 0) { if (_introduced.Add(id) && kind != "boss") Say(kind + "_intro", id); }
            else
            {
                Player.Tonics.OnBossPhaseChange();
                if (kind == "boss") Say("boss_phase_" + (phase + 1) + "_start", id);
            }
        }
    }
}

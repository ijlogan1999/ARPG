using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;

namespace DrownedStar.Game.Session
{
    /// <summary>
    /// Owns every Core system of one play session and connects them (kills give XP and loot, equipment changes the
    /// weapon profile, level-ups reach the stat sheet). A plain class: MonoBehaviours only read it and forward facts.
    /// </summary>
    public sealed class GameSession : IDisposable
    {
        private readonly List<IDisposable> _subscriptions = new List<IDisposable>();
        private readonly XpRules _xpRules;
        private readonly IRandom _lootRng;
        private readonly HashSet<string> _killedOnce = new HashSet<string>();

        /// <summary>Creates a session with a new character of a class.</summary>
        public GameSession(GameDatabase db, string classId, int level, ulong seed, IAiWorld world)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            Registry = StatRegistry.FromDatabase(db);
            var root = new Pcg32(seed, 7);
            Bus = new EventBus();
            Combat = new CombatSystems(db, root.Fork(1), Bus);
            CombatRng = root.Fork(5);
            _lootRng = root.Fork(6);

            Player = Character.Create(db, Registry, classId, level, root.Fork(2));
            Player.Ailments = Combat.Ailments;
            Player.AttachSanity(Bus, root.Fork(3));
            Statuses = new StatusTracker();

            _xpRules = new XpRules(db);
            Progression = new CharacterProgression(_xpRules, Bus) { Owner = Player };
            Progression.Restore(_xpRules.TotalXpForLevel(level));

            var generator = new ItemGenerator(db);
            Catalog = generator.Catalog;
            Loot = new LootDropper(generator);
            Items = new PlayerItems(Catalog, Player.Stats);

            var panel = new RitePanel(db, classId) { CharacterLevel = level };
            Skills = SkillRuntime.CreateForClass(db, panel, Player, new SanityRules(db));
            Skills.Sanity = Player.SanitySystem;
            Items.Equipment.Changed += OnEquipmentChanged;
            GiveStartingKit(db.Classes.Get(classId), generator, root.Fork(8));

            Player.SyncPools();
            Player.Life.Fill();
            Player.Will.Fill();
            Player.Ward.Fill();

            Director = new AiDirector(db, Registry, world, root.Fork(4));
            Director.PackAggroed += _ => Player.SanitySystem.OnPackAggroed();
            _subscriptions.Add(Bus.Subscribe<OnEntityKilled>(OnKilled));
            _subscriptions.Add(Bus.Subscribe<OnLevelUp>(OnLevelledUp));
            _subscriptions.Add(Bus.Subscribe<OnDollarsDropped>(e => Items.Wallet.Add(e.Amount)));
        }

        public GameDatabase Db { get; }
        public StatRegistry Registry { get; }
        public EventBus Bus { get; }
        public CombatSystems Combat { get; }
        public IRandom CombatRng { get; }
        public Character Player { get; }
        public StatusTracker Statuses { get; }
        public CharacterProgression Progression { get; }
        public ItemCatalog Catalog { get; }
        public LootDropper Loot { get; }
        public PlayerItems Items { get; }
        public SkillRuntime Skills { get; }
        public AiDirector Director { get; }
        /// <summary>Monsters killed so far (phantoms excluded).</summary>
        public int Kills { get; private set; }

        /// <summary>Slots every Rite of the class that the level allows, in the class's default slots.</summary>
        public void SlotAvailableRites()
        {
            foreach (string id in Db.Classes.Get(Player.ClassId).RitePool)
                if (Skills.Panel.SlotOf(id) < 0 && Db.Rites.Get(id).UnlockLevel <= Player.Level)
                    Skills.Panel.AutoPlace(Loot.Generator.CreateRite(id, _lootRng));
        }

        /// <summary>Resolves one skill hit on a monster through the damage pipeline.</summary>
        public DamageResult HitMonster(HitTemplate template, int slot, AiAgent target)
        {
            Hit hit = Skills.HitBuilder.Build(template, Player, Combat.Pipeline, CombatRng);
            if (template.StaggerPct > 0) hit.StaggerMultiplier = template.StaggerPct / 100.0;
            DamageResult result = Combat.Pipeline.Resolve(hit, target.Monster);
            Director.NotifyMonsterHit(target);
            if (result.Killed) Skills.NotifyKill(slot);
            else if (!result.Ignored) ApplyStatus(template.OnHitStatus, target);
            return result;
        }

        /// <summary>Applies a hostile status (curse, slow) to a monster.</summary>
        public void ApplyStatus(StatusApplication status, AiAgent target)
        {
            if (status != null && target.Monster.IsAlive) Statuses.Apply(target.Monster.Stats, status, target.Monster.Rarity);
        }

        /// <summary>
        /// Resolves an enemy attack against the player at its impact time. Mirrors the headless AiCombatHarness, which
        /// the Core tests cover: inside the telegraphed area, in sight unless unblockable, then the damage pipeline.
        /// </summary>
        public bool ResolveEnemyAttack(in AttackRequest request)
        {
            if (!Player.IsAlive || request.Agent == null || request.Attack == null) return false;
            if (!TelegraphGeometry.Contains(request.Area, Player.Position)) return false;
            bool placed = request.Area.Anchor == TelegraphAnchor.Target || request.Area.Anchor == TelegraphAnchor.Landing;
            if (!request.Unblockable && !placed && !Director.World.HasLineOfSight(request.Area.Origin, Player.Position)) return false;
            HitSpec spec = request.BuildSpec(CombatRng);
            spec.Target = Player;
            DamageResult result = Combat.Pipeline.Resolve(Combat.Pipeline.BuildHit(request.Agent.Monster, spec), Player);
            if (result.Ignored || result.Evaded) return false;
            if (request.SanityLossOnHit > 0) Player.SanitySystem.Lose(request.SanityLossOnHit, request.Attack.Id);
            Director.NotifyAttackLanded(request);
            return true;
        }

        /// <summary>Advances ailments, statuses, monsters, sanity and the player, after skills and AI have run this frame.</summary>
        public void TickSystems(double dt)
        {
            bool engaged = false;
            foreach (AiAgent a in Director.Agents)
            {
                if (!a.Monster.IsAlive) continue;
                a.Monster.Tick(dt);
                engaged |= a.Engaged;
            }
            Combat.Tick(dt);
            Statuses.Tick(dt);
            Player.SanitySystem.Tick(dt);
            Player.EnemiesNearby = engaged;
            Player.Tick(dt);
        }

        /// <summary>Releases event subscriptions.</summary>
        public void Dispose()
        {
            foreach (IDisposable s in _subscriptions) s.Dispose();
            _subscriptions.Clear();
        }

        private void GiveStartingKit(ClassDef cls, ItemGenerator generator, IRandom rng)
        {
            foreach (var gear in cls.StartingGear)
            {
                ItemInstance item = generator.Create(gear.Base, RarityIds.Common, 1, rng);
                if (!Items.TryPickUp(item)) throw new InvalidOperationException("no room for starting item " + gear.Base);
                InventoryEquipResult equipped = Items.EquipFromInventory(item.InstanceId, Player.Level);
                if (!equipped.Success) throw new InvalidOperationException("cannot equip starting item " + gear.Base + ": " + equipped.Outcome);
            }
            Skills.Panel.AutoPlace(generator.CreateRite(cls.StartingRite, rng));
        }

        private void OnEquipmentChanged(EquipmentSlot slot)
        {
            Player.SyncPools();
            if (slot != EquipmentSlot.MainHand) return;
            WeaponProperties w = Items.Equipment.GetWeapon(EquipmentSlot.MainHand);
            Skills.MainHand = w == null ? null : new WeaponProfile(w.ItemClass, w.MinDamage, w.MaxDamage, w.CritChancePct,
                w.Chambers, w.ReloadTimeS, w.Tags, Items.Equipment.Get(EquipmentSlot.MainHand).DefinitionId);
        }

        private void OnKilled(OnEntityKilled e)
        {
            if (e.IsHallucination || !(e.Victim is Monster monster)) return;
            Kills++;
            Progression.AddXp(_xpRules.KillXp(Player.Level, monster.Level, e.Rarity, monster.Enemy.XpMult, 0, e.IsUnseen));
            var context = new LootContext
            {
                AreaLevel = monster.Level, MonsterRarity = e.Rarity, IsUnseen = e.IsUnseen, PlayerClassId = Player.ClassId,
                SanityState = Player.SanitySystem.State, FirstKill = _killedOnce.Add(monster.Enemy.Id),
                OwnedRiteIds = OwnedRites(),
            };
            Loot.Drop(Loot.TableForEnemy(monster.Enemy.Id, e.Rarity), context, _lootRng, Bus, monster.Position, monster.Enemy.Id);
        }

        private void OnLevelledUp(OnLevelUp e)
        {
            Player.SetLevel(e.NewLevel);
            Skills.Panel.CharacterLevel = e.NewLevel;
        }

        private HashSet<string> OwnedRites()
        {
            var owned = new HashSet<string>();
            for (int i = 0; i < RitePanel.SlotCount; i++)
            {
                RiteDef r = Skills.Panel.RiteAt(i);
                if (r != null) owned.Add(r.Id);
            }
            foreach (GridPlacement p in Items.Inventory.Items) if (p.Item.Kind == ItemKind.Rite) owned.Add(p.Item.DefinitionId);
            return owned;
        }
    }
}

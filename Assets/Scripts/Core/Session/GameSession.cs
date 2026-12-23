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

namespace DrownedStar.Core.Session
{
    /// <summary>
    /// Owns every Core system of one play session and connects them (kills give XP and loot, equipment changes the
    /// weapon profile, level-ups reach the stat sheet). A plain class: MonoBehaviours only read it and forward facts.
    /// </summary>
    public sealed partial class GameSession : IDisposable
    {
        private readonly List<IDisposable> _subscriptions = new List<IDisposable>();
        private readonly XpRules _xpRules;
        private readonly IRandom _lootRng;
        private readonly HashSet<string> _killedOnce = new HashSet<string>();

        /// <summary>
        /// Creates a session with a new character of a class. <paramref name="skillWorld"/> answers wall and ground
        /// questions for Rites; it may be left out over a <see cref="SimpleAiWorld"/>.
        /// </summary>
        public GameSession(GameDatabase db, string classId, int level, ulong seed, IAiWorld world, ISkillWorld skillWorld = null)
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
            Rites = new RiteExecutor(this, skillWorld ?? (world is SimpleAiWorld simple ? new SimpleSkillWorld(simple)
                : throw new ArgumentNullException(nameof(skillWorld))));
            EnemyAttacks = new EnemyAttackScheduler(this);
            Player.SanitySystem.Shield = loss => !HasMagic ? 0 : Skills.Fervour != null ? Skills.Fervour.AbsorbSanityLoss(loss) : loss;
            CreateLongTermSystems();
            ListenForOpening();
            _subscriptions.Add(Bus.Subscribe<OnBreakdownStarted>(_ => Backlash()));
            _subscriptions.Add(Bus.Subscribe<OnEntityKilled>(OnKilled));
            _subscriptions.Add(Bus.Subscribe<OnLevelUp>(OnLevelledUp));
            _subscriptions.Add(Bus.Subscribe<Quests.OnQuestRewarded>(e => OnRewarded(e.Grant)));
            _subscriptions.Add(Bus.Subscribe<OnDollarsDropped>(e => Items.Wallet.Add(e.Amount)));
            ListenForStory();
        }

        /// <summary>Game data.</summary>
        public GameDatabase Db { get; }
        /// <summary>Stat definitions.</summary>
        public StatRegistry Registry { get; }
        /// <summary>Event bus of this session.</summary>
        public EventBus Bus { get; }
        /// <summary>Damage pipeline and ailments.</summary>
        public CombatSystems Combat { get; }
        /// <summary>Random numbers for combat rolls.</summary>
        public IRandom CombatRng { get; }
        /// <summary>The player character.</summary>
        public Character Player { get; }
        /// <summary>Direction the player faces (unit, ground plane); set by whoever turns the body.</summary>
        public Position3 PlayerForward { get; set; }
        /// <summary>Running buffs and curses.</summary>
        public StatusTracker Statuses { get; }
        /// <summary>XP and level.</summary>
        public CharacterProgression Progression { get; }
        /// <summary>Item definitions.</summary>
        public ItemCatalog Catalog { get; }
        /// <summary>Loot rolls.</summary>
        public LootDropper Loot { get; }
        /// <summary>Equipment, inventory and wallet.</summary>
        public PlayerItems Items { get; }
        /// <summary>Rite use: costs, cooldowns, channels, class mechanics.</summary>
        public SkillRuntime Skills { get; }
        /// <summary>What the Rites put into the level.</summary>
        public RiteExecutor Rites { get; }
        /// <summary>Monsters.</summary>
        public AiDirector Director { get; }
        /// <summary>Enemy attacks on their way to impact.</summary>
        public EnemyAttackScheduler EnemyAttacks { get; }
        /// <summary>Monsters killed so far (phantoms excluded).</summary>
        public int Kills { get; private set; }

        /// <summary>Slots every Rite of the class that the level allows, in the class's default slots.</summary>
        /// <param name="carryRest">Also puts the ones that find no slot into the inventory.</param>
        public void SlotAvailableRites(bool carryRest = false)
        {
            foreach (string id in Db.Classes.Get(Player.ClassId).RitePool)
            {
                if (Skills.Panel.SlotOf(id) >= 0 || Db.Rites.Get(id).UnlockLevel > Player.Level || Items.Inventory.CountOf(id) > 0) continue;
                ItemInstance rite = Loot.Generator.CreateRite(id, _lootRng);
                if (Skills.Panel.AutoPlace(rite) < 0 && carryRest) Items.TryPickUp(rite);
            }
        }

        /// <summary>Resolves one skill hit on a monster through the damage pipeline.</summary>
        /// <remarks>Statuses, knockback and other riders belong to <see cref="RiteExecutor"/>; <paramref name="source"/> is a servitor, or null for the player.</remarks>
        public DamageResult HitMonster(HitTemplate template, int slot, AiAgent target, IDamageSource source = null)
        {
            Hit hit = Skills.HitBuilder.Build(template, source ?? Player, Combat.Pipeline, CombatRng, target.Monster);
            foreach (StatModifier m in template.ConditionalMods)
                if (m.Stat == "damage_vs_hue_touched_pct" && IsHueTouched(target)) hit.Damage = hit.Damage.Scaled(1 + m.Value / 100.0);
            DamageResult result = Combat.Pipeline.Resolve(hit, target.Monster);
            Director.NotifyMonsterHit(target);
            if (result.Killed) Skills.NotifyKill(slot);
            if (!result.Ignored && template.LifeOnHitPctOfMax > 0) Player.Life.Add(Player.Life.Max * template.LifeOnHitPctOfMax / 100.0);
            MonsterHit?.Invoke(new MonsterHitInfo(target, template, result));
            return result;
        }

        /// <summary>Applies <paramref name="seconds"/> of a damage-over-time template (ground effects) to a monster, scaled by the player's damage stats.</summary>
        public void DotMonster(HitTemplate template, double seconds, AiAgent target)
        {
            HitSpec spec = HitSpec.Create(Skills.HitBuilder.DotTick(template, seconds, Player.Stats), template.Tags | SkillTags.Dot, 0, 0);
            spec.BasePrepared = true;
            spec.ForceCrit = false;
            spec.Target = target.Monster;
            DamageByType damage = Combat.Pipeline.BuildHit(Player, spec).Damage;
            foreach (DamageType type in GameIds.DamageTypes)
                if (damage[type] > 0 && target.Monster.IsAlive) Combat.Pipeline.ResolveDot(Player, target.Monster, type, damage[type]);
            Director.NotifyMonsterHit(target);
        }

        /// <summary>Raised for every Rite or servitor hit on a monster.</summary>
        public event Action<MonsterHitInfo> MonsterHit;
        /// <summary>Raised when an enemy attack hits the player.</summary>
        public event Action<AttackRequest, DamageResult> PlayerHit;

        /// <summary>The class action (T): Annotate, reload or Testify. Testify slams after its cast time.</summary>
        public ClassActionOutcome UseClassAction()
        {
            if (!HasMagic) return new ClassActionOutcome();
            ClassActionOutcome outcome = Skills.TryClassAction();
            if (outcome.Testify != null) Rites.StartTestify(outcome.Testify);
            return outcome;
        }

        /// <summary>Starts a dodge roll; a Gunfighter reloads some rounds with it.</summary>
        public bool TryDodge()
        {
            if (!Player.TryDodge()) return false;
            Skills.Chambers?.OnDodge();
            return true;
        }

        /// <summary>Respawns the player and clears their Rites, buffs and channel. The caller moves the body.</summary>
        public bool Respawn(bool force = false)
        {
            if (!Player.Respawn(force)) return false;
            Skills.StopChannel();
            Rites.Clear();
            ClearHazards();
            ResetWater();
            DryTide();
            Statuses.RemoveAll(Player.Stats);
            Player.SyncPools();
            Director.ResetForPlayerRespawn();
            return true;
        }

        // Breakdown throws the enemies around the player back (constants.sanity.breakdown).
        private void Backlash()
        {
            Skills.StopChannel();
            var b = Db.Constants.Sanity.Breakdown;
            foreach (AiAgent a in Director.Agents)
                if (a.Monster.IsAlive && AiMath.Dist(a.Position, Player.Position) <= b.BacklashRadius) Rites.Push(a, b.BacklashKnockback);
        }

        /// <summary>Hue creatures, and any monster with the Hue-Touched modifier.</summary>
        public static bool IsHueTouched(AiAgent agent)
        {
            if (agent.Profile.Enemy.Faction == "hue") return true;
            if (agent.Mods != null) foreach (MonsterModDef m in agent.Mods) if (m.Id == "mod_hue_touched") return true;
            return false;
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
            if (request.Agent == null || request.Attack == null) return false;
            foreach (RiteAlly ally in Rites.Allies)
                if (!ally.Done && ally.IsAlive && TelegraphGeometry.Contains(request.Area, ally.Position))
                    Combat.Pipeline.Resolve(Combat.Pipeline.BuildHit(request.Agent.Monster, request.BuildSpec(CombatRng)), ally);
            if (!Player.IsAlive) return false;
            if (Rites.Dash != null && Rites.Dash.Airborne && (request.BuildSpec(CombatRng).Tags & SkillTags.Melee) != 0) return false;
            if (!TelegraphGeometry.Contains(request.Area, Player.Position)) return false;
            bool placed = request.Area.Anchor == TelegraphAnchor.Target || request.Area.Anchor == TelegraphAnchor.Landing;
            if (!request.Unblockable && !placed && !Director.World.HasLineOfSight(request.Area.Origin, Player.Position)) return false;
            HitSpec spec = request.BuildSpec(CombatRng);
            spec.Target = Player;
            DamageResult result = Combat.Pipeline.Resolve(Combat.Pipeline.BuildHit(request.Agent.Monster, spec), Player);
            if (result.Ignored || result.Evaded) return false;
            if (HasMagic) Skills.Fervour?.OnHitTaken(result.LifeLost, Player.Life.Max);
            PlayerHit?.Invoke(request, result);
            if (request.SanityLossOnHit > 0) Player.SanitySystem.Lose(request.SanityLossOnHit, request.Attack.Id);
            Director.NotifyAttackLanded(request);
            return true;
        }

        /// <summary>Advances ailments, statuses, monsters, sanity and the player, after skills and AI have run this frame.</summary>
        public void TickSystems(double dt)
        {
            bool engaged = false;
            double near = Db.Constants.CombatState.EnemyRadiusM;
            foreach (AiAgent a in Director.Agents)
            {
                if (!a.Monster.IsAlive) continue;
                a.Monster.Tick(dt);
                engaged |= a.Engaged && AiMath.Dist(a.Position, Player.Position) <= near;
            }
            Combat.Tick(dt);
            Statuses.Tick(dt);
            Player.SanitySystem.Tick(dt);
            Player.EnemiesNearby = engaged;
            TickStory(dt);
            TickHazards(dt);
            TickWater(dt);
            TickMarsh(dt);
            PlayTimeSeconds += dt;
            Skills.Panel.SwapLocked = Player.InCombat && !World.IsInTown && !Player.SanitySystem.Environment.InSafeHaven; // SKILLS 2
            Player.Tick(dt);
            ConstantsMovementTravel travel = Db.Constants.Movement.Travel;
            Player.TravelSpeedPct = World.IsInTown ? travel.TownSpeedPct : Player.InCombat ? 0 : travel.OutOfCombatSpeedPct;
        }

        /// <summary>Releases event subscriptions.</summary>
        public void Dispose()
        {
            Quests.Dispose();
            World.Dispose();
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
            int slot = 0;
            foreach (ClassStartingTonic t in cls.StartingTonics)
                for (int i = 0; i < t.Count && slot < Items.Equipment.TonicSlotCount; i++)
                    EquipTonic(slot++, generator.CreateTonic(t.Tonic, RarityIds.Common, 1, rng));
        }

        /// <summary>Puts a tonic into a belt slot (full) and returns the one it replaces.</summary>
        public ItemInstance EquipTonic(int slot, ItemInstance tonic)
        {
            ItemInstance old = Items.Equipment.SetTonic(slot, tonic);
            Player.Tonics.Equip(slot, tonic == null ? null : Db.Tonics.Get(tonic.DefinitionId));
            return old;
        }

        private void OnEquipmentChanged(EquipmentSlot slot)
        {
            Player.SyncPools();
            if (slot != EquipmentSlot.MainHand) return;
            WeaponProperties w = Items.Equipment.GetWeapon(EquipmentSlot.MainHand);
            Skills.MainHand = w == null ? null : new WeaponProfile(w.ItemClass, w.MinDamage, w.MaxDamage, w.CritChancePct,
                w.Chambers, w.ReloadTimeS, w.Tags, Items.Equipment.Get(EquipmentSlot.MainHand).DefinitionId);
            Skills.Panel.BasicAttack = RitePanel.BasicAttackFor(Db, Skills.MainHand);
        }

        private void OnKilled(OnEntityKilled e)
        {
            if (!(e.Victim is Monster monster)) return;
            foreach (AiAgent a in Director.Agents)
                if (a.Monster == monster && !e.IsHallucination) { Rites.OnMonsterKilled(a); break; }
            Statuses.RemoveAll(monster.Stats);
            if (e.IsHallucination) return;
            if (HasMagic) Skills.Fervour?.OnKill();
            Kills++;
            Progression.AddXp(KillXp(monster, e.Rarity, e.IsUnseen));
            var context = new LootContext
            {
                AreaLevel = monster.Level, MonsterRarity = e.Rarity, IsUnseen = e.IsUnseen, PlayerClassId = Player.ClassId,
                SanityState = Player.SanitySystem.State, FirstKill = _killedOnce.Add(monster.Enemy.Id),
                OwnedRiteIds = OwnedRites(), NeedsQuestItem = NeedsQuestItem, NoMagic = !HasMagic,
            };
            Loot.Drop(Loot.TableForEnemy(monster.Enemy.Id, e.Rarity), context, _lootRng, Bus, monster.Position, monster.Enemy.Id);
        }

        private long KillXp(Monster monster, MonsterRarity rarity, bool unseen) => _xpRules.KillXp(Player.Level, monster.Level, rarity,
            monster.Enemy.XpMult * (World.CurrentZone == null ? 1 : XpRules.ZoneShare(Db.Zones.Get(World.CurrentZone), rarity)), 0, unseen);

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
                ItemInstance r = Skills.Panel.RiteItemAt(i);
                if (r != null) owned.Add(r.DefinitionId);
            }
            foreach (GridPlacement p in Items.Inventory.Items) if (p.Item.Kind == ItemKind.Rite) owned.Add(p.Item.DefinitionId);
            return owned;
        }
    }
}

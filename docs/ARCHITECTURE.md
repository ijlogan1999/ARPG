# Architecture — Project Drowned Star

Owner: Tech Lead. Read this before writing code. Contracts here are binding (master prompt §8): code against the interfaces, not each other's internals.

## 1. Big picture

```
           Unity (Windows PC)                                     Cloud (.NET 8 SDK, no Unity)
┌──────────────────────────────────────────┐            ┌─────────────────────────────────────┐
│ Assets/Scripts/Game   (DrownedStar.Game) │            │ build/DrownedStar.Core.csproj       │
│  MonoBehaviour adapters, views, input,   │            │  compiles the same Core sources     │
│  physics/nav/anim/VFX/audio bridges      │            │  (netstandard2.1, C# 9)             │
│            │ holds & drives              │            │ tests/DrownedStar.Core.Tests (xUnit)│
│            ▼                             │            │  loads the real Assets/Data         │
│ Assets/Scripts/Core   (DrownedStar.Core) │◄───────────┤                                     │
│  pure C#: data, stats, combat math,      │  same .cs  └─────────────────────────────────────┘
│  sanity, items, skills, quests, saves    │
│            │ reads                       │
│            ▼                             │
│ Assets/Data/*.json  (+ _schemas)         │
└──────────────────────────────────────────┘
```

- **Core** holds every game rule. It never references `UnityEngine`, never reads the clock (`ITimeSource`), never calls `System.Random` (`IRandom`), and never touches files except `GameDatabase.LoadFromDirectory` (tools/tests/editor). It compiles and is unit-tested in the cloud.
- **Game** is a thin Unity layer: MonoBehaviours that own Core objects, forward input and engine facts (positions, collisions, animation events) into Core, and render Core state (HUD, VFX, audio). **No game rules in MonoBehaviours.** If you are writing a formula, a probability or a threshold in `Assets/Scripts/Game`, it belongs in Core.
- **Data** is the tuning surface. Designers change JSON, not code. `python3 tools/validate_data.py` must exit 0 and `dotnet test` must stay green after any data edit.

## 2. Module map (Core)

| Namespace / folder | What it is | Status | Owner (writes) |
|---|---|---|---|
| `DrownedStar.Core.Data` — `Core/Data/` | `GameDatabase` (load, validate, index), generated models (`Generated/*.g.cs`), `IdIndex<T>`, `ConstellationGraph`, JSON helper types | done | Tech Lead (models are generated: edit the schema, re-run `tools/codegen/gen_data_models.py`) |
| `DrownedStar.Core.Rng` — `Core/Rng/` | `IRandom`, `Pcg32`, `RandomExtensions` | done | Tech Lead |
| `DrownedStar.Core.Events` — `Core/Events/` | `IEventBus`, `EventBus`, the core event structs | done | Tech Lead (others may add events in their own files) |
| `DrownedStar.Core.Stats` — `Core/Stats/` | `StatRegistry`, `StatCollection`, `StatModifier`, `SkillTags`, conditions | done | Tech Lead |
| `DrownedStar.Core.Entities` — `Core/Entities/` | `IEntity`, `IDamageable`, `IDamageSource`, `ICombatant`, `Resource`, `Position3`, enums + `GameIds` | done | Tech Lead |
| `DrownedStar.Core.Time` — `Core/Time/` | `ITimeSource`, `ManualTimeSource`, `GameTimer` | done | Tech Lead |
| `DrownedStar.Core.Save` — `Core/Save/` | `SaveGame` model, `SettingsSave`, `SaveSerializer` (+ migrations), `ISaveable` | done | Tech Lead |
| `DrownedStar.Core.Progression` — `Core/Progression/` | `XpRules`, `CharacterProgression`, `MonsterScaling`, `CharacterStatsFactory`, `ConstellationAllocator` (adjacency, D62 blocked starts, connected refunds, respec, keystones, save) | done | Progression Programmer (Tech Lead for the non-Constellation files) |
| `DrownedStar.Core.Combat` — `Core/Combat/` | `DamageByType`, `Hit`, `HitSpec`, `DamageResult`, `DamagePipeline` (MECHANICS 2.x, examples A/B/C), `AilmentSystem`, `CombatSystems`, `CombatConditionSource` | done | Gameplay Programmer |
| `DrownedStar.Core.Sanity` — `Core/Sanity/` | `SanityRules`, `SanitySystem` (drains, restores, horror sight with `rating_max`, breakdown), `HallucinationScheduler`, `UnseenFadeRule` (D27) | done | Gameplay Programmer |
| `DrownedStar.Core.Actors` — `Core/Actors/` | `Character`, `Monster` (attack specs from data tags), `CombatActor`, `TonicBelt`, `DodgeController`, `DeathRules`, `CombatSimulator` | done | Gameplay Programmer |
| `DrownedStar.Core.ClassMechanics` — `Core/ClassMechanics/` | `Marginalia`, `FirearmChambers`, `Fervour`, keystone dodges (`DodgeResolver`, `BraceState`, numbers in constants `movement.dodge`) | done | Skills Programmer |
| `DrownedStar.Core.Items` — `Core/Items/` | `ItemInstance`, `AffixRoll`, `ItemGenerator`, `ItemCatalog`, `ItemStatCalculator`, `InventoryGrid`, `Equipment`, `ReagentCrafting`, `ItemPricing` (vendors.json coefficients), `Wallet` | done | Items Programmer |
| `DrownedStar.Core.Loot` — `Core/Loot/` | `LootDropper` (gold, Rite/Glyph drop rules from data), `Vendor` | done | Items Programmer |
| `DrownedStar.Core.Skills` — `Core/Skills/` | `RitePanel` (Rite level from `rite_level_add`), `RiteRules`, `SkillResolver`, `SkillRuntime`, `SkillHitBuilder`, `StatusTracker`, `WeaponProfile` | done | Skills Programmer |
| `DrownedStar.Core.Quests` — `Core/Quests/` | `QuestSystem` (objective bindings read from quests.json `type`/`target`/`count`), `ObjectiveBindings` (data → binding builder), quest events | done | Progression Programmer |
| `DrownedStar.Core.Dialogue` / `World` — `Core/Dialogue/`, `Core/World/` | `DialogueRunner` (sequences vs bark pools), `QuestDialogueContext`, `WorldState` (zones, waypoints, havens, structured exit unlocks, checkpoints, saves) | done | Progression Programmer |
| `DrownedStar.Core.AI` — `Core/AI/` | Engine-free enemy decision logic: aggro, pack rules, attack choice, boss phases, hallucination/Unseen spawning rules. Entry point `AiDirector` (+ `IAiWorld` implemented by Game/AI); `AiCombatHarness` for headless fights (D160–D163) | done (wave 2) | AI Programmer |

No `TODO(swarm)` stubs remain in Core (`grep -rn "TODO(swarm)" Assets/Scripts` is empty); new stubs must carry one naming the owner, the MECHANICS sections and the tests that apply.

### Folder ownership (write access)

| Folder | Owner |
|---|---|
| `Assets/Scripts/Core/{Data,Rng,Events,Stats,Entities,Time,Save}/`, `*.asmdef`, `Assets/link.xml`, `build/`, `tools/codegen/` | Tech Lead |
| `Assets/Scripts/Core/{Combat,Sanity,Actors}/` | Gameplay Programmer |
| `Assets/Scripts/Core/Progression/Constellation*`, `Core/{Quests,Dialogue,World}/` | Progression Programmer |
| `Assets/Scripts/Core/{Items,Loot}/` | Items Programmer |
| `Assets/Scripts/Core/{Skills,ClassMechanics}/` | Skills Programmer |
| `Assets/Scripts/Core/AI/` | AI Programmer |
| `Assets/Scripts/Game/<Area>/` (Player, Combat, Skills, Items, AI, UI, Audio, VFX, World) | the matching programmer; UI Programmer owns `Game/UI` + `Assets/UI` |
| `Assets/Scripts/Editor/` | Tech Lead (importers, build scripts); Level Builder adds `Editor/Levels/` |
| `tests/DrownedStar.Core.Tests/` | anyone adding Core code adds tests here, one file per area (`ItemGeneratorTests.cs`, ...) |
| `Assets/Data/`, `design/DATA_SCHEMA.md`, `tools/validate_data.py` | Data owner / Lead (code agents request changes, they don't edit) |

Small additions outside your folder (a new event struct, a new condition id) are fine if additive; anything that changes an existing public signature goes through the Tech Lead.

## 3. Key contracts

### 3.1 Data (`GameDatabase`)
- Load once at boot: `GameDatabase.LoadFromDirectory(path)` or `GameDatabase.LoadFromSources(IEnumerable<DataSource>)` (Unity TextAssets / StreamingAssets). The result is read-only; never mutate models.
- Raw files: `db.Constants`, `db.Progression`, `db.RitesData`, ... Indexed lookups: `db.Rites.Get("rite_x")` (throws `KeyNotFoundException` naming the type and id), `TryGet`, `Contains`, enumeration in file order. Also `db.DialogueLines`, `db.GetSceneOfLine`, `db.GetAttack`, `db.GetObjective`, `db.GetMonsterScaling(level)`, `db.Constellation` (graph).
- Load fails with one `DataLoadException` listing **all** problems (parse errors with line numbers, unknown/missing fields, bad enum values, duplicate ids, unresolved `x-ref`s, increased-on-additive mods, broken Rite payload/behaviour refs, constellation connectivity, dialogue flow).
- Models are generated from `Assets/Data/_schemas`. To change a data shape: update the schema + `DATA_SCHEMA.md`, run `python3 tools/codegen/gen_data_models.py`, `python3 tools/validate_data.py`, `dotnet test`. Generated classes are `partial`: add helpers in a separate hand-written file in `Core/Data/`, never in `*.g.cs`.
- Polymorphic fields: `NumberList` (number or array), `NumberOrText`, `ObjectOrText<T>`; free-form `params` are `JObject`, read by the named handler.

### 3.2 Randomness
All rolls go through `IRandom` (`Pcg32`). One root seed per run, then `Fork(stream)` per system (loot, combat, AI, world) so systems don't disturb each other's sequences. Save the state (`SaveGame.Rng`). Never use `UnityEngine.Random` for gameplay (cosmetic-only jitter in VFX is fine).

### 3.3 Events
`IEventBus` is synchronous and typed. Events are `readonly struct`s implementing `IGameEvent`: `OnDamageDealt`, `OnEntityKilled`, `OnItemDropped`, `OnItemPickedUp`, `OnLevelUp`, `OnSanityThresholdChanged`, `OnBreakdownStarted`, `OnBreakdownEnded`, `OnQuestUpdated`, `OnAilmentApplied`. Subscribe returns an `IDisposable`; dispose it in `OnDestroy`. Handlers must be cheap and must not assume ordering beyond subscription order. Use events for "something happened"; call interfaces directly for "do this now".

### 3.4 Stats
- One `StatRegistry` per game (`StatRegistry.FromDatabase(db)`), one `StatCollection` per entity or Rite.
- Modifiers carry a **source** string; whoever adds modifiers removes them with `RemoveModifiersFromSource(source)`. Conventions: item instance id (`it_…`), node id (`node_…`), status id (`status_…`), `class:<id>`, `sanity_threshold`, `glyph:<instance id>`.
- Values: `Get(stat)` (cached), `Get(stat, SkillTags)` (tagged query), `GetMoreMultiplier(stat, tags)` (more-multipliers on additive damage/speed/damage-taken stats, MECHANICS 1.2), `Sum(tags, stats…)`, `GetEffectiveResistance(type)`, `IsSet(flag)`.
- Conditional modifiers (`StatModifier.Condition`) read the collection's `IConditionSource` (`ConditionState`); change a condition and every affected stat updates. Sanity threshold bonuses are added once via `SanityRules.CreateThresholdModifiers()` and switched with `SanityRules.ApplyConditions`.
- Attribute bonuses (MECHANICS 1.3) and the elemental-resistance shorthands are applied automatically from registry rules.
- `increased` on a non-scalable stat throws (data load also rejects it).

### 3.5 Entities and damage
- Core entity classes implement `IEntity` / `IDamageable` / `ICombatant`. Pools are `Resource` objects (`SetMax` keeps the ratio).
- Damage flows: Skill/AI → `IDamagePipeline.BuildHit` → `Resolve(hit, target)` → `target.ApplyDamage(result)` → events → `IAilmentSystem.OnHitResolved`. The worked examples in MECHANICS 2.4–2.6 are reproduced in `StatTests` as a reference calculation the pipeline must match.

### 3.6 Time
Core reads time only through `ITimeSource` and `Tick(deltaSeconds)` methods. The Unity layer has one `GameClock : MonoBehaviour, ITimeSource` that respects pause (D81) and time scale (hit-stop), and ticks Core systems in a fixed order from one place (`GameLoop.Update`): input → skills → AI → combat/ailments → sanity → progression → UI.

### 3.7 Saves
`SaveGame` (character, world/quests, stash, RNG) and `SettingsSave` are plain models; `SaveSerializer` converts to/from JSON with a `version` field and a migration chain (`ISaveMigration`). Systems implement `ISaveable` (`WriteTo` / `ReadFrom`). The Unity layer writes the text to `Application.persistentDataPath` (write to a temp file, then replace, to survive crashes). Items in saves are `ItemInstance` — the same class used at runtime.

## 4. How the Unity layer wraps Core

Pattern: **the MonoBehaviour holds a Core object and adapts it to the engine.**

```csharp
// Assets/Scripts/Game/Player/PlayerView.cs  (illustrative)
public sealed class PlayerView : MonoBehaviour
{
    [SerializeField] Animator animator;
    PlayerCharacter _player;               // Core object: stats, pools, progression (ICombatant)
    IDisposable _levelUpSub;

    public void Bind(PlayerCharacter player, IEventBus bus)
    {
        _player = player;
        _levelUpSub = bus.Subscribe<OnLevelUp>(e => { if (e.Entity == _player) PlayLevelUpVfx(); });
    }

    void Update()
    {
        _player.SetPosition(transform.position.ToCore());   // engine fact -> Core
        animator.SetFloat("MoveSpeed", (float)_player.Stats.Get("movement_speed_pct")); // Core -> view
    }

    void OnDestroy() => _levelUpSub?.Dispose();
}
```

Rules:
1. MonoBehaviours own engine things (transforms, colliders, NavMeshAgents, animators, VFX, audio sources, UI documents) and **forward** facts to Core: "projectile collider hit entity X", "animation event 'hit' fired", "player pressed slot 2 at cursor P".
2. Core decides outcomes (damage, ailment, loot, XP, sanity) and publishes events; views react to events or poll Core state for display.
3. One composition root (`GameBootstrap`) loads the `GameDatabase`, builds the `StatRegistry`, `EventBus`, root `Pcg32`, `GameClock`, and the Core systems, and hands them to views. No singletons inside Core; a single `ServiceLocator`/bootstrap object in Game is acceptable.
4. ScriptableObjects are optional editor conveniences (e.g. view prefab tables keyed by data id); they never duplicate numbers that live in `Assets/Data`.
5. Conversions `Position3 ↔ Vector3` live in `Game/Util/CoreConversions.cs`.

## 5. Coding standards

- **C# 9, netstandard2.1 APIs** (Unity 6). No `record`s (they need `IsExternalInit`; add a polyfill in Core only if truly needed), no `System.Text.Json`, no `Span`-heavy APIs that Unity lacks, no `async` in Core (simulation is ticked).
- `Nullable` is disabled; document nullability in XML comments ("or null").
- Namespaces mirror folders: `DrownedStar.Core.<Area>`, `DrownedStar.Game.<Area>`, `DrownedStar.Editor`.
- Naming: PascalCase types/members, `_camelCase` private fields, `camelCase` locals/parameters. Data ids stay snake_case strings and are converted with `GameIds` / `SkillTagIds` / `ModifierKinds`.
- Every public type and member in Core has an XML `<summary>`. The build sets `TreatWarningsAsErrors` and generates documentation files, so missing/invalid XML docs and warnings fail the build.
- Fail loudly: throw with a message naming the id and file/path; never silently default a missing id. Catch only at boundaries (boot, save load) and report.
- Numbers: `double` in Core for determinism and to match MECHANICS worked examples; Unity views cast to `float`. Percentages are whole numbers (`20` = 20 %), times in seconds, distances in metres.
- Allocation: Core runs every frame — avoid LINQ and allocations in per-hit/per-tick paths (LINQ is fine at load time and in tests).
- Determinism: no `Dictionary` iteration order dependence in gameplay outcomes; no `DateTime`; no static mutable state in Core except registration tables set at boot.
- Tests: each Core feature ships with xUnit tests in `tests/DrownedStar.Core.Tests`, using the real data (`TestData.Db`) where possible, `ManualTimeSource` for time, and seeded `Pcg32` for rolls. MECHANICS "unit-test anchors" are mandatory tests.
- Verify before handing back: `dotnet build DrownedStar.sln` (0 warnings) and `dotnet test` (all green); after data edits also `python3 tools/validate_data.py`.

## 6. Build and test commands

```
dotnet build DrownedStar.sln            # Core (netstandard2.1) + tests
dotnet test                             # xUnit, loads Assets/Data
python3 tools/validate_data.py          # full schema + semantic data validation
python3 tools/codegen/gen_data_models.py  # regenerate Core/Data/Generated after a schema change
```

Unity side: see `swarm/UNITY_SETUP.md`.

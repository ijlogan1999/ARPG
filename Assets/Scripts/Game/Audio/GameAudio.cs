using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Audio;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Player;
using DrownedStar.Game.UI;
using DrownedStar.Game.Util;
using DrownedStar.Game.World;
using UnityEngine;

namespace DrownedStar.Game.Audio
{
    /// <summary>
    /// Everything that is heard in a play scene: turns what happens in the session into sound events, and keeps music,
    /// ambience and the sounds of a troubled mind in step with it. Which sound belongs to what is in sounds.json.
    /// </summary>
    public sealed class GameAudio : IDisposable
    {
        private const float PlayerStride = 1.5f, EnemyStride = 1.1f, StepRange = 16, IdleRange = 14, EarHeight = 1.6f;
        private const float HeavyShare = 0.15f, EmitterRange = 14, FadeAmbience = 2, FadeSanity = 0.7f;

        private sealed class Tracked
        {
            public EnemySoundsDef Sounds;
            public int Attack;
            public float Walked, IdleIn;
            public Position3 At;
        }

        private readonly GameSession _session;
        private readonly SoundsFile _cfg;
        private readonly Transform _body, _ear;
        private readonly AudioLowPassFilter _muffle;
        private readonly ZoneSoundsDef _zone;
        private readonly bool _hub;
        private readonly Dictionary<string, EnemySoundsDef> _enemySounds = new Dictionary<string, EnemySoundsDef>(StringComparer.Ordinal);
        private readonly Dictionary<string, EnemySoundsAttack> _attackSounds = new Dictionary<string, EnemySoundsAttack>(StringComparer.Ordinal);
        private readonly Dictionary<string, RiteSoundsDef> _riteSounds = new Dictionary<string, RiteSoundsDef>(StringComparer.Ordinal);
        private readonly Dictionary<AiAgent, Tracked> _tracked = new Dictionary<AiAgent, Tracked>();
        private readonly Dictionary<Transform, SoundPlayer.Voice> _emitters = new Dictionary<Transform, SoundPlayer.Voice>();
        private readonly List<IDisposable> _subscriptions = new List<IDisposable>();
        private readonly SoundPlayer.Voice _bed, _bedBelow, _whispers, _tinnitus, _drone;
        private readonly string[] _haven;
        private SoundPlayer.Voice _channel;
        private float _scratchIn = 1, _oneShotIn = 6, _burstIn = 5, _beatIn, _lowLifeIn, _walked;
        private bool _wasAlive = true, _wasReloading, _wasHaven, _fightWon, _lastHitEldritch;
        private Vector3 _lastAt;
        private int _rounds;
        private readonly List<Transform> _silent = new List<Transform>();

        /// <summary>Starts listening to a session.</summary>
        public GameAudio(GameSession session, SoundBank bank, Core.Save.AudioSettings settings, PlayerActions actions, Transform body, Camera camera, Transform parent)
        {
            _session = session;
            _cfg = session.Db.SoundsData;
            _body = body;
            _lastAt = body.position;
            _haven = new[] { _cfg.Music.Haven };
            foreach (EnemySoundsDef e in _cfg.Enemies)
            {
                _enemySounds[e.Enemy] = e;
                foreach (EnemySoundsAttack a in e.Attacks) _attackSounds[a.Attack] = a;
            }
            foreach (RiteSoundsDef r in _cfg.Rites) _riteSounds[r.Rite] = r;
            string zone = session.World.CurrentZone;
            _zone = _cfg.Zones.Find(z => z.Zone == zone) ?? _cfg.Zones[0];
            _hub = zone != null && session.Db.Zones.Get(zone).Type == "hub";

            // The listener stands where the character stands, turned like the camera, so that left is left on the screen.
            if (camera.TryGetComponent(out AudioListener old)) { old.enabled = false; UnityEngine.Object.Destroy(old); }
            _ear = new GameObject("Ears", typeof(AudioListener)).transform;
            _ear.SetParent(parent, false);
            _ear.rotation = Quaternion.Euler(0, camera.transform.eulerAngles.y, 0);
            _muffle = _ear.gameObject.AddComponent<AudioLowPassFilter>();
            _muffle.cutoffFrequency = 22000;
            _muffle.enabled = false;
            var room = new GameObject("Room").AddComponent<AudioReverbZone>();
            room.transform.SetParent(parent, false);
            room.minDistance = 5000;
            room.maxDistance = 6000;
            room.reverbPreset = AudioReverbPreset.User;
            room.decayTime = (float)_zone.Reverb.DecayS;
            room.room = Mathf.RoundToInt((float)_zone.Reverb.LevelDb * 100);
            room.roomHF = -1200;
            room.reverb = 0;
            room.reflections = -1500;

            Player = new SoundPlayer(_cfg, bank, settings, parent) { Ear = body.position };
            Music = new MusicDirector(Player, _cfg.Music);
            Threat = new ThreatMeter(_cfg.Music);
            _bed = Player.Play(_zone.Bed, level: 0);
            _bedBelow = Player.Play(_zone.BedBelow, level: 0);
            _whispers = Player.Play("syn_whispers", level: 0);
            _tinnitus = Player.Play("syn_tinnitus", level: 0);
            _drone = Player.Play("syn_drone_sanity", level: 0);

            Ui.Sound = id => Player.Play(id);
            actions.Committed += OnCommitted;
            actions.Refused += _ => Player.Play("sfx_ui_error");
            actions.TonicUsed += OnTonic;
            actions.ClassActionUsed += o => { if (!o.Success) Player.Play("sfx_ui_error"); };
            session.MonsterHit += OnMonsterHit;
            session.PlayerHit += OnPlayerHit;
            session.EnemyAttacks.Impact += OnImpact;
            session.Rites.Struck += OnStruck;
            session.Player.Dodge.Started += OnDodge;
            On<OnEntityKilled>(OnKilled);
            On<OnItemDropped>(e => Player.Play(DropSound(e.Item), e.Position.ToUnity()));
            On<OnItemPickedUp>(_ => Player.Play("sfx_player_pickup_generic"));
            On<OnLevelUp>(_ => Player.Play("sfx_player_levelup"));
            On<OnSanityThresholdChanged>(OnThreshold);
            On<OnBreakdownStarted>(_ => Player.Play("sfx_sanity_breakdown"));
            On<OnBreakdownEnded>(_ => Player.Play("sfx_sanity_recover"));
            On<OnQuestUpdated>(e => Player.Play(e.NewState == QuestState.Complete ? "sfx_ui_quest_complete" : "sfx_ui_quest_update"));
            On<OnAilmentApplied>(OnAilment);
        }

        /// <summary>Plays the sounds.</summary>
        public SoundPlayer Player { get; }
        /// <summary>Chooses the music.</summary>
        public MusicDirector Music { get; }
        /// <summary>How dangerous it is.</summary>
        public ThreatMeter Threat { get; }

        private void On<T>(Action<T> handler) where T : IGameEvent => _subscriptions.Add(_session.Bus.Subscribe(handler));

        // ------------------------------------------------------------------ what happens

        /// <summary>The player used a thing (GameBootstrap.Use).</summary>
        public void Used(InteractKind kind)
        {
            switch (kind)
            {
                case InteractKind.Chest: case InteractKind.Stash: Player.Play("sfx_chest_open_wood"); break;
                case InteractKind.Lore: Player.Play("sfx_lore_pickup"); break;
                case InteractKind.Waypoint: Player.Play("sfx_waypoint_activate"); break;
                case InteractKind.Haven: Player.Play("sfx_safehaven_enter"); break;
                case InteractKind.Exit: Player.Play("sfx_door_iron"); break;
                case InteractKind.Stairs: Player.Play("sfx_zone_transition"); break;
                case InteractKind.Brazier: Player.Play("sfx_brazier_light"); break;
                case InteractKind.Artifact: break; // the Awakening has its own sounds
                default: Player.Play("sfx_player_interact"); break;
            }
        }

        /// <summary>The player arrived with a waystone.</summary>
        public void Travelled() => Player.Play("sfx_waypoint_travel");

        /// <summary>The artifact was touched; and the building is whole again.</summary>
        public void Awakening(bool done)
        {
            Player.Play(done ? "sfx_sanity_recover" : "sfx_crane_star_notices");
            Player.Play(done ? "mus_discovery" : "sfx_crane_gaze_charge");
        }

        /// <summary>A thing of the level was hit (ZoneRuntime.Broke).</summary>
        public void Broke(Breakage what, Vector3 at) =>
            Player.Play(what == Breakage.Crate ? "sfx_crate_break" : what == Breakage.CrackHit ? "sfx_rats_crack_scratch_loop" : "sfx_rats_crack_destroyed", at);

        /// <summary>What lies on the ground; unique things hum.</summary>
        public IReadOnlyList<Items.LootView> Loot { get; set; }

        private void OnCommitted(SkillActivation a)
        {
            if (!_riteSounds.TryGetValue(a.RiteId, out RiteSoundsDef r)) return;
            Player.Play(r.Cast, _body.position);
            if (!a.IsChannel || r.Loop == null) return;
            Player.Stop(_channel);
            _channel = Player.Play(r.Loop, follow: _body);
        }

        private void OnTonic(int slot, TonicUseResult result)
        {
            if (result != TonicUseResult.Ok) { Player.Play("sfx_tonic_empty"); return; }
            string tonic = _session.Player.Tonics.Slots[slot].Tonic?.Id ?? "";
            Player.Play(tonic.Contains("will") ? "sfx_tonic_drink_will" : tonic.Contains("sanity") ? "sfx_tonic_drink_sanity" : "sfx_tonic_drink_life");
        }

        private void OnDodge() => Player.Play("sfx_player_dodge_roll", _body.position);

        private void OnMonsterHit(MonsterHitInfo h)
        {
            if (h.Result.Ignored || h.Result.HitDamage.Total <= 0) return;
            Vector3 at = h.Target.Position.ToUnity();
            if (h.Template.RiteId != null && _riteSounds.TryGetValue(h.Template.RiteId, out RiteSoundsDef r)) Player.Play(r.Impact, at);
            Layer(h.Result.HitDamage, at);
            if (!h.Result.Killed && _enemySounds.TryGetValue(h.Target.Profile.Enemy.Id, out EnemySoundsDef e)) Player.Play(e.Hurt, at);
        }

        // An area that strikes the ground is heard even when it hits nobody.
        private void OnStruck(RiteArea area)
        {
            if (_riteSounds.TryGetValue(area.RiteId, out RiteSoundsDef r)) Player.Play(r.Impact, area.Position.ToUnity());
        }

        // The element of a hit, over the blow itself.
        private void Layer(DamageByType d, Vector3 at)
        {
            double most = d.Total * 0.35;
            string layer = null;
            if (d.Fire > most) { layer = "sfx_layer_fire"; most = d.Fire; }
            if (d.Cold > most) { layer = "sfx_layer_cold"; most = d.Cold; }
            if (d.Lightning > most) { layer = "sfx_layer_lightning"; most = d.Lightning; }
            if (d.Eldritch > most) layer = "sfx_layer_eldritch";
            Player.Play(layer, at);
        }

        private void OnPlayerHit(AttackRequest request, DamageResult result)
        {
            if (result.Damage.Total <= 0) return;
            double share = result.LifeLost / Math.Max(1, _session.Player.Life.Max);
            Threat.Hurt(share);
            _lastHitEldritch = result.Damage.Eldritch > result.Damage.Total * 0.5;
            Player.Play(_lastHitEldritch ? "sfx_player_hit_eldritch" : share > HeavyShare ? "sfx_player_hit_heavy" : "sfx_player_hit_light", _body.position);
        }

        private void OnImpact(AttackRequest request)
        {
            if (request.Attack != null && _attackSounds.TryGetValue(request.Attack.Id, out EnemySoundsAttack a)) Player.Play(a.Impact, request.Area.Origin.ToUnity());
        }

        private void OnKilled(OnEntityKilled e)
        {
            if (!(e.Victim is Monster m)) return;
            if (e.IsHallucination) Player.Play("sfx_sanity_phantom_vanish", m.Position.ToUnity());
            else if (e.EnemyId != null && _enemySounds.TryGetValue(e.EnemyId, out EnemySoundsDef s)) Player.Play(s.Death, m.Position.ToUnity());
            if (e.Rarity == MonsterRarity.Boss && !e.IsHallucination) _fightWon = true;
        }

        private static string DropSound(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.Rite: case ItemKind.Glyph: return "sfx_loot_drop_rite";
                case ItemKind.Reagent: return "sfx_loot_drop_reagent";
                case ItemKind.Equipment: return item.UniqueId != null ? "sfx_loot_drop_unique" : item.Rarity == "rare" ? "sfx_loot_drop_rare" : item.Rarity == "magic" ? "sfx_loot_drop_magic" : "sfx_loot_drop_common";
                case ItemKind.Tonic: return "sfx_loot_drop_common";
                default: return "sfx_loot_drop_quest";
            }
        }

        private void OnThreshold(OnSanityThresholdChanged e)
        {
            bool worse = e.Current > e.Previous;
            Player.Play(!worse ? "sfx_sanity_up" : e.Current == SanityState.Unsettled ? "sfx_sanity_unsettled" : e.Current == SanityState.Fractured ? "sfx_sanity_fractured" : e.Current == SanityState.Mad ? "sfx_sanity_mad" : null);
        }

        private void OnAilment(OnAilmentApplied e) =>
            Player.Play("sfx_ailment_" + e.Ailment.ToString().ToLowerInvariant() + "_apply", e.Target is CombatActor a ? a.Position.ToUnity() : _body.position);

        // ------------------------------------------------------------------ every frame

        /// <summary>After everything else moved. <paramref name="paused"/>: a menu stops the world, but music and UI go on.</summary>
        public void Tick(float dt, bool paused, ZoneRuntime zone)
        {
            Player.Mix.Paused = paused;
            Player.Mix.Breakdown = _session.Player.SanitySystem.InBreakdown;
            Player.Ear = _body.position;
            _ear.position = _body.position + Vector3.up * EarHeight;
            if (!paused)
            {
                Steps(zone);
                if (!_session.Skills.IsChanneling && _channel != null) { Player.Stop(_channel); _channel = null; }
                Reload();
                Monsters(dt);
                LifeAndDeath(dt);
                Mind(dt);
                Surroundings(dt, zone);
            }
            PlayMusic(dt);
            Music.Tick(dt);
            Player.Tick(dt);
        }

        private bool InHaven => _session.Player.SanitySystem.Environment.InSafeHaven;

        private void Steps(ZoneRuntime zone)
        {
            Vector3 moved = _body.position - _lastAt;
            _lastAt = _body.position;
            if (_session.Player.Dodge.IsRolling || moved.sqrMagnitude > 4) return; // rolled, or carried off
            _walked += moved.magnitude;
            if (_walked < PlayerStride) return;
            _walked = 0;
            Player.Play(_session.InArenaWater || _session.InTide ? "sfx_player_footstep_water" : zone != null && zone.Submap > 0 ? _zone.StepBelow ?? _zone.Step : _zone.Step, _body.position);
        }

        private void Reload()
        {
            bool now = _session.Skills.Chambers != null && _session.Skills.Chambers.IsReloading;
            if (now && !_wasReloading) Player.Play("sfx_reload", _body.position);
            _wasReloading = now;
            // Rounds that come back during a roll: the Gunfighter's reload on the move.
            int rounds = _session.Skills.Chambers?.Rounds ?? 0;
            if (rounds > _rounds && _session.Player.Dodge.IsRolling) Player.Play("sfx_reload_perfect", _body.position);
            _rounds = rounds;
        }

        private void Monsters(float dt)
        {
            double hunters = 0;
            foreach (AiEvent e in _session.Director.Events)
                if (e.Kind == AiEventKind.Alerted && e.Agent != null && _enemySounds.TryGetValue(e.Agent.Profile.Enemy.Id, out EnemySoundsDef s)) Player.Play(s.Alert, e.Agent.Position.ToUnity());
                else if (e.Kind == AiEventKind.Spawned && e.Target != null && e.Target.Profile.Enemy.Tier == "unseen") Player.Play("sfx_sanity_unseen_appear", e.Target.Position.ToUnity());
                else if (e.Kind == AiEventKind.SanityLoss) Player.Play("sfx_sanity_drain_tick");
                else if (e.Kind == AiEventKind.Cue && e.Id == "awaken" && e.Agent != null) Player.Play("sfx_exhibit_wake", e.Agent.Position.ToUnity());
            foreach (AiAgent a in _session.Director.Agents)
            {
                if (!a.Monster.IsAlive || a.IsDespawned) { _tracked.Remove(a); continue; }
                double far = a.DistToPlayer;
                if (a.Engaged && far <= _cfg.Music.Threat.RadiusM) hunters += Threat.Weight(a.Monster.Rarity);
                if (far > 40) continue;
                if (!_tracked.TryGetValue(a, out Tracked t))
                {
                    _enemySounds.TryGetValue(a.Profile.Enemy.Id, out EnemySoundsDef sounds);
                    _tracked[a] = t = new Tracked { Sounds = sounds, At = a.Position, IdleIn = Player.Random(1, 12) };
                }
                if (a.AttackKey != t.Attack)
                {
                    t.Attack = a.AttackKey;
                    if (a.IsAttacking && _attackSounds.TryGetValue(a.CurrentAttack.Def.Id, out EnemySoundsAttack w)) Player.Play(w.Windup, a.Position.ToUnity());
                }
                if (t.Sounds == null) continue;
                t.Walked += (float)Math.Min(1, AiMath.Dist(t.At, a.Position));
                t.At = a.Position;
                if (t.Walked > EnemyStride)
                {
                    t.Walked = 0;
                    if (far < StepRange) Player.Play(t.Sounds.Step, a.Position.ToUnity());
                }
                if ((t.IdleIn -= dt) > 0) continue;
                t.IdleIn = Player.Random(6, 16);
                if (far < IdleRange && a.Visible && !a.IsDisguised) Player.Play(t.Sounds.Idle, a.Position.ToUnity());
            }
            Threat.Tick(hunters, dt);
        }

        private void LifeAndDeath(float dt)
        {
            CombatActor me = _session.Player;
            if (_wasAlive && !me.IsAlive)
            {
                Player.Play(_lastHitEldritch ? "sfx_player_death_eldritch" : "sfx_player_death_physical");
                Player.Play(_cfg.Music.Death);
                Threat.Reset();
            }
            else if (!_wasAlive && me.IsAlive) Player.Play("sfx_player_respawn");
            _wasAlive = me.IsAlive;
            if (!me.IsAlive || me.Life.Current > me.Life.Max * _cfg.LowLife.BelowPct / 100) { _lowLifeIn = 0; return; }
            if ((_lowLifeIn -= dt) > 0) return;
            _lowLifeIn = (float)_cfg.LowLife.EveryS;
            Player.Play("sfx_player_low_life");
        }

        private void Mind(float dt)
        {
            SanityMixRow r = SanityHearing.At(_cfg.Sanity, InHaven ? 100 : _session.Player.SanitySystem.Value);
            _whispers?.FadeInto((float)Loudness.Gain(r.WhispersDb), FadeSanity);
            _tinnitus?.FadeInto((float)Loudness.Gain(r.TinnitusDb), FadeSanity);
            _drone?.FadeInto((float)Loudness.Gain(r.DroneDb), FadeSanity);
            float cut = (float)(Player.Mix.Breakdown ? _cfg.Mix.BreakdownLowpassHz : r.LowpassHz);
            _muffle.cutoffFrequency = Mathf.Lerp(_muffle.cutoffFrequency, cut, 1 - Mathf.Exp(-4 * dt));
            _muffle.enabled = _muffle.cutoffFrequency < 20000;
            if (r.HeartDb > Loudness.SilentDb && (_beatIn -= dt) <= 0)
            {
                _beatIn = 60 / (float)r.HeartBpm;
                Player.Play("syn_heartbeat", db: r.HeartDb);
            }
            if (r.BurstEveryS == null || (_burstIn -= dt) > 0) return;
            _burstIn = Player.Random(r.BurstEveryS.Min, r.BurstEveryS.Max);
            Player.Play("sfx_sanity_whisper_burst", _body.position - _ear.forward * Player.Random(1, 5) + _ear.right * Player.Random(-5, 5), r.BurstDb); // from behind
        }

        private void Surroundings(float dt, ZoneRuntime zone)
        {
            bool below = _bedBelow != null && zone != null && zone.Submap > 0;
            float level = Threat.InCombat ? (float)Loudness.Gain(_cfg.Mix.CombatAmbienceDb) : 1;
            _bed?.FadeInto(below ? 0 : level, FadeAmbience);
            _bedBelow?.FadeInto(below ? level : 0, FadeAmbience);
            if ((_oneShotIn -= dt) <= 0)
            {
                _oneShotIn = Player.Random(_zone.EveryS.Min, _zone.EveryS.Max);
                if (_zone.OneShots.Count > 0)
                    Player.Play(_zone.OneShots[Mathf.Min(_zone.OneShots.Count - 1, (int)Player.Random(0, _zone.OneShots.Count))],
                        _body.position + Quaternion.Euler(0, Player.Random(0, 360), 0) * Vector3.forward * Player.Random(15, 40));
            }
            if (InHaven && !_wasHaven && !_hub) Player.Play("sfx_safehaven_enter");
            _wasHaven = InHaven;
            foreach (Transform t in _emitters.Keys) if (t == null) _silent.Add(t); // picked up or used
            foreach (Transform t in _silent) { if (_emitters[t] != null) Player.Stop(_emitters[t]); _emitters.Remove(t); }
            _silent.Clear();
            if (Loot != null) foreach (Items.LootView l in Loot) if (l != null && !l.Taken && l.Item.UniqueId != null) Hum(l.transform, "sfx_loot_beam_unique");
            if (zone == null) return;
            foreach (Interactable i in zone.Interactables)
            {
                if (i == null) continue;
                Hum(i.transform, i.Kind == InteractKind.Haven && _session.World.IsHavenLit(i.Id) ? "sfx_env_lamp" : i.Kind == InteractKind.Brazier && i.Idle ? "sfx_env_flames" : null);
            }
            if ((_scratchIn -= dt) > 0) return;
            _scratchIn = Player.Random(1.5, 4);
            foreach ((Transform at, AiPack pack) in zone.Cracks)
                if (pack.InCrack > 0 && (at.position - _body.position).sqrMagnitude < EmitterRange * EmitterRange) Player.Play("sfx_rats_crack_scratch_loop", at.position);
        }

        // Starts or stops the loop of a thing by its distance.
        private void Hum(Transform of, string id)
        {
            bool near = id != null && (of.position - _body.position).sqrMagnitude < EmitterRange * EmitterRange;
            bool on = _emitters.TryGetValue(of, out SoundPlayer.Voice v) && v != null;
            if (near && !on) _emitters[of] = Player.Play(id, follow: of);
            else if (!near && on) { Player.Stop(v); _emitters.Remove(of); }
        }

        private void PlayMusic(float dt)
        {
            if (_fightWon) { _fightWon = false; Player.Play(_cfg.Music.Victory); Threat.Reset(); }
            if (!_session.Player.IsAlive) { Music.Silence(); return; }
            AiAgent boss = _session.Boss;
            if (boss != null)
            {
                int phase = ((EncounterBehaviour)boss.Behaviour).Encounter.PhaseIndex + 1;
                SoundsMusicPhase row = _cfg.Music.Phases.Find(p => p.Enemy == boss.Profile.Enemy.Id && p.Phase == phase);
                if (row != null) Music.Some(_cfg.Music.Phases.FindLast(p => p.Enemy == row.Enemy).Layers, row.Layers);
                else Music.Layered(_cfg.Music.Boss, Math.Max(_cfg.Music.LayerAt[0], 1 - boss.LifeFraction));
            }
            else if (Threat.InCombat) Music.Layered(_cfg.Music.Combat, Math.Max(_cfg.Music.LayerAt[0], Threat.Intensity));
            else if (_hub) Music.Steady(_zone.Explore);
            else if (InHaven) Music.Steady(_haven);
            else Music.Explore(_zone.Explore, dt);
        }

        /// <summary>Stops listening.</summary>
        public void Dispose()
        {
            Ui.Sound = null;
            _session.MonsterHit -= OnMonsterHit;
            _session.PlayerHit -= OnPlayerHit;
            _session.EnemyAttacks.Impact -= OnImpact;
            _session.Rites.Struck -= OnStruck;
            _session.Player.Dodge.Started -= OnDodge;
            foreach (IDisposable s in _subscriptions) s.Dispose();
        }
    }
}

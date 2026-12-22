using System;
using System.Collections.Generic;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>What the class action key did.</summary>
    public sealed class ClassActionOutcome
    {
        /// <summary>Signature id (<c>marginalia</c>, <c>chambers</c>, <c>fervour</c>) or null when the class has none wired.</summary>
        public string Signature;
        /// <summary>True when something happened.</summary>
        public bool Success;
        /// <summary>Annotate result (Scholar).</summary>
        public AnnotateResult Annotate;
        /// <summary>Sanity paid (Annotate).</summary>
        public double SanitySpent;
        /// <summary>Testify outcome (Zealot), or null.</summary>
        public TestifyResult Testify;
        /// <summary>A reload started (Gunfighter / any firearm user).</summary>
        public bool ReloadStarted;
    }

    /// <summary>
    /// Default <see cref="ISkillRuntime"/> for one user (the player; enemies may use it without Glyphs/Insight).
    /// Reads the user's pools and stat sheet, the sanity state (from an <see cref="ISanitySystem"/> when set, else
    /// from <see cref="SanityRules"/> and <see cref="IEntity.Sanity"/>), and the main-hand <see cref="WeaponProfile"/>.
    /// </summary>
    public sealed class SkillRuntime : ISkillRuntime
    {
        private readonly GameDatabase _db;
        private readonly SanityRules _sanityRules;
        private readonly IEntity _user;
        private readonly SkillResolver _resolver;
        private readonly double[] _cooldowns = new double[RitePanel.SlotCount];
        private readonly int[] _comboNext = new int[RitePanel.SlotCount];
        private readonly double[] _comboTimer = new double[RitePanel.SlotCount];
        private readonly CacheEntry[] _cache = new CacheEntry[RitePanel.SlotCount];
        private readonly List<SkillActivation> _events = new List<SkillActivation>();
        private readonly List<PendingEcho> _echoes = new List<PendingEcho>();
        private WeaponProfile _mainHand;
        private ChannelState _channel;

        private struct CacheEntry
        {
            public SkillInstance Instance;
            public int PanelVersion, StatsVersion, ConditionVersion, Insight, Combo;
        }

        private sealed class PendingEcho
        {
            public double Remaining;
            public SkillActivation Activation;
        }

        private sealed class ChannelState
        {
            public int Slot;
            public double Elapsed;
            public double NextTickAt;
            public int TickIndex;
            public double WindupS;
            public Position3 Aim;
        }

        /// <summary>Creates a runtime for a user and its panel.</summary>
        public SkillRuntime(GameDatabase db, RitePanel panel, IEntity user, SanityRules sanityRules)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            Panel = panel ?? throw new ArgumentNullException(nameof(panel));
            _user = user ?? throw new ArgumentNullException(nameof(user));
            _sanityRules = sanityRules ?? throw new ArgumentNullException(nameof(sanityRules));
            if (Panel.OwnerStats == null) Panel.OwnerStats = user.Stats;
            _resolver = new SkillResolver(db);
            HitBuilder = new SkillHitBuilder();
        }

        /// <summary>
        /// Creates a runtime with the class mechanics for <see cref="RitePanel.ClassId"/> wired: Marginalia
        /// (Scholar), Fervour (Zealot) and firearm Chambers (every class; Inscribed Rounds and dodge-reload for the
        /// Gunfighter only, D60).
        /// </summary>
        public static SkillRuntime CreateForClass(GameDatabase db, RitePanel panel, IEntity user, SanityRules sanityRules)
        {
            var rt = new SkillRuntime(db, panel, user, sanityRules);
            rt.Chambers = FirearmChambers.FromDatabase(db, user.Stats, panel.ClassId);
            if (panel.ClassId == "occult_scholar") rt.Marginalia = Marginalia.FromDatabase(db, user.Stats);
            if (panel.ClassId == "zealot") rt.Fervour = Fervour.FromDatabase(db, user.Stats);
            return rt;
        }

        /// <inheritdoc/>
        public RitePanel Panel { get; }

        /// <summary>Hit builder used for templates this runtime produces (shared settings).</summary>
        public SkillHitBuilder HitBuilder { get; }

        /// <summary>Sanity system; when null, sanity is read from and paid to <see cref="IEntity.Sanity"/> directly.</summary>
        public ISanitySystem Sanity { get; set; }

        /// <summary>False while frozen, stunned, staggered or dead (set by the combat/ailment layer).</summary>
        public bool CanAct { get; set; } = true;

        /// <summary>Marginalia (Scholar), or null.</summary>
        public Marginalia Marginalia { get; set; }

        /// <summary>Fervour (Zealot), or null.</summary>
        public Fervour Fervour { get; set; }

        /// <summary>Firearm chambers, or null (then firearm Rites ignore rounds).</summary>
        public FirearmChambers Chambers { get; set; }

        /// <summary>Main-hand weapon (null = unarmed). Setting it re-equips the chambers.</summary>
        public WeaponProfile MainHand
        {
            get => _mainHand;
            set { _mainHand = value; Chambers?.Equip(value); }
        }

        /// <inheritdoc/>
        public bool IsChanneling => _channel != null;

        /// <summary>Slot being channelled, or -1.</summary>
        public int ChannelSlot => _channel?.Slot ?? -1;

        /// <summary>Current sanity state.</summary>
        public SanityState SanityState => Sanity != null ? Sanity.State : _user.Sanity != null ? _sanityRules.StateFor(_user.Sanity.Current) : SanityState.Lucid;

        /// <summary>Current insight level from the sanity state (0 in Breakdown/Shattered).</summary>
        public int StateInsightLevel => Sanity != null ? Sanity.InsightLevel : _sanityRules.InsightLevel(SanityState);

        private double CurrentSanity => _user.Sanity?.Current ?? 0;

        // ------------------------------------------------------------------ queries

        /// <inheritdoc/>
        public double CooldownRemaining(int slot) => slot >= 0 && slot < RitePanel.SlotCount ? _cooldowns[slot] : 0;

        /// <inheritdoc/>
        public SkillInstance Resolve(int slot) => ResolveSlot(slot, NextComboStep(slot));

        private SkillInstance ResolveSlot(int slot, int comboStep)
        {
            RiteDef rite = Panel.RiteAt(slot);
            if (rite == null) return null;
            int insight = StateInsightLevel;
            int cv = _user.Stats.Conditions?.Version ?? 0;
            CacheEntry c = _cache[slot];
            if (c.Instance != null && c.Instance.Rite == rite && c.PanelVersion == Panel.Version && c.StatsVersion == _user.Stats.Version
                && c.ConditionVersion == cv && c.Insight == insight && c.Combo == comboStep)
                return c.Instance;
            var input = new SkillResolveInput
            {
                Rite = rite, Level = Panel.RiteLevel, Glyphs = Panel.ActiveGlyphs(slot), StateInsightLevel = insight,
                Stats = _user.Stats, ComboStep = comboStep,
            };
            SkillInstance inst = _resolver.Resolve(input);
            _cache[slot] = new CacheEntry { Instance = inst, PanelVersion = Panel.Version, StatsVersion = _user.Stats.Version, ConditionVersion = cv, Insight = insight, Combo = comboStep };
            return inst;
        }

        private int NextComboStep(int slot)
        {
            RiteDef rite = Panel.RiteAt(slot);
            if (rite == null || rite.Use.Combo == null || rite.Use.Combo.Count == 0) return 0;
            return _comboTimer[slot] > 0 && _comboNext[slot] > 0 ? _comboNext[slot] : 1;
        }

        // ------------------------------------------------------------------ activation

        /// <inheritdoc/>
        public SkillActivation TryActivate(int slot, Position3 aim)
        {
            RiteDef rite = Panel.RiteAt(slot);
            if (rite == null) return SkillActivation.Fail(SkillUseResult.NoRite, slot, null);
            if (!CanAct || SanityState == SanityState.Breakdown || (_user.Life != null && _user.Life.IsEmpty))
                return SkillActivation.Fail(SkillUseResult.CannotAct, slot, rite.Id);
            if (_channel != null)
            {
                if (_channel.Slot == slot) return SkillActivation.Fail(SkillUseResult.CannotAct, slot, rite.Id);
                StopChannel();
            }
            if (_cooldowns[slot] > 0) return SkillActivation.Fail(SkillUseResult.OnCooldown, slot, rite.Id);
            if (!WeaponProfile.Satisfies(_mainHand, rite.Use.RequiresWeapon)) return SkillActivation.Fail(SkillUseResult.WeaponRequirement, slot, rite.Id);

            int combo = NextComboStep(slot);
            SkillInstance inst = ResolveSlot(slot, combo);
            ResolvedBehaviour channel = FindType(inst, BehaviourType.Channel);
            bool firearm = rite.Use.RequiresWeapon == "firearm" && Chambers != null;
            int roundsNeeded = channel != null ? Math.Max(0, inst.RoundsPerTick) : inst.RoundsPerUse;

            if (firearm && roundsNeeded > 0 && !Chambers.CanFire(roundsNeeded))
            {
                Chambers.TryFire(roundsNeeded); // starts the auto-reload when empty
                return SkillActivation.Fail(SkillUseResult.Reloading, slot, rite.Id);
            }
            double will = channel != null ? inst.WillCostPerSecond * Math.Max(channel.TickS, 0.0) : inst.WillCost;
            if (_user.Will != null && will > 0 && _user.Will.Current < will) return SkillActivation.Fail(SkillUseResult.NotEnoughWill, slot, rite.Id);

            bool predictInscribed = firearm && channel == null && Chambers.IsGunfighter && Chambers.ActiveInscription != null && Chambers.Rounds <= Chambers.InscribedCount;
            double sanity = inst.SanityCost + (predictInscribed ? Chambers.Inscription(Chambers.ActiveInscription).SanityCostPerShot : 0);
            if (sanity > 0 && CurrentSanity <= sanity) return SkillActivation.Fail(SkillUseResult.NotEnoughSanity, slot, rite.Id);

            // ---- commit
            ShotInfo shot = firearm && channel == null && roundsNeeded > 0 ? Chambers.TryFire(roundsNeeded) : null;
            double willPaid = 0;
            if (channel == null && will > 0 && _user.Will != null) { _user.Will.Add(-will); willPaid = will; }
            double sanityPaid = inst.SanityCost + (shot?.SanityCost ?? 0);
            if (sanityPaid > 0) PaySanity(sanityPaid);
            _cooldowns[slot] = inst.CooldownS;
            if (combo > 0)
            {
                _comboNext[slot] = combo >= rite.Use.Combo.Count ? 1 : combo + 1;
                _comboTimer[slot] = inst.UseTimeS + (rite.Use.ComboResetS ?? 1.2);
            }

            Position3 origin = _user.Position;
            SkillActivation a = Build(slot, inst, origin, ClampAim(inst, origin, aim), shot, 1.0);
            a.WillSpent = willPaid;
            a.SanitySpent = sanityPaid;
            a.Shot = shot;

            if (channel != null)
            {
                a.IsChannel = true;
                a.MoveSpeedMultiplier = (rite.Use.ChannelMoveSpeedPct ?? _db.Constants.Movement.ChannelMoveSpeedMult * 100) / 100.0;
                double windup = channel.Def.WindupS ?? 0;
                _channel = new ChannelState { Slot = slot, WindupS = windup, NextTickAt = windup, Aim = a.Target };
            }

            if (Marginalia != null && inst.Tags.Satisfies(SkillTags.Spell))
            {
                SyncClassState();
                if (Marginalia.TryConsumeEcho(out double echoPct, out double delay))
                {
                    SkillActivation echo = Build(slot, inst, origin, a.Target, null, echoPct / 100.0);
                    echo.IsEcho = true;
                    _echoes.Add(new PendingEcho { Remaining = delay, Activation = echo });
                }
                Marginalia.OnSpellCast();
            }
            return a;
        }

        /// <summary>Pushes the current sanity state into state-dependent class mechanics (Marginalia cap).</summary>
        public void SyncClassState()
        {
            if (Marginalia != null && Marginalia.State != SanityState) Marginalia.SetSanityState(SanityState);
        }

        /// <summary>Turns the running channel toward a new aim point (the cursor).</summary>
        public void AimChannel(Position3 aim)
        {
            if (_channel != null) _channel.Aim = aim;
        }

        /// <inheritdoc/>
        public void StopChannel() => _channel = null;

        /// <inheritdoc/>
        public void NotifyKill(int slot)
        {
            SkillInstance inst = slot >= 0 && slot < RitePanel.SlotCount ? _cache[slot].Instance : null;
            if (inst != null && inst.HasOp("on_kill_reset_cooldown")) _cooldowns[slot] = 0;
        }

        /// <summary>
        /// Class action key (T, D10): Annotate (Scholar), Testify (Zealot), otherwise a manual reload when a firearm
        /// is equipped. Annotate's sanity cost is paid here; Testify's sanity restore is returned for the caller.
        /// </summary>
        public ClassActionOutcome TryClassAction()
        {
            var o = new ClassActionOutcome();
            if (Marginalia != null)
            {
                o.Signature = "marginalia";
                SyncClassState();
                o.Annotate = Marginalia.TryAnnotate(CurrentSanity, out double cost);
                o.Success = o.Annotate == AnnotateResult.Ok;
                if (o.Success && cost > 0) { PaySanity(cost); o.SanitySpent = cost; }
                return o;
            }
            if (Fervour != null)
            {
                o.Signature = "fervour";
                o.Testify = Fervour.TryTestify();
                o.Success = o.Testify != null;
                return o;
            }
            if (Chambers != null)
            {
                o.Signature = "chambers";
                o.ReloadStarted = Chambers.StartReload();
                o.Success = o.ReloadStarted;
            }
            return o;
        }

        // ------------------------------------------------------------------ tick

        /// <inheritdoc/>
        public IReadOnlyList<SkillActivation> Tick(double dt)
        {
            _events.Clear();
            if (dt < 0) dt = 0;
            for (int i = 0; i < RitePanel.SlotCount; i++)
            {
                if (_cooldowns[i] > 0) { _cooldowns[i] -= dt; if (_cooldowns[i] < 1e-9) _cooldowns[i] = 0; }
                if (_comboTimer[i] > 0) { _comboTimer[i] -= dt; if (_comboTimer[i] <= 0) { _comboTimer[i] = 0; _comboNext[i] = 1; } }
            }
            SyncClassState();
            Marginalia?.Tick(dt);
            Fervour?.Tick(dt);
            Chambers?.Tick(dt);

            for (int i = _echoes.Count - 1; i >= 0; i--)
            {
                _echoes[i].Remaining -= dt;
                if (_echoes[i].Remaining <= 0) { _events.Add(_echoes[i].Activation); _echoes.RemoveAt(i); }
            }
            if (_channel != null) TickChannel(dt);
            return _events;
        }

        private void TickChannel(double dt)
        {
            ChannelState ch = _channel;
            ch.Elapsed += dt;
            while (_channel != null && ch.Elapsed >= ch.NextTickAt)
            {
                if (!CanAct || SanityState == SanityState.Breakdown || Panel.RiteAt(ch.Slot) == null) { StopChannel(); return; }
                SkillInstance inst = ResolveSlot(ch.Slot, 0);
                ResolvedBehaviour channel = FindType(inst, BehaviourType.Channel);
                if (channel == null) { StopChannel(); return; }
                double tick = channel.TickS > 0 ? channel.TickS : 0.25;
                double will = inst.WillCostPerSecond * tick;
                double sanity = inst.SanityCostPerSecond * tick;
                if (_user.Will != null && will > 0 && _user.Will.Current < will) { StopChannel(); return; }
                if (sanity > 0 && CurrentSanity <= sanity) { StopChannel(); return; }
                ShotInfo shot = null;
                if (inst.RoundsPerTick > 0 && Chambers != null && inst.Rite.Use.RequiresWeapon == "firearm")
                {
                    shot = Chambers.TryFire(inst.RoundsPerTick);
                    if (shot == null) { StopChannel(); return; }
                }
                if (will > 0 && _user.Will != null) _user.Will.Add(-will);
                double paidSanity = sanity + (shot?.SanityCost ?? 0);
                if (paidSanity > 0) PaySanity(paidSanity);

                ch.TickIndex++;
                SkillActivation a = NewActivation(ch.Slot, inst, _user.Position, ch.Aim);
                a.IsChannelTick = true;
                a.ChannelTickIndex = ch.TickIndex;
                a.WillSpent = will;
                a.SanitySpent = paidSanity;
                a.Shot = shot;
                a.MoveSpeedMultiplier = (inst.Rite.Use.ChannelMoveSpeedPct ?? 50) / 100.0;

                ResolvedBehaviour child = inst.Behaviour(channel.Def.Child);
                if (child != null)
                {
                    ResolvedBehaviour b = child.Clone();
                    double channelTime = ch.Elapsed - ch.WindupS;
                    if (b.Def.SpreadRampToDeg.HasValue && (b.Def.SpreadRampS ?? 0) > 0)
                        b.SpreadDeg += (b.Def.SpreadRampToDeg.Value - b.SpreadDeg) * Math.Min(1.0, Math.Max(0, channelTime) / b.Def.SpreadRampS.Value);
                    string payloadId = b.PayloadId;
                    ActiveOp nth = inst.Op("every_nth");
                    if (nth != null && (int)nth.Param("n") > 0 && ch.TickIndex % (int)nth.Param("n") == 0) payloadId = nth.ParamText("payload");
                    ResolvedPayload p = inst.Payload(payloadId);
                    double more = 1.0;
                    ActiveOp ramp = inst.Op("channel_ramp");
                    if (ramp != null)
                        more *= 1 + Math.Min(ramp.Param("max_stacks"), Math.Floor(Math.Max(0, channelTime) + 1e-9)) * ramp.Param("more_damage_pct_per_s") / 100.0;
                    HitTemplate hit = p != null ? MakeHit(inst, b, p, shot, more) : null;
                    a.Spawns.Add(NewSpawn(inst, b, hit, null, SpawnTrigger.ChannelTick, null));
                }
                _events.Add(a);
                ch.NextTickAt += tick;
            }
        }

        // ------------------------------------------------------------------ building

        /// <summary>Animation clip of a resolved Rite: its combo step's, or the first one its presentation names.</summary>
        public static string ClipOf(SkillInstance inst)
        {
            if (inst.Combo != null) return inst.Combo.Anim;
            string anim = inst.Rite.Presentation.Anim;
            int comma = anim == null ? -1 : anim.IndexOf(',');
            return comma >= 0 ? anim.Substring(0, comma).Trim() : anim;
        }

        private SkillActivation NewActivation(int slot, SkillInstance inst, Position3 origin, Position3 target)
        {
            RiteDef rite = inst.Rite;
            bool insight = inst.ActiveInsightTier > 0;
            return new SkillActivation
            {
                Result = SkillUseResult.Ok, Slot = slot, RiteId = rite.Id, Skill = inst, Origin = origin, Target = target,
                UseTimeS = inst.UseTimeS, AnimSpeed = inst.AnimSpeed, AnimClip = ClipOf(inst),
                WeaponProp = rite.Use.WeaponProp ?? rite.Presentation.WeaponProp,
                CastVfxCue = rite.Id + ".cast" + (insight ? ".insight" : ""), CastSfxCue = rite.Id + ".cast" + (insight ? ".insight" : ""),
                InsightActive = insight, ComboStep = inst.ComboStep,
            };
        }

        private SkillActivation Build(int slot, SkillInstance inst, Position3 origin, Position3 target, ShotInfo shot, double more)
        {
            SkillActivation a = NewActivation(slot, inst, origin, target);
            RiteDef rite = inst.Rite;

            var channelChildren = new HashSet<string>(StringComparer.Ordinal);
            var landParent = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (ResolvedBehaviour b in inst.Behaviours)
            {
                if (b.Def.Child != null) channelChildren.Add(b.Def.Child);
                foreach (string land in b.Def.OnLand) landParent[land] = b.Id;
            }

            ResolvedBehaviour main = null;
            foreach (ResolvedBehaviour b in inst.Behaviours)
            {
                if (b.Type == BehaviourType.Channel || channelChildren.Contains(b.Id)) continue;
                ResolvedPayload p = inst.Payload(b.PayloadId);
                if (main == null && p != null) main = b;
                SpawnTrigger trig = landParent.TryGetValue(b.Id, out string parent) ? SpawnTrigger.OnLand
                    : b.Def.Trigger == "on_buff_broken" ? SpawnTrigger.OnBuffBroken : SpawnTrigger.OnCast;

                if (b.Type == BehaviourType.Buff)
                {
                    ResolvedPayload buff = StatusPayload(inst, b.Def.Status);
                    if (buff != null)
                    {
                        StatusApplication s = buff.Status.Clone();
                        s.DurationS = b.DurationS;
                        a.SelfStatuses.Add(s);
                        a.SanityRestore += buff.SanityRestoreOnUse;
                        a.Spawns.Add(NewSpawn(inst, b, null, s, trig, parent));
                    }
                    continue;
                }
                HitTemplate hit = p != null && (Delivers(p)) ? MakeHit(inst, b, p, shot, more) : null;
                StatusApplication status = null;
                if (p?.Status != null && (b.Type == BehaviourType.Curse || hit == null || p.Status.TauntS > 0))
                {
                    status = p.Status.Clone();
                    if (b.Type == BehaviourType.Curse && b.DurationS > 0) status.DurationS = b.DurationS;
                    if (hit != null) hit.OnHitStatus = null;
                }
                SpawnRequest sp = NewSpawn(inst, b, hit, status, trig, parent);
                if (b.Type == BehaviourType.Summon) sp.MinionId = b.Def.Minion;
                a.Spawns.Add(sp);
            }

            // Insight / Glyph ops that add spawns or self statuses
            foreach (ActiveOp op in inst.Ops)
            {
                switch (op.Op)
                {
                    case "on_end_spawn":
                        if (main != null) a.Spawns.Add(SpawnFromPayload(inst, op.Ref, main, SpawnTrigger.OnEnd, 0, shot, more));
                        break;
                    case "on_end_spawn_delayed":
                        if (main != null) a.Spawns.Add(SpawnFromPayload(inst, op.ParamText("payload"), main, SpawnTrigger.OnEnd, op.Param("delay_s"), shot, more));
                        break;
                    case "combo_step_spawn":
                        if (main != null && inst.ComboStep == (int)op.Param("step"))
                            a.Spawns.Add(SpawnFromPayload(inst, op.ParamText("payload"), main, SpawnTrigger.OnEnd, 0, shot, more));
                        break;
                    case "on_trigger_spawn":
                        ResolvedBehaviour trap = FindType(inst, BehaviourType.Trap);
                        if (trap != null) a.Spawns.Add(SpawnFromPayload(inst, op.Ref, trap, SpawnTrigger.OnTrigger, 0, shot, more));
                        break;
                    case "add_payload":
                        if (main != null)
                        {
                            ResolvedBehaviour b = main.Clone();
                            b.Type = BehaviourType.Area;
                            b.PayloadId = op.Ref;
                            a.Spawns.Add(NewSpawn(inst, b, MakeHit(inst, b, inst.Payload(op.Ref), shot, more), null, SpawnTrigger.OnCast, null));
                        }
                        break;
                    case "extra_area_at":
                        ResolvedBehaviour area = FindType(inst, BehaviourType.Area);
                        if (area != null)
                        {
                            SpawnRequest sp = NewSpawn(inst, area, MakeHit(inst, area, inst.Payload(area.PayloadId), shot, more), null, SpawnTrigger.OnCast, null);
                            sp.Anchor = op.Ref;
                            a.Spawns.Add(sp);
                        }
                        break;
                    case "self_buff":
                    {
                        string id = rite.Id + ".insight_buff";
                        var s = new StatusApplication { StatusId = id, RiteId = rite.Id, DurationS = op.Param("duration_s") };
                        foreach (StatMod m in op.Mods) s.Mods.Add(StatModifier.FromData(m, id, inst.Level - 1));
                        a.SelfStatuses.Add(s);
                        break;
                    }
                }
            }

            if (shot != null && shot.Inscribed && Chambers != null && shot.InscriptionId != null)
            {
                ClassSignatureInscriptionLightPool pool = Chambers.Inscription(shot.InscriptionId)?.LightPool;
                if (pool != null)
                {
                    a.LightPoolRadiusM = pool.RadiusM;
                    a.LightPoolDurationS = pool.DurationS;
                }
            }
            return a;
        }

        private SpawnRequest NewSpawn(SkillInstance inst, ResolvedBehaviour b, HitTemplate hit, StatusApplication status, SpawnTrigger trigger, string parent)
        {
            string cue = inst.Rite.Id + "." + b.Id + (inst.ActiveInsightTier > 0 ? ".insight" : "");
            return new SpawnRequest
            {
                Type = b.Type, Behaviour = b, Hit = hit, Status = status, Trigger = trigger, ParentId = parent,
                DelayS = b.DelayS, Anchor = b.Anchor, VfxCue = cue, SfxCue = cue,
            };
        }

        private SpawnRequest SpawnFromPayload(SkillInstance inst, string payloadId, ResolvedBehaviour parent, SpawnTrigger trigger, double delay, ShotInfo shot, double more)
        {
            ResolvedPayload p = inst.Payload(payloadId) ?? throw new KeyNotFoundException(inst.Rite.Id + ": payload '" + payloadId + "' not found");
            RitePayload d = p.Def;
            ResolvedBehaviour b = parent.Clone();
            b.Id = parent.Id + "." + p.Id;
            b.PayloadId = p.Id;
            b.DelayS = d.DelayS ?? 0;
            if (d.GroundEffect != null)
            {
                b.Type = BehaviourType.GroundEffect;
                b.RadiusM = d.GroundEffect.RadiusM * inst.AreaFactor;
                b.DurationS = SkillResolver.ScaleDuration(d.GroundEffect.DurationS, inst.DurationPct, inst.DurationAddS);
            }
            else if (d.Projectiles.HasValue)
            {
                b.Type = BehaviourType.Projectile;
                b.Count = (int)d.Projectiles.Value;
                b.SpeedMps = d.SpeedMps ?? b.SpeedMps;
                b.RangeM = d.MaxRangeM ?? b.RangeM;
                b.SpreadDeg = 360;
                b.Pierce = 0;
            }
            else if (d.ArcDeg.HasValue)
            {
                b.Type = BehaviourType.MeleeArc;
                b.AngleDeg = d.ArcDeg.Value;
                b.RangeM = (d.RangeM ?? b.RangeM) + inst.Local.Get("range_add_m");
            }
            else if (d.Shape != null)
            {
                b.Type = BehaviourType.Area;
                b.Shape = d.Shape;
                b.LengthM = (d.LengthM ?? 0) * inst.AreaFactor;
                b.WidthM = (d.WidthM ?? 0) * inst.AreaFactor;
                b.AngleDeg = d.AngleDeg.HasValue ? Math.Min(180, d.AngleDeg.Value * inst.AreaFactor) : 0;
            }
            else if (d.Pull != null)
            {
                b.Type = BehaviourType.Area;
                b.Shape = "circle";
                b.RadiusM = d.Pull.RadiusM * inst.AreaFactor;
            }
            HitTemplate hit = Delivers(p) ? MakeHit(inst, b, p, shot, more) : null;
            SpawnRequest sp = NewSpawn(inst, b, hit, null, trigger, parent.Id);
            sp.DelayS = b.DelayS + delay;
            return sp;
        }

        /// <summary>
        /// Builds the hit template for one delivery of a payload by a behaviour: payload numbers, weapon snapshot,
        /// skill-local more multipliers by delivery type, crit policy (Dead Man's Hand), Inscribed round.
        /// </summary>
        public HitTemplate MakeHit(SkillInstance inst, ResolvedBehaviour b, ResolvedPayload p, ShotInfo shot, double extraMore)
        {
            if (p == null) return null;
            SkillLocalStats L = inst.Local;
            bool dot = p.DotPerSecond.Total > 0;
            bool summoned = p.Kind == PayloadKind.Minion || b.Type == BehaviourType.Summon || b.Type == BehaviourType.Totem || b.Type == BehaviourType.Trap;
            var t = new HitTemplate
            {
                RiteId = inst.Rite.Id, PayloadId = p.Id, Kind = p.Kind, Tags = inst.Tags,
                DamageMin = p.DamageMin, DamageMax = p.DamageMax, WeaponConversion = p.WeaponConversion,
                StaggerPct = p.StaggerPct, KnockbackM = p.KnockbackM, Knockup = p.Knockup, StunS = p.StunS,
                GuaranteedStaggerNonBoss = p.GuaranteedStaggerNonBoss, PullM = p.PullM, LifeOnHitPctOfMax = p.LifeOnHitPctOfMax,
                ImpactRadiusM = p.ImpactRadiusM, IsDot = dot, DotPerSecond = p.DotPerSecond,
                OnHitStatus = p.Status != null && p.Status.Hostile ? p.Status.Clone() : null,
                BaseCritChancePct = _db.Constants.Crit.DefaultSpellBaseCrit,
            };
            if (dot) t.Tags |= SkillTags.Dot;
            if (p.Kind == PayloadKind.Minion) t.Tags |= SkillTags.Minion;
            t.Conversions.AddRange(p.Conversions);
            t.GainAsExtra.AddRange(p.GainAsExtra);
            Array.Copy(p.AilmentChancePct, t.AilmentChancePct, 6);
            if (p.Kind == PayloadKind.Attack)
            {
                t.Weapon = _mainHand ?? WeaponProfile.Unarmed;
                t.DamageEffectiveness = p.WeaponDamagePct / 100.0 * inst.ComboWeaponDamageMult;
                t.BaseCritChancePct = t.Weapon.CritChancePct;
                if (inst.Combo != null)
                {
                    t.KnockbackM += inst.Combo.KnockbackM ?? 0;
                    t.HitStopAddS = inst.Combo.HitStopAddS ?? 0;
                    t.HitShake = inst.Combo.HitShake;
                }
            }

            double more = p.MoreMultiplier * extraMore * L.Multiplier("more_damage_pct");
            if (b.Type == BehaviourType.Area || b.Type == BehaviourType.GroundEffect || b.Type == BehaviourType.MeleeArc || b.Type == BehaviourType.Trap)
                more *= L.Multiplier("more_area_damage_pct");
            if (inst.Tags.Satisfies(SkillTags.Melee)) more *= L.Multiplier("more_melee_damage_pct");
            if (dot) more *= L.Multiplier("more_dot_damage_pct");
            if (summoned) more *= L.Multiplier("more_summoned_damage_pct");
            t.MoreMultiplier = more;

            // Dead Man's Hand: firearm hits crit only on the cylinder's last round; non-firearm hits never crit.
            if (_user.Stats.IsSet("keystone_dead_mans_hand"))
            {
                bool firearmHit = inst.Rite.Use.RequiresWeapon == "firearm" && shot != null;
                t.Crit = firearmHit && shot.LastRound ? CritPolicy.Always : CritPolicy.Never;
            }
            if (shot != null && shot.Inscribed && Chambers != null) Chambers.ApplyInscribed(t, shot);
            return t;
        }

        // ------------------------------------------------------------------ helpers

        private static bool Delivers(ResolvedPayload p)
        {
            if (p.DamageMax.Total > 0 || p.DotPerSecond.Total > 0 || p.WeaponDamagePct > 0) return true;
            foreach (double c in p.AilmentChancePct) if (c > 0) return true;
            return p.PullM > 0 || p.StunS > 0;
        }

        private static ResolvedPayload StatusPayload(SkillInstance inst, string statusId)
        {
            foreach (RitePayload d in inst.Rite.Payloads)
            {
                ResolvedPayload p = inst.Payloads[d.Id];
                if (p.Status != null && p.Status.StatusId == statusId) return p;
            }
            return null;
        }

        private static ResolvedBehaviour FindType(SkillInstance inst, BehaviourType type)
        {
            foreach (ResolvedBehaviour b in inst.Behaviours) if (b.Type == type) return b;
            return null;
        }

        private Position3 ClampAim(SkillInstance inst, Position3 origin, Position3 aim)
        {
            RiteTargeting tg = inst.Rite.Targeting;
            if (tg.Mode == "self") return origin;
            if (tg.Mode != "ground") return aim;
            double range = tg.RangeM + inst.Local.Get("range_add_m");
            double min = 0;
            foreach (ResolvedBehaviour b in inst.Behaviours) if (b.Def.MinDistanceM.HasValue) min = b.Def.MinDistanceM.Value;
            double dx = aim.X - origin.X, dz = aim.Z - origin.Z;
            double dist = Math.Sqrt(dx * dx + dz * dz);
            if (dist <= 1e-9) return min > 0 ? new Position3(origin.X, aim.Y, origin.Z + (float)min) : aim;
            double clamped = Math.Max(min, Math.Min(range, dist));
            if (Math.Abs(clamped - dist) < 1e-9) return aim;
            double f = clamped / dist;
            return new Position3((float)(origin.X + dx * f), aim.Y, (float)(origin.Z + dz * f));
        }

        private void PaySanity(double amount)
        {
            if (Sanity != null) Sanity.PayCost(amount);
            else _user.Sanity?.Add(-amount);
        }
    }
}

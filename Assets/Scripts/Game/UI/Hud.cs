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
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Orbs, sanity, skills, tonics, statuses, quests and the feed (UI_SPEC 4.1). What floats over the world is in <see cref="WorldOverlay"/>.</summary>
    public sealed class Hud : IDisposable
    {
        private static readonly (AilmentType type, string name)[] Ailments =
        {
            (AilmentType.Bleed, "Bleeding"), (AilmentType.Burn, "Burning"), (AilmentType.Chill, "Chilled"),
            (AilmentType.Freeze, "Frozen"), (AilmentType.Shock, "Shocked"), (AilmentType.Dread, "Dread"),
        };

        private readonly GameUi _ui;
        private readonly GameSession _s;
        private readonly VisualElement _mind;
        private readonly Label _hint;

        /// <summary>What a beginner should know now, or null.</summary>
        public string Hint
        {
            get => _hint.IsShown() ? _hint.text : null;
            set
            {
                if (value != null && _hint.text != value) _hint.text = value;
                _hint.Show(value != null);
            }
        }

        private bool? _magic;
        private readonly VisualElement _signs, _fixed, _statuses, _tracker, _feed, _boss, _prompt;
        private readonly Orb _life, _will;
        private readonly Bar _sanity, _xp;
        private Bar _bossBar;
        private AiAgent _bossShown;
        private readonly Label _subtitle;
        private readonly Queue<(string who, string text)> _said = new Queue<(string, string)>();
        private float _subtitleUntil;
        private readonly Label _sanityText, _level, _points, _bossName, _bossNote, _promptText, _banner;
        private readonly SkillSlot[] _skills = new SkillSlot[RitePanel.SlotCount];
        private readonly SkillSlot[] _tonics;
        private readonly SkillSlot _class;
        private readonly ClassWidget _widget;
        private readonly List<IDisposable> _subscriptions = new List<IDisposable>();
        private float _bannerUntil;
        private bool _trackerDirty = true;
        private string _statusKey;

        /// <summary>Builds the HUD of a session.</summary>
        public Hud(GameUi ui, VisualElement layer)
        {
            _ui = ui;
            _s = ui.Session;
            Overlay = new WorldOverlay(ui, Ui.Box(layer, "ds-layer"));
            _signs = Ui.Box(layer, "ds-layer", "ds-on-world");
            _fixed = Ui.Box(layer, "ds-layer", "ds-on-world");
            Wayfinder = new Wayfinder(ui, _signs, _fixed);

            _life = new Orb(Ui.Rgb(0x8E1E22), Ui.Rgb(0xC8342E));
            _will = new Orb(Ui.Rgb(0x1E3A6E), Ui.Rgb(0x4C7CC8));
            _fixed.Add(_life);
            _fixed.Add(_will);
            Pin(_life, left: 24, bottom: 40);
            Pin(_will, right: 24, bottom: 40);

            VisualElement sanity = _mind = Pin(Ui.Box(_fixed), left: 190, bottom: 124);
            _sanityText = Ui.Label(sanity, "", "ds-backed");
            _sanity = new Bar(360, 18, Color.white) { name = "sanity" };
            sanity.Add(_sanity);
            foreach (float at in new[] { 0.25f, 0.5f, 0.75f }) _sanity.Mark(at);
            ui.Hover(_sanity, SanityTip);

            VisualElement bar = Pin(Ui.Box(_fixed, "ds-row"), left: 190, bottom: 52);
            _tonics = new SkillSlot[_s.Items.Equipment.TonicSlotCount];
            for (int i = 0; i < _tonics.Length; i++)
            {
                int at = i;
                bar.Add(_tonics[i] = new SkillSlot());
                ui.Hover(_tonics[i], box => ItemTip(box, _s.Items.Equipment.GetTonic(at), "No tonic"));
            }
            for (int i = 0; i < _skills.Length; i++)
            {
                int at = i;
                bar.Add(_skills[i] = new SkillSlot { name = "skill-" + i });
                ui.Hover(_skills[i], box => RiteTip(box, at));
                _skills[i].RegisterCallback<PointerDownEvent>(e => { if (e.button == 0 && _s.HasMagic) ui.Toggle(() => new RiteScreen()); });
            }
            bar.Add(_class = new SkillSlot());
            _skills[0].style.marginLeft = _class.style.marginLeft = 20;
            ui.Hover(_class, ClassTip);

            _widget = new ClassWidget(_s.Skills);
            _fixed.Add(_widget);
            Pin(_widget, right: 190, bottom: 46);

            VisualElement xp = Pin(Ui.Box(_fixed, "ds-row"), left: 24, right: 24, bottom: 12);
            _xp = new Bar(0, 8, Ui.Line) { name = "xp" };
            _xp.AddToClassList("ds-grow");
            _xp.style.width = StyleKeyword.Auto;
            xp.Add(_xp);
            for (int i = 1; i < 10; i++) _xp.Mark(i / 10f);
            _level = Ui.Label(xp, "", "ds-small", "ds-backed");
            _points = Ui.Label(xp, "", "ds-small", "ds-amber", "ds-backed");
            _level.style.marginLeft = _points.style.marginLeft = 12;
            ui.Hover(_xp, box => Ui.Label(box, "Level " + _s.Progression.Level + ": " + _s.Progression.XpIntoLevel.ToString("N0") + " of " + _s.Progression.XpForThisLevel.ToString("N0") + " XP"));

            _statuses = Pin(Ui.Box(_fixed, "ds-row"), left: 24, top: 24);
            _tracker = Pin(Ui.Box(_fixed, "ds-backed"), right: 24, top: Wayfinder.HasMap ? 24 + Wayfinder.MapSize + 34 : 24);
            _tracker.style.width = 330;
            _feed = Pin(Ui.Box(_fixed), right: 24, bottom: 215);
            _feed.style.alignItems = Align.FlexEnd;

            _boss = Pin(Ui.Box(_fixed), left: 0, right: 0, top: 36);
            _boss.style.alignItems = Align.Center;
            _bossName = Ui.Label(_boss, "", "ds-title", "ds-backed");
            _bossName.style.fontSize = 24;
            _bossNote = Ui.Label(_boss, "", "ds-small", "ds-backed");

            Log = Pin(new CombatLog(_s), left: 24, bottom: 215);
            _fixed.Add(Log);

            VisualElement subtitles = Pin(Ui.Box(_fixed), left: 0, right: 0, bottom: 190);
            subtitles.style.alignItems = Align.Center;
            _subtitle = Ui.Label(subtitles, "", "ds-centre-text");
            _subtitle.name = "subtitle";
            _subtitle.enableRichText = true;
            _subtitle.style.maxWidth = 900;
            _subtitle.style.whiteSpace = WhiteSpace.Normal;
            _subtitle.style.fontSize = 20;
            _subtitle.style.backgroundColor = new Color(0, 0, 0, 0.6f);
            _subtitle.style.paddingLeft = _subtitle.style.paddingRight = 14;
            _subtitle.style.paddingTop = _subtitle.style.paddingBottom = 6;
            _s.Spoken += OnSpoken;

            _prompt = Ui.Box(_fixed, "ds-prompt");
            _promptText = Ui.Label(_prompt, "", "ds-chip");
            VisualElement hints = Pin(Ui.Box(_fixed), left: 0, right: 0, bottom: 250);
            hints.style.alignItems = Align.Center;
            _hint = Ui.Label(hints, "", "ds-chip", "ds-centre-text");
            _hint.name = "hint";
            _hint.style.fontSize = 20;
            _hint.Show(false);
            _banner = Pin(Ui.Label(_fixed, "", "ds-title"), left: 0, right: 0, top: 190);
            _banner.style.fontSize = 52;

            _subscriptions.Add(_s.Bus.Subscribe<OnDamageDealt>(OnDamage));
            _subscriptions.Add(_s.Bus.Subscribe<OnLevelUp>(_ => Banner("LEVEL " + _s.Progression.Level)));
            _subscriptions.Add(_s.Bus.Subscribe<OnQuestUpdated>(_ => _trackerDirty = true));
            _subscriptions.Add(_s.Bus.Subscribe<OnQuestRewarded>(e => Banner(_s.Db.Quests.Get(e.Grant.QuestId).Name.ToUpperInvariant())));
            _subscriptions.Add(_s.Bus.Subscribe<OnItemPickedUp>(e => Feed("+ " + _s.Catalog.DisplayName(e.Item) + (e.Item.StackCount > 1 ? " ×" + e.Item.StackCount : ""), Ui.RarityColor(e.Item))));
            _subscriptions.Add(_s.Bus.Subscribe<OnDollarsDropped>(e => Feed("+ $" + e.Amount, Ui.Safe)));
            _subscriptions.Add(_s.Bus.Subscribe<OnSanityThresholdChanged>(_ => OnThreshold()));
            _subscriptions.Add(_s.Bus.Subscribe<OnBreakdownStarted>(_ => Banner("BREAKDOWN")));
            RefreshKeys();
        }

        private static T Pin<T>(T v, float? left = null, float? right = null, float? top = null, float? bottom = null) where T : VisualElement
        {
            v.style.position = Position.Absolute;
            if (left.HasValue) v.style.left = left.Value;
            if (right.HasValue) v.style.right = right.Value;
            if (top.HasValue) v.style.top = top.Value;
            if (bottom.HasValue) v.style.bottom = bottom.Value;
            return v;
        }

        /// <summary>Bars, labels and numbers over the world.</summary>
        public WorldOverlay Overlay { get; }
        /// <summary>What was hit and by whom, in words; hidden until its key is pressed.</summary>
        public CombatLog Log { get; }
        /// <summary>Goal arrow, exit signs and minimap.</summary>
        public Wayfinder Wayfinder { get; }
        /// <summary>Text of the interaction in reach, or null.</summary>
        public string Prompt { get; set; }
        /// <summary>Shows or hides the fixed part (conversations).</summary>
        public bool Visible { set { _fixed.Show(value); _signs.Show(value); } }
        /// <summary>The last hit the player took, for the death screen.</summary>
        public DamageResult LastHit { get; private set; }

        /// <summary>Reads the key names again after they were changed.</summary>
        public void RefreshKeys()
        {
            for (int i = 0; i < _skills.Length; i++) _skills[i].Key = _ui.Input.KeyName("rite_slot_" + (i + 1));
            for (int i = 0; i < _tonics.Length; i++) _tonics[i].Key = _ui.Input.KeyName("tonic_" + (i + 1));
            _class.Key = _ui.Input.KeyName("class_action");
        }

        /// <summary>Lights the Will orb: a Rite was too expensive.</summary>
        public void FlashWill() => _will.Flash();

        /// <summary>True while a life bar stands at the top.</summary>
        public bool ShowsBoss => _bossShown != null;

        /// <summary>Big words in the upper middle.</summary>
        public void Banner(string text)
        {
            _banner.text = text;
            _bannerUntil = Time.unscaledTime + 2.5f;
        }

        /// <summary>Adds a line to the feed at the lower right.</summary>
        public void Feed(string text, Color color)
        {
            Label l = Ui.Label(_feed, text, "ds-small");
            l.style.color = color;
            l.schedule.Execute(l.RemoveFromHierarchy).StartingIn(4000);
            if (_feed.childCount > 8) _feed.RemoveAt(0);
        }

        /// <summary>Updates everything. Call once per frame.</summary>
        public void Tick()
        {
            float dt = Time.deltaTime;
            Character p = _s.Player;
            if (_magic != _s.HasMagic) ShowMagic();
            ValueTime.Begin();
            _life.Set(p.Life.Current, p.Life.Max, p.Ward.Max > 0 ? (float)(p.Ward.Current / p.Ward.Max) : 0, dt);
            _will.Set(p.Will.Current, p.Will.Max, 0, dt);
            SanityState state = p.SanitySystem.State;
            _sanity.Set((float)(p.SanitySystem.Value / p.Sanity.Max), dt);
            _sanity.Color = SanityColor(state);
            _sanityText.text = "Sanity " + p.SanitySystem.Value.ToString("0") + "   " + state;
            _xp.Set((float)_s.Progression.LevelProgress, dt);
            _level.text = "Level " + _s.Progression.Level;
            ValueTime.End();
            PointTime.Begin();
            int points = _s.Constellation.PointsAvailable;
            _points.Show(points > 0 && _s.HasMagic);
            _points.text = points > 0 ? "★ " + points + " to spend (" + _ui.Input.KeyName("constellation") + ")" : "";
            PointTime.End();
            using (SkillTime.Auto())
            {
                TickSkills(p);
                _widget.Refresh();
                TickStatuses(p);
            }
            using (WayTime.Auto()) if (Wayfinder.Tick(_trackerDirty)) _trackerDirty = true; // distances change
            using (TrackerTime.Auto()) if (_trackerDirty) { RebuildTracker(); _tracker.Show(_tracker.childCount > 0); }
            _prompt.Show(!string.IsNullOrEmpty(Prompt));
            _promptText.text = Prompt ?? "";
            _banner.Show(Time.unscaledTime < _bannerUntil && _ui.Find<AreaMapScreen>() == null);
            using (SubtitleTime.Auto()) if (Time.unscaledTime > _subtitleUntil) NextSubtitle();
            AiAgent hurt;
            using (OverlayTime.Auto()) hurt = Overlay.Tick(dt);
            using (BossTime.Auto()) TickBoss(_s.Boss ?? hurt, dt);
        }

        private static readonly Unity.Profiling.ProfilerMarker SkillTime = new("Ui.Skills"), WayTime = new("Ui.Way"), TrackerTime = new("Ui.Tracker"), OverlayTime = new("Ui.Overlay"), BossTime = new("Ui.Boss"), SubtitleTime = new("Ui.Subtitle"), ValueTime = new("Ui.Values"), PointTime = new("Ui.Points");

        // Before the artifact there is only a weapon: what comes later is not shown at all, so nothing looks broken.
        private void ShowMagic()
        {
            bool on = _s.HasMagic;
            _magic = on;
            _will.Show(on);
            _mind.Show(on);
            _class.Show(on);
            _widget.Show(on);
            for (int i = 1; i < _skills.Length; i++) _skills[i].Show(on);
        }

        private void OnSpoken(string who, string text) => _said.Enqueue((who, text));

        private void NextSubtitle()
        {
            _subtitle.Show(_said.Count > 0);
            if (_said.Count == 0) return;
            (string who, string text) = _said.Dequeue();
            _subtitle.text = "<color=#D9B26A>" + who + "</color>\n" + text;
            _subtitleUntil = Time.unscaledTime + Mathf.Max(3, text.Length / 14f);
        }

        // Name, life with a notch where each phase begins, and the phase.
        private void TickBoss(AiAgent boss, float dt)
        {
            _boss.Show(boss != null);
            if (boss == null) { _bossShown = null; return; }
            EncounterController fight = (boss.Behaviour as EncounterBehaviour)?.Encounter;
            if (boss != _bossShown)
            {
                _bossShown = boss;
                _bossName.text = boss.Monster.Enemy.Name.ToUpperInvariant();
                _bossBar?.RemoveFromHierarchy();
                _bossBar = new Bar(900, 20, Ui.Rgb(0xA8262A)) { name = "boss" };
                _boss.Insert(1, _bossBar);
                if (fight != null) for (int i = 1; i < fight.Phases.Count; i++) _bossBar.Mark((float)fight.Phases[i].Hi / 100);
            }
            _bossBar.Set((float)(boss.Monster.Life.Current / boss.Monster.Life.Max), dt);
            _bossNote.text = boss.Monster.IsStaggered ? "Staggered" : fight == null ? "" : fight.Phase.Name;
        }

        private void TickSkills(Character p)
        {
            for (int i = 0; i < _skills.Length; i++)
            {
                RiteDef r = _s.Skills.Panel.RiteAt(i);
                if (r == null) { _skills[i].Set("empty", Ui.LineDim, "", true, 0, false); continue; }
                SkillInstance now = _s.Skills.Resolve(i);
                double cost = now.WillCost > 0 ? now.WillCost : now.WillCostPerSecond;
                _skills[i].Set(Icon.Id(r), Icon.ColorOf(r), cost > 0 ? cost.ToString("0") : "", p.Will.Current >= cost, _s.Skills.CooldownRemaining(i), now.ActiveInsightTier > 0);
            }
            for (int i = 0; i < _tonics.Length; i++)
            {
                TonicSlot t = p.Tonics.Slots[i];
                if (t.Tonic == null) { _tonics[i].Set("empty", Ui.LineDim, "", true, 0, false); continue; }
                Color c = t.Tonic.Kind == "life" ? Ui.Rgb(0xC8342E) : t.Tonic.Kind == "will" ? Ui.Rgb(0x4C7CC8) : Ui.Title;
                _tonics[i].Set("tonic", c, "×" + t.Uses, t.Uses > 0, 0, false);
            }
            SkillRuntime k = _s.Skills;
            (string icon, bool ready) = k.Marginalia != null ? ("tome", k.Marginalia.Stacks >= 3)
                : k.Fervour != null ? ("lantern", k.Fervour.Value >= 60) : ("revolver", k.Chambers != null && k.Chambers.Rounds < k.Chambers.Capacity);
            _class.Set(icon, Ui.LineBright, "", ready, 0, false);
        }

        private void TickStatuses(Character p)
        {
            var now = new List<(string name, double left, bool bad)>();
            foreach (var a in Ailments)
                if (_s.Combat.Ailments.Has(p, a.type)) now.Add((a.name, _s.Combat.Ailments.Remaining(p, a.type), true));
            if (p.SanitySystem.IsShattered) now.Add(("Shattered", p.SanitySystem.ShatteredRemaining, true));
            if (p.SanitySystem.IsNumb) now.Add(("Numb", p.SanitySystem.NumbRemaining, true));
            if (p.SanitySystem.Environment.InSafeHaven) now.Add(("Lamp-lit: sanity returns", 0, false));
            foreach (StatusApplication s in _s.Statuses.On(p.Stats))
                now.Add((s.RiteId != null ? _s.Db.Rites.Get(s.RiteId).Name : ItemDescriber.Capital(s.StatusId), _s.Statuses.Remaining(p.Stats, s.StatusId), s.Hostile));
            string key = "";
            foreach (var n in now) key += n.name + Math.Ceiling(n.left) + ";";
            if (key == _statusKey) return;
            _statusKey = key;
            _statuses.Clear();
            foreach (var n in now)
            {
                Label l = Ui.Label(_statuses, n.name + (n.left > 0 && n.left < 600 ? "  " + Math.Ceiling(n.left) : ""), "ds-chip", "ds-small");
                l.style.marginRight = 6;
                l.Border(n.bad ? Ui.Bad : Ui.Line);
            }
        }

        private void RebuildTracker()
        {
            _trackerDirty = false;
            _tracker.Clear();
            int shown = 0;
            GuidePoint main = Wayfinder.Goal;
            if (main != null && main.ObjectiveId == null)
            {
                Ui.Label(_tracker, "– " + main.Text, "ds-small");
                Way(main);
            }
            foreach (QuestDef q in _s.Db.Quests)
            {
                QuestState now = _s.Quests.GetState(q.Id);
                if (now != QuestState.Active && now != QuestState.Ready) continue;
                if (shown++ == 3) break;
                Ui.Label(_tracker, q.Name, q.Type == "main" ? "ds-amber" : "ds-plain");
                foreach (QuestObjective o in q.Objectives)
                {
                    if (_s.Quests.IsObjectiveComplete(o.Id) || !_s.Quests.IsObjectiveAvailable(o.Id)) continue;
                    (int current, int required) = _s.Quests.ObjectiveProgress(o.Id);
                    Ui.Label(_tracker, "– " + o.Text + (required > 1 ? " (" + current + "/" + required + ")" : ""), "ds-small");
                    if (main != null && main.ObjectiveId == o.Id) Way(main);
                    foreach (GuidePoint p in Wayfinder.Side) if (p.ObjectiveId == o.Id) Way(p);
                }
            }
        }

        // The line under an objective: which way and how far.
        private void Way(GuidePoint p)
        {
            Label l = Ui.Label(_tracker, Wayfinder.Way(p), "ds-small", "ds-faint");
            l.style.marginLeft = 14;
            l.style.whiteSpace = WhiteSpace.Normal;
        }

        private void OnThreshold()
        {
            SanityState now = _s.Player.SanitySystem.State;
            _ui.Say(now == SanityState.Lucid ? "Your mind clears" : "Your mind: " + now);
        }

        private void OnDamage(OnDamageDealt e)
        {
            DamageResult r = e.Result;
            if (r.Ignored) return;
            if (ReferenceEquals(r.Target, _s.Player)) { if (r.TotalTaken > 0) LastHit = r; }
            else if (r.Target is Monster m) Overlay.OnHit(m, r);
        }

        /// <summary>Colour of a state of mind.</summary>
        public static Color SanityColor(SanityState s)
        {
            switch (s)
            {
                case SanityState.Lucid: return Ui.Rgb(0xC9BFA8);
                case SanityState.Unsettled: return Ui.Rgb(0x9AA88A);
                case SanityState.Fractured: return Ui.Rgb(0x8A6F9A);
                case SanityState.Mad: return Ui.Rgb(0xB0408A);
                default: return Ui.Hue;
            }
        }

        // ------------------------------------------------------------------ tooltips

        private void SanityTip(VisualElement box)
        {
            SanityState state = _s.Player.SanitySystem.State;
            ConstantsSanityThreshold row = _s.Player.SanitySystem.Rules.Row(state);
            Ui.Label(box, state.ToString(), "ds-tooltip-name").style.color = SanityColor(state);
            if (row.MoreDamagePct > 0) Ui.Label(box, row.MoreDamagePct + "% more damage", "ds-good");
            if (row.CritChanceBase > 0) Ui.Label(box, "+" + row.CritChanceBase + "% critical chance", "ds-good");
            if (row.CritMultiplierPct > 0) Ui.Label(box, "+" + row.CritMultiplierPct + "% critical damage", "ds-good");
            if (row.PlayerDamageTakenMorePct > 0) Ui.Label(box, "You take " + row.PlayerDamageTakenMorePct + "% more damage", "ds-bad");
            if (row.HallucinationChance > 0) Ui.Label(box, "Not everything you see is there. What casts no shadow is not real.", "ds-bad");
            if (row.UnseenEnabled) Ui.Label(box, "The Unseen can see you.", "ds-bad");
            if (state == SanityState.Lucid) Ui.Label(box, "A clear mind, and no Insight.");
            else Ui.Label(box, "Some Rites grow stronger: Insight.", "ds-hue");
        }

        private void ItemTip(VisualElement box, ItemInstance item, string none)
        {
            if (item == null) { Ui.Label(box, none, "ds-faint"); return; }
            Ui.Label(box, _s.Catalog.DisplayName(item), "ds-tooltip-name").style.color = Ui.RarityColor(item);
            GameUi.Lines(box, _s.Describer.Describe(item));
        }

        private void RiteTip(VisualElement box, int slot)
        {
            RiteDef rite = _s.Skills.Panel.RiteAt(slot);
            if (rite != null && _s.Skills.Panel.RiteItemAt(slot) == null)
            {
                Ui.Label(box, rite.Name, "ds-tooltip-name");
                Ui.Label(box, rite.Description);
            }
            else ItemTip(box, _s.Skills.Panel.RiteItemAt(slot), "Empty. Click to choose a Rite.");
            if (rite == null) return;
            Ui.Rule(box);
            RiteNumbers(box, _s.Skills.Resolve(slot));
        }

        /// <summary>Level and damage of a slotted Rite as it is now.</summary>
        public static void RiteNumbers(VisualElement box, SkillInstance now)
        {
            Ui.Label(box, "Rite level " + now.Level + (now.UseTimeS > 0 ? ", " + now.UseTimeS.ToString("0.00") + " s to use" : ""), "ds-faint");
            foreach (ResolvedPayload p in now.Payloads.Values)
                if (p.DamageMax.Total > 0) Ui.Label(box, ItemDescriber.Capital(p.Id) + ": " + p.DamageMin.Total.ToString("0") + "–" + p.DamageMax.Total.ToString("0") + " damage");
        }

        private void ClassTip(VisualElement box)
        {
            Ui.Label(box, _s.Db.Classes.Get(_s.Player.ClassId).Signature.Name, "ds-tooltip-name");
            Ui.Label(box, _s.Skills.Marginalia != null ? "Rites leave notes in the margin. Annotate spends them. A troubled mind holds more."
                : _s.Skills.Fervour != null ? "Blows and pain raise Fervour. Testify spends 60." : "Reload the cylinder. A dodge slips a round in.");
        }

        /// <summary>Stops listening.</summary>
        public void Dispose()
        {
            _s.Spoken -= OnSpoken;
            Log.Dispose();
            foreach (IDisposable d in _subscriptions) d.Dispose();
        }
    }
}

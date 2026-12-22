using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Dialogue;
using DrownedStar.Core.Quests;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Quests, what was read and what was killed (UI_SPEC 4.13).</summary>
    public sealed class JournalScreen : UiScreen
    {
        private VisualElement _page;

        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Journal", 1100);
            panel.style.height = 800;
            root.Add(panel);
            VisualElement tabs = Ui.Box(panel);
            _page = Ui.Box(panel, "ds-row", "ds-gap");
            _page.style.alignItems = Align.FlexStart;
            Ui.Tabs(tabs, new[] { "Quests", "Papers", "Bestiary" }, at =>
            {
                _page.Clear();
                if (at == 0) Quests(); else if (at == 1) Papers(); else Bestiary();
            });
        }

        private (ScrollView list, ScrollView text) TwoSides()
        {
            ScrollView list = Ui.Scroll(_page, 590);
            list.style.width = 380;
            ScrollView text = Ui.Scroll(_page, 590);
            text.style.flexGrow = 1; // the theme keeps scroll views from growing
            text.style.marginLeft = 28;
            return (list, text);
        }

        private void Quests()
        {
            (ScrollView list, ScrollView text) = TwoSides();
            QuestDef first = null;
            foreach (QuestState state in new[] { QuestState.Ready, QuestState.Active, QuestState.Complete })
                foreach (QuestDef q in Session.Quests.QuestsIn(state))
                {
                    first = first ?? q;
                    Button b = Ui.Button(list, (state == QuestState.Complete ? "✓ " : "") + q.Name, () => Show(text, q), "ds-list-button");
                    if (state == QuestState.Complete) b.style.opacity = 0.6f;
                }
            if (first == null) Ui.Label(list, "Nobody has asked anything of you yet.", "ds-faint");
            else Show(text, first);
        }

        private void Show(ScrollView text, QuestDef q)
        {
            text.Clear();
            Ui.Label(text, q.Name, "ds-heading");
            Ui.Label(text, q.Type == "main" ? "Main story" : "Side story", "ds-faint", "ds-small");
            foreach (QuestObjective o in q.Objectives)
            {
                bool done = Session.Quests.IsObjectiveComplete(o.Id);
                if (!done && !Session.Quests.IsObjectiveAvailable(o.Id)) continue;
                (int current, int required) = Session.Quests.ObjectiveProgress(o.Id);
                Label l = Ui.Label(text, (done ? "✓ " : "– ") + o.Text + (required > 1 && !done ? " (" + current + "/" + required + ")" : "") + (o.Optional ? " (optional)" : ""), done ? "ds-faint" : "ds-plain");
                l.style.marginTop = 6;
            }
            if (Session.Quests.GetState(q.Id) == QuestState.Ready) Ui.Label(text, "Return to " + Session.Dialogue.SpeakerDisplayName(q.Giver) + ".", "ds-amber", "ds-gap");
            if (q.Rewards.PassivePoints > 0) Ui.Label(text, "Reward: a point for the Constellation", "ds-amber", "ds-gap");
        }

        private void Papers()
        {
            (ScrollView list, ScrollView text) = TwoSides();
            LorePickupDef first = null;
            foreach (string id in Session.World.LoreRead)
            {
                LorePickupDef lore = Session.Db.LorePickups.Get(id);
                first = first ?? lore;
                Ui.Button(list, lore.Title, () => Paper(text, lore), "ds-list-button");
            }
            if (first == null) Ui.Label(list, "You have read nothing yet.", "ds-faint");
            else Paper(text, first);
        }

        private static void Paper(ScrollView text, LorePickupDef lore)
        {
            text.Clear();
            Ui.Label(text, lore.Title, "ds-heading");
            Ui.Label(text, lore.Text, "ds-gap").enableRichText = true;
        }

        private void Bestiary()
        {
            ScrollView list = Ui.Scroll(_page, 590);
            list.style.flexGrow = 1;
            int seen = 0;
            foreach (EnemyDef e in Session.Db.Enemies)
            {
                int n = Session.Quests.KillCount(e.Id);
                if (n == 0) continue;
                seen++;
                VisualElement row = Ui.Box(list, "ds-spread");
                Ui.Label(row, e.Name);
                Ui.Label(row, n + " put to rest", "ds-faint");
            }
            if (seen == 0) Ui.Label(list, "You have fought nothing yet.", "ds-faint");
        }
    }

    /// <summary>A found paper (UI_SPEC 4.14). Forbidden ones warn before they are read.</summary>
    public sealed class LoreScreen : UiScreen
    {
        private readonly LorePickupDef _lore;
        private bool _read;

        /// <summary>Shows a paper.</summary>
        public LoreScreen(LorePickupDef lore) { _lore = lore; }

        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel(null, 860);
            root.Add(panel);
            Ui.Label(panel, _lore.Title, "ds-heading", "ds-centre-text");
            Ui.Rule(panel);
            if (!_read && _lore.SanityCost > 0 && !Session.World.HasRead(_lore.Id))
            {
                Ui.Label(panel, "Something in the first line makes your eyes slide away. Reading this will cost " + _lore.SanityCost + " Sanity.", "ds-hue", "ds-centre-text");
                VisualElement row = Ui.Box(panel, "ds-row", "ds-gap");
                row.style.justifyContent = Justify.Center;
                Ui.Button(row, "Read it", () => { _read = true; Rebuild(); });
                Ui.Button(row, "Leave it", Close);
                return;
            }
            Session.World.ReadLore(_lore.Id);
            ScrollView paper = Ui.Scroll(panel, 600);
            paper.style.backgroundColor = Ui.Rgb(0xD6C9A8);
            paper.contentContainer.style.paddingLeft = paper.contentContainer.style.paddingRight = 44;
            paper.contentContainer.style.paddingTop = paper.contentContainer.style.paddingBottom = 32;
            Label text = Ui.Label(paper, _lore.Text);
            text.enableRichText = true; // the texts hold <i> and <b>
            text.style.color = Ui.Rgb(0x2A2418);
            text.style.fontSize = 20;
            Button close = Ui.Button(panel, "Close", Close, "ds-gap");
            close.style.alignSelf = Align.Center;
        }
    }

    /// <summary>A conversation (UI_SPEC 4.12): the text appears letter by letter; a click finishes it, a second goes on.</summary>
    public sealed class DialogueScreen : UiScreen
    {
        private const float CharsPerSecond = 60;
        private readonly bool _pauses;
        private Label _name, _title, _text, _hint;
        private VisualElement _choices;
        private string _line;
        private float _shown;

        /// <summary>Shows the running conversation; <paramref name="pauses"/> in safe places.</summary>
        public DialogueScreen(bool pauses) { _pauses = pauses; }

        public override bool Pauses => _pauses;
        public override bool Dismissable => false;
        private DialogueRunner Talk => Session.Dialogue;

        protected override void Build(VisualElement root)
        {
            root.RemoveFromClassList("ds-dim");
            root.style.justifyContent = Justify.FlexEnd;
            var panel = new DecoPanel(null, 1200);
            panel.style.minHeight = 260;
            panel.style.marginBottom = 40;
            root.Add(panel);
            _name = Ui.Label(panel, "", "ds-heading");
            _title = Ui.Label(panel, "", "ds-faint", "ds-small");
            _text = Ui.Label(panel, "", "ds-gap");
            _text.enableRichText = true;
            _text.style.fontSize = 22;
            _choices = Ui.Box(panel, "ds-gap");
            _hint = Ui.Label(panel, "Click to continue", "ds-faint", "ds-small", "ds-right-text");
            root.RegisterCallback<PointerDownEvent>(e => { if (e.button == 0) Next(); });
            if (Owner.Hud != null) Owner.Hud.Visible = false;
        }

        public override void OnClosed()
        {
            if (Owner.Hud != null) Owner.Hud.Visible = true;
            if (Talk.IsActive) Talk.Cancel();
        }

        public override void Tick()
        {
            if (!Talk.IsActive) { Close(); return; }
            if (Talk.CurrentLineId != _line) ShowLine();
            string all = Talk.Text ?? "";
            int length = Visible(all, int.MaxValue, out _);
            if (_shown < length)
            {
                _shown += Time.unscaledDeltaTime * CharsPerSecond;
                int n = Mathf.Min(length, (int)_shown);
                // The hidden rest keeps its place, so words do not jump to the next line while they appear.
                Visible(all, n, out int cut);
                _text.text = n == length ? all : all.Substring(0, cut) + "<color=#00000000>" + all.Substring(cut) + "</color>";
                if (n == length) ShowChoices();
            }
            Keyboard k = Keyboard.current;
            if (k == null) return;
            if (k.spaceKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame) Next();
            for (int i = 0; i < Talk.Choices.Count && i < 9; i++)
                if (k[Key.Digit1 + i].wasPressedThisFrame && _shown >= length) { Pick(i); return; }
        }

        // Counts the letters outside of tags; at is where the text ends after so many of them.
        private static int Visible(string text, int letters, out int at)
        {
            int n = 0;
            for (at = 0; at < text.Length && n < letters; at++)
            {
                if (text[at] == '<') { int end = text.IndexOf('>', at); if (end > 0) { at = end; continue; } }
                n++;
            }
            return n;
        }

        private void ShowLine()
        {
            _line = Talk.CurrentLineId;
            _shown = 0;
            _choices.Clear();
            string speaker = Talk.SpeakerId;
            _name.text = Talk.SpeakerName;
            _title.text = Session.Db.Npcs.Contains(speaker) ? Session.Db.Npcs.Get(speaker).Title : "";
            _hint.Show(false);
        }

        private void ShowChoices()
        {
            _choices.Clear();
            IReadOnlyList<DialogueChoice> choices = Talk.Choices;
            _hint.Show(choices.Count == 0);
            for (int i = 0; i < choices.Count; i++)
            {
                int at = i;
                Ui.Button(_choices, (i + 1) + ".  " + choices[i].Text, () => Pick(at), "ds-list-button");
            }
        }

        private void Next()
        {
            if (!Talk.IsActive) return;
            if (_shown < Visible(Talk.Text ?? "", int.MaxValue, out _)) { _shown = float.MaxValue / 2; _text.text = Talk.Text; ShowChoices(); return; }
            if (Talk.Choices.Count > 0) return;
            Ui.Sound?.Invoke("sfx_ui_dialogue_advance");
            Talk.Advance();
        }

        private void Pick(int choice) => Talk.Choose(choice);
    }
}

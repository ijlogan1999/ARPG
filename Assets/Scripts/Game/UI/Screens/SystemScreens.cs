using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Save;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Esc (UI_SPEC 4.17).</summary>
    public sealed class PauseScreen : UiScreen
    {
        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Paused", 600);
            panel.style.alignItems = Align.Center;
            root.Add(panel);
            Ui.Button(panel, "Resume", Close, "ds-menu-button");
            Ui.Button(panel, "Settings", () => Owner.Open(new SettingsScreen()), "ds-menu-button");
            Ui.Button(panel, "Journal", () => { Close(); Owner.Open(new JournalScreen()); }, "ds-menu-button");
            Ui.Button(panel, "Save and quit to menu", () => Owner.Host.SaveAndQuit(false), "ds-menu-button");
            Ui.Button(panel, "Save and quit the game", () => Owner.Host.SaveAndQuit(true), "ds-menu-button");
            if (!Owner.Host.IsTestLevel) return;
            Ui.Label(panel, "Test level: start again as", "ds-faint", "ds-gap");
            foreach (ClassDef c in Owner.Host.Db.ClassesData.Classes)
            {
                VisualElement row = Ui.Box(panel, "ds-row");
                foreach (int level in new[] { 2, 14 })
                {
                    var launch = new GameLaunch { ClassId = c.Id, Level = level, Name = "Test" };
                    Ui.Button(row, c.Name + ", level " + level, () => Owner.Host.Play(launch));
                }
            }
        }
    }

    /// <summary>A question with two answers.</summary>
    public sealed class ConfirmScreen : UiScreen
    {
        private readonly string _question, _yes;
        private readonly Action _do;

        /// <summary>Asks before doing something.</summary>
        public ConfirmScreen(string question, string yes, Action act) { _question = question; _yes = yes; _do = act; }

        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel(null, 560);
            root.Add(panel);
            Ui.Label(panel, _question, "ds-centre-text");
            VisualElement row = Ui.Box(panel, "ds-row", "ds-gap");
            row.style.justifyContent = Justify.Center;
            Ui.Button(row, _yes, () => { Close(); _do(); });
            Ui.Button(row, "Cancel", Close);
        }
    }

    /// <summary>Settings (UI_SPEC 4.18). Only what already has an effect is offered.</summary>
    public sealed class SettingsScreen : UiScreen
    {
        private static readonly string[] Pages = { "Graphics", "Audio", "Controls", "Accessibility" };
        private VisualElement _page;
        private int _tab;
        private string _waiting;

        public override bool Pauses => true;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Settings", 900);
            panel.style.height = 860;
            root.Add(panel);
            VisualElement tabs = Ui.Box(panel);
            _page = Ui.Scroll(panel, 620);
            _page.AddToClassList("ds-gap");
            Ui.Tabs(tabs, Pages, at => { _tab = at; Fill(); }, _tab);
            VisualElement foot = Ui.Box(panel, "ds-row", "ds-gap");
            Ui.Button(foot, "Close", Close);
            Ui.Button(foot, "Reset this page", ResetPage);
        }

        public override void OnClosed()
        {
            Owner.Input.CancelRebind();
            Owner.Host.ApplySettings();
        }

        private void ResetPage()
        {
            SettingsSave fresh = SettingsSave.CreateDefault(Owner.Host.Db), s = Owner.Settings;
            if (_tab == 0) s.Graphics = fresh.Graphics;
            else if (_tab == 1) s.Audio = fresh.Audio;
            else if (_tab == 2) { s.Keybinds = fresh.Keybinds; Owner.Input.Apply(s); Owner.Hud?.RefreshKeys(); }
            else s.Accessibility = fresh.Accessibility;
            Changed();
            Fill();
        }

        private void Changed()
        {
            Owner.Host.ApplySettings();
            Owner.OnSettingsChanged();
        }

        private void Fill()
        {
            _page.Clear();
            SettingsSave s = Owner.Settings;
            switch (_tab)
            {
                case 0:
                    GraphicsSettings g = s.Graphics;
                    Choice("Window", new[] { "borderless", "fullscreen", "windowed" }, new[] { "Borderless", "Full screen", "Window" }, g.Fullscreen, v => g.Fullscreen = v);
                    var sizes = new List<string>();
                    foreach (Resolution r in Screen.resolutions) { string t = r.width + " × " + r.height; if (!sizes.Contains(t)) sizes.Add(t); }
                    string now = g.Width > 0 ? g.Width + " × " + g.Height : Screen.width + " × " + Screen.height;
                    if (!sizes.Contains(now)) sizes.Insert(0, now);
                    Drop("Resolution", sizes, now, v => { string[] p = v.Split('×'); g.Width = int.Parse(p[0]); g.Height = int.Parse(p[1]); });
                    Switch("Vertical sync", g.VSync, v => g.VSync = v);
                    Choice("Frame rate limit", new[] { "0", "60", "120", "144" }, new[] { "None", "60", "120", "144" }, g.FpsCap.ToString(), v => g.FpsCap = int.Parse(v));
                    break;
                case 1:
                    Core.Save.AudioSettings a = s.Audio;
                    Slide("Everything", a.Master, 0, 1, v => a.Master = v);
                    Slide("Music", a.Music, 0, 1, v => a.Music = v);
                    Slide("Effects", a.Sfx, 0, 1, v => a.Sfx = v);
                    Slide("Surroundings", a.Ambience, 0, 1, v => a.Ambience = v);
                    Slide("Voices", a.Voice, 0, 1, v => a.Voice = v);
                    break;
                case 2: Keys(); break;
                default:
                    AccessibilitySettings x = s.Accessibility;
                    Slide("Size of text and windows", x.TextScale, 0.8f, 1.2f, v => x.TextScale = v, true);
                    Switch("Arrow to the current goal", x.ObjectiveArrow, v => x.ObjectiveArrow = v);
                    Slide("Camera shake", x.ScreenShakeIntensity, 0, 1, v => x.ScreenShakeIntensity = v);
                    Slide("Distortion at low sanity", x.DistortionIntensity, 0, 1, v => x.DistortionIntensity = v);
                    Switch("Reduce flashing", x.ReduceFlashing, v => x.ReduceFlashing = v);
                    Slide("How clearly phantoms give themselves away", x.HallucinationTellStrength, 0, 1, v => x.HallucinationTellStrength = v);
                    Switch("Whispered words on screen", x.WhisperTextEnabled, v => x.WhisperTextEnabled = v);
                    break;
            }
        }

        // ------------------------------------------------------------------ rows

        private VisualElement Row(string name)
        {
            VisualElement row = Ui.Box(_page, "ds-spread");
            row.style.minHeight = 46;
            Ui.Label(row, name).style.width = 380;
            VisualElement right = Ui.Box(row, "ds-row");
            right.style.width = 420;
            return right;
        }

        private void Switch(string name, bool value, Action<bool> set) =>
            Choice(name, new[] { "on", "off" }, new[] { "On", "Off" }, value ? "on" : "off", v => set(v == "on"));

        private void Choice(string name, string[] ids, string[] names, string now, Action<string> set)
        {
            VisualElement row = Row(name);
            var all = new List<Button>();
            for (int i = 0; i < ids.Length; i++)
            {
                string id = ids[i];
                int at = i;
                Button b = Ui.Button(row, names[i], () =>
                {
                    set(id);
                    for (int k = 0; k < all.Count; k++) all[k].EnableInClassList("ds-on", k == at);
                    Changed();
                });
                b.EnableInClassList("ds-on", id == now);
                all.Add(b);
            }
        }

        private void Drop(string name, List<string> all, string now, Action<string> set)
        {
            var d = new DropdownField(all, Mathf.Max(0, all.IndexOf(now)));
            d.AddToClassList("ds-field");
            d.style.width = 260;
            d.RegisterValueChangedCallback(e => { set(e.newValue); Changed(); });
            Row(name).Add(d);
        }

        private void Slide(string name, double now, float min, float max, Action<double> set, bool onRelease = false)
        {
            VisualElement row = Row(name);
            var s = new Slider(min, max) { value = (float)now, focusable = false };
            s.style.width = 320;
            Label l = null;
            s.RegisterValueChangedCallback(e =>
            {
                l.text = (e.newValue * 100).ToString("0") + "%";
                set(Math.Round(e.newValue, 2));
                if (!onRelease) Changed();
            });
            if (onRelease) s.RegisterCallback<PointerCaptureOutEvent>(_ => Changed()); // the slider moves when the size changes
            row.Add(s);
            l = Ui.Label(row, (now * 100).ToString("0") + "%", "ds-faint");
            l.style.marginLeft = 12;
        }

        private void Keys()
        {
            string group = null;
            foreach (KeybindActionDef a in Owner.Host.Db.KeybindsData.Actions)
            {
                if (!a.Rebindable) continue;
                if (a.Group != group) { group = a.Group; Ui.Label(_page, Core.Items.ItemDescriber.Capital(group), "ds-heading"); }
                string id = a.Id;
                VisualElement row = Row(a.Name);
                if (!Owner.Input.Has(id)) { Ui.Label(row, Owner.Input.KeyName(id), "ds-faint").name = "key-" + id; continue; } // two keys together stay as they are
                Button b = Ui.Button(row, _waiting == id ? "Press a key (Esc: cancel)" : Owner.Input.KeyName(id), () => Listen(id));
                b.name = "key-" + id;
                b.style.minWidth = 160;
                b.EnableInClassList("ds-on", _waiting == id);
            }
        }

        private void Listen(string id)
        {
            _waiting = id;
            Fill();
            Owner.Input.Rebind(id, Owner.Settings, swapped =>
            {
                _waiting = null;
                if (swapped != null) Owner.Say("That key did \"" + swapped + "\" before; the two are swapped now");
                Owner.Hud?.RefreshKeys();
                Changed();
                Fill();
            });
        }
    }

    /// <summary>Death (UI_SPEC 4.19).</summary>
    public sealed class DeathScreen : UiScreen
    {
        private Button _rise;

        public override bool Dismissable => false;

        protected override void Build(VisualElement root)
        {
            root.style.backgroundColor = new Color(0.02f, 0.05f, 0.06f, 0.8f);
            DamageResult last = Owner.Hud.LastHit;
            bool mind = last.Damage.Eldritch > last.TotalTaken / 2;
            Ui.Label(root, mind ? "YOUR MIND IS ELSEWHERE" : "YOU HAVE FALLEN", "ds-title").style.fontSize = 56;
            var line = new Star();
            line.style.width = 500;
            root.Add(line);
            string killer = last.Source?.Owner is Core.Actors.Monster m ? m.Enemy.Name : null;
            if (killer != null) Ui.Label(root, "Slain by " + killer);
            Ui.Label(root, "You keep what you carry.", "ds-faint", "ds-gap");
            _rise = Ui.Button(root, "Rise again", Owner.Host.Respawn, "ds-menu-button", "ds-gap");
            Ui.Button(root, "Save and quit to menu", () => Owner.Host.SaveAndQuit(false), "ds-menu-button");
            Tick();
        }

        public override void Tick()
        {
            _rise.SetEnabled(Session.Player.CanRespawn);
            if (Session.Player.IsAlive) Close();
        }
    }
}

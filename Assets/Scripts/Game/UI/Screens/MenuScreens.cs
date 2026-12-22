using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Save;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>The title page (UI_SPEC 4.15).</summary>
    public sealed class MainMenuScreen : UiScreen
    {
        public override bool Dismissable => false;

        protected override void Build(VisualElement root)
        {
            root.RemoveFromClassList("ds-dim");
            root.style.justifyContent = Justify.FlexStart;
            Label title = Ui.Label(root, "PROJECT DROWNED STAR", "ds-title");
            title.style.fontSize = 64;
            title.style.marginTop = 70;
            var star = new Star();
            star.style.width = 600;
            root.Add(star);
            Ui.Box(root, "ds-grow"); // the three figures stand between the title and the choices
            List<SaveEntry> saves = Owner.Host.Saves.List();
            SaveEntry last = saves.FirstOrDefault(s => s.Save != null);
            if (last != null)
                Ui.Button(root, "Continue: " + last.Save.Character.Name, () => LoadScreen.Play(Owner, last), "ds-menu-button");
            Ui.Button(root, "New character", () => Owner.Open(new CreationScreen()), "ds-menu-button");
            if (saves.Count > 0) Ui.Button(root, "Load character", () => Owner.Open(new LoadScreen()), "ds-menu-button");
            Ui.Button(root, "Settings", () => Owner.Open(new SettingsScreen()), "ds-menu-button");
            Ui.Button(root, "Quit", () => Owner.Host.SaveAndQuit(true), "ds-menu-button").style.marginBottom = 60;
        }
    }

    /// <summary>All characters on disk.</summary>
    public sealed class LoadScreen : UiScreen
    {
        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Load character", 900);
            root.Add(panel);
            ScrollView list = Ui.Scroll(panel, 560);
            foreach (SaveEntry e in Owner.Host.Saves.List())
            {
                SaveEntry entry = e;
                VisualElement row = Ui.Box(list, "ds-row");
                if (e.Save == null)
                {
                    Ui.Label(row, "A damaged save that cannot be read. " + e.Error, "ds-grow", "ds-bad");
                }
                else
                {
                    GameDatabase db = Owner.Host.Db;
                    string zone = e.Save.World.CurrentZone != null ? db.Zones.Get(e.Save.World.CurrentZone).Name : "Test level";
                    int hours = (int)(e.Save.PlayTimeSeconds / 3600), minutes = (int)(e.Save.PlayTimeSeconds / 60) % 60;
                    Ui.Button(row, e.Save.Character.Name + "\n" + db.Classes.Get(e.Save.Character.ClassId).Name + ", level " + e.Save.Character.Level + "   " + zone + "   " + hours + " h " + minutes + " min",
                        () => Play(Owner, entry), "ds-list-button", "ds-grow");
                }
                Ui.Button(row, "Delete", () => Owner.Open(new ConfirmScreen("Delete " + (entry.Save?.Character.Name ?? "this damaged save") + " for good?", "Delete", () =>
                {
                    Owner.Host.Saves.Delete(entry.Id);
                    Rebuild();
                })));
            }
            Ui.Button(panel, "Back", Close, "ds-gap").style.alignSelf = Align.Center;
        }

        // The title page behind may offer a character that is gone now.
        public override void OnClosed() => Owner.Find<MainMenuScreen>()?.Rebuild();

        /// <summary>Plays a saved character.</summary>
        public static void Play(GameUi ui, SaveEntry e)
        {
            try
            {
                SaveGame save = ui.Host.Saves.Read(e.Id);
                ui.Host.Play(new GameLaunch { ClassId = save.Character.ClassId, Name = save.Character.Name, SaveId = e.Id, Save = save });
            }
            catch (SaveLoadException x) { ui.Say(x.Message); }
        }
    }

    /// <summary>Choosing a calling and a name (UI_SPEC 4.16). The three stand in the scene behind the page.</summary>
    public sealed class CreationScreen : UiScreen
    {
        private readonly System.Random _random = new System.Random();
        private readonly List<VisualElement> _cards = new List<VisualElement>();
        private ClassDef _class;
        private Label _story, _style;
        private TextField _name;
        private Button _begin;

        /// <summary>The class looked at, or null.</summary>
        public string ClassId => _class?.Id;

        protected override void Build(VisualElement root)
        {
            root.RemoveFromClassList("ds-dim");
            root.style.justifyContent = Justify.SpaceBetween;
            Label title = Ui.Label(root, "CHOOSE YOUR CALLING", "ds-title");
            title.style.marginTop = 40;
            VisualElement cards = Ui.Box(root, "ds-row", "ds-grow");
            cards.style.alignItems = Align.Stretch;
            cards.style.width = 1500;
            foreach (ClassDef c in Owner.Host.Db.ClassesData.Classes)
            {
                ClassDef def = c;
                var card = new VisualElement { name = "class-" + c.Id };
                card.AddToClassList("ds-grow");
                card.style.justifyContent = Justify.FlexEnd;
                cards.Add(card);
                Ui.Button(card, c.Name, () => Choose(def), "ds-menu-button").style.alignSelf = Align.Center;
                card.RegisterCallback<PointerDownEvent>(_ => Choose(def));
                _cards.Add(card);
            }
            var panel = new DecoPanel(null, 1240);
            panel.style.marginBottom = 30;
            root.Add(panel);
            _story = Ui.Label(panel);
            _style = Ui.Label(panel, "", "ds-amber", "ds-gap");
            VisualElement row = Ui.Box(panel, "ds-row", "ds-gap");
            Ui.Label(row, "Name").style.marginRight = 12;
            _name = new TextField { maxLength = 20 };
            _name.AddToClassList("ds-field");
            _name.style.width = 320;
            _name.RegisterValueChangedCallback(_ => _begin?.SetEnabled(Valid));
            row.Add(_name);
            Ui.Button(row, "Another name", RandomName).style.marginLeft = 12;
            Ui.Box(row, "ds-grow");
            Ui.Button(row, "Back", Close);
            _begin = Ui.Button(row, "Begin", Begin);
            RandomName();
            Choose(Owner.Host.Db.ClassesData.Classes[0]);
        }

        private void RandomName()
        {
            NameListsFile n = Owner.Host.Db.NameLists;
            _name.value = n.HeroFirst[_random.Next(n.HeroFirst.Count)] + " " + n.HeroLast[_random.Next(n.HeroLast.Count)];
        }

        private void Choose(ClassDef c)
        {
            _class = c;
            for (int i = 0; i < _cards.Count; i++) _cards[i].Q<Button>().EnableInClassList("ds-on", _cards[i].name == "class-" + c.Id);
            _story.text = c.Backstory;
            _style.text = c.Playstyle;
        }

        // 2–20 letters, spaces, apostrophes and hyphens.
        private bool Valid => _name.value.Trim().Length >= 2 && _name.value.All(ch => char.IsLetter(ch) || ch == ' ' || ch == '\'' || ch == '-');

        private void Begin()
        {
            if (!Valid) return;
            Owner.Host.Play(new GameLaunch { ClassId = _class.Id, Name = _name.value.Trim(), SaveId = SaveStore.NewId() });
        }
    }
}

using System;
using System.Collections.Generic;
using DrownedStar.Core.Items;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Game.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// The whole UI of a scene (UI_SPEC): the HUD, the open screens, the tooltip and the item on the cursor. It shows Core
    /// state and calls Core; it holds no rules.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    public sealed class GameUi : MonoBehaviour
    {
        private readonly List<UiScreen> _open = new List<UiScreen>();
        private VisualElement _root, _hudLayer, _screens, _top, _ghost, _tooltip;
        private VisualElement _tooltipAnchor;
        private Label _notice;
        private float _noticeUntil, _resumeScale = 1;
        private bool _paused;
        private PanelSettings _panel;

        /// <summary>The running session (null in the main menu).</summary>
        public GameSession Session { get; private set; }
        /// <summary>The player's settings.</summary>
        public SettingsSave Settings { get; private set; }
        /// <summary>Key bindings.</summary>
        public GameInput Input { get; private set; }
        /// <summary>The HUD (null in the main menu).</summary>
        public Hud Hud { get; private set; }
        /// <summary>What the scene offers to the screens.</summary>
        public IUiHost Host { get; private set; }

        /// <summary>The item on the cursor.</summary>
        public ItemInstance Held { get; private set; }
        /// <summary>The reagent waiting for a target.</summary>
        public ItemInstance Reagent { get; private set; }
        /// <summary>True while the mouse is over a part of the UI, so clicks must not reach the world.</summary>
        public bool PointerOverUi { get; private set; }
        /// <summary>True while the mouse is over a window; an item on the cursor alone does not count.</summary>
        public bool PointerOverWindow { get; private set; }
        /// <summary>True while a screen stops the world.</summary>
        public bool Paused => _paused;
        /// <summary>Raised after settings changed.</summary>
        public event Action SettingsChanged;

        /// <summary>Builds the layers; <paramref name="session"/> is null in the main menu.</summary>
        public void Bind(IUiHost host, GameSession session, SettingsSave settings, GameInput input)
        {
            Host = host;
            Session = session;
            Settings = settings;
            Input = input;
            var document = GetComponent<UIDocument>();
            document.panelSettings = _panel = Instantiate(document.panelSettings); // the text size changes it
            _root = document.rootVisualElement;
            _root.Clear();
            _root.pickingMode = PickingMode.Ignore;
            VisualElement all = Ui.Box(_root, "ds-root", "ds-layer");
            _hudLayer = Ui.Box(all, "ds-layer");
            _screens = Ui.Box(all, "ds-layer");
            _top = Ui.Box(all, "ds-layer");
            _notice = Ui.Label(_top, "", "ds-chip", "ds-centre-text");
            _notice.name = "notice";
            _notice.style.position = Position.Absolute;
            _notice.style.top = 30;
            _notice.style.maxWidth = 460;
            _notice.style.alignSelf = Align.Center;
            _notice.Show(false);
            if (session != null) Hud = new Hud(this, _hudLayer);
            ApplyTextSize();
        }

        // ------------------------------------------------------------------ screens

        /// <summary>The open screen of a type, or null.</summary>
        public T Find<T>() where T : UiScreen
        {
            foreach (UiScreen s in _open) if (s is T t) return t;
            return null;
        }

        /// <summary>Number of open screens.</summary>
        public int OpenCount => _open.Count;

        /// <summary>Opens a screen; others on the same side close. A second full page lies on top of the first.</summary>
        public T Open<T>(T screen) where T : UiScreen
        {
            for (int i = _open.Count - 1; i >= 0; i--)
                if (_open[i].Side == screen.Side && screen.Side != ScreenSide.Full) Close(_open[i]);
            _open.Add(screen);
            Ui.Sound?.Invoke(screen is AreaMapScreen ? "sfx_ui_map_open" : "sfx_ui_open_panel");
            screen.Attach(this, _screens);
            HideTooltip();
            UpdatePause();
            return screen;
        }

        /// <summary>Opens a screen, or closes it when it is open.</summary>
        public void Toggle<T>(Func<T> create) where T : UiScreen
        {
            T now = Find<T>();
            if (now != null) Close(now);
            else Open(create());
        }

        /// <summary>Closes a screen.</summary>
        public void Close(UiScreen screen)
        {
            if (!_open.Remove(screen)) return;
            screen.Root.RemoveFromHierarchy();
            screen.OnClosed();
            Ui.Sound?.Invoke("sfx_ui_close_panel");
            HideTooltip();
            Reagent = null;
            if (Find<InventoryScreen>() == null) PutBack();
            UpdatePause();
        }

        /// <summary>Closes everything.</summary>
        public void CloseAll()
        {
            while (_open.Count > 0) Close(_open[_open.Count - 1]);
        }

        // Esc: put the held item back, else close the top screen, else pause.
        private void Back()
        {
            if (Reagent != null) { Reagent = null; return; }
            if (Held != null) { PutBack(); return; }
            for (int i = _open.Count - 1; i >= 0; i--)
                if (_open[i].Dismissable) { Close(_open[i]); return; }
                else if (_open[i].Side == ScreenSide.Full) return;
            if (Session != null) Open(new PauseScreen());
        }

        private void UpdatePause()
        {
            bool pause = false;
            foreach (UiScreen s in _open) pause |= s.Pauses;
            // Only the last full page is seen; the ones it lies on wait behind it.
            UiScreen top = _open.FindLast(s => s.Side == ScreenSide.Full);
            foreach (UiScreen s in _open) s.Root.Show(s.Side != ScreenSide.Full || s == top);
            if (pause == _paused) return;
            _paused = pause;
            if (pause) _resumeScale = Time.timeScale > 0 ? Time.timeScale : 1;
            Time.timeScale = pause ? 0 : _resumeScale;
        }

        private void OnDestroy()
        {
            if (_paused) Time.timeScale = _resumeScale;
            Hud?.Dispose();
        }

        // ------------------------------------------------------------------ every frame

        /// <summary>Reads the UI keys and refreshes what is shown. Runs also while the game is paused.</summary>
        public void Tick()
        {
            if (_root?.panel == null) return;
            Vector2 mouse = MousePosition();
            using (PickTime.Auto()) PointerOverWindow = _root.panel.Pick(mouse) != null; // lays out everything that has changed
            PointerOverUi = Held != null || PointerOverWindow;
            bool typing = _root.panel.focusController?.focusedElement is TextElement || _root.panel.focusController?.focusedElement is TextField;
            using (KeyTime.Auto()) if (!typing && Input != null && !Input.IsRebinding) ReadKeys();
            using (ScreenTime.Auto()) for (int i = _open.Count - 1; i >= 0; i--) if (i < _open.Count) _open[i].Tick();
            using (HudTime.Auto()) Hud?.Tick();
            if (_ghost != null) { _ghost.style.left = mouse.x - _ghost.resolvedStyle.width / 2; _ghost.style.top = mouse.y - _ghost.resolvedStyle.height / 2; }
            if (_tooltip != null) PlaceTooltip();
            if (_notice.IsShown() && Time.unscaledTime > _noticeUntil) _notice.Show(false);
            _notice.style.top = Hud != null && Hud.ShowsBoss ? 120 : 30; // below the life bar
        }

        private static readonly Unity.Profiling.ProfilerMarker PickTime = new("Ui.Layout"), KeyTime = new("Ui.Keys"), ScreenTime = new("Ui.Screens"), HudTime = new("Ui.Hud");

        private void ReadKeys()
        {
            if (Input.Pressed("screenshot")) TakePicture();
            if (Input.Pressed("pause")) { Back(); return; }
            if (Session == null) return;
            if (Input.Pressed("toggle_hud")) _hudLayer.Show(!_hudLayer.IsShown());
            if (Input.Pressed("combat_log")) Hud.Log.Show(!Hud.Log.IsShown());
            foreach (UiScreen s in _open) if (!s.Dismissable) return; // a conversation or the death screen comes first
            if (Input.Pressed("inventory")) Toggle(() => new InventoryScreen());
            if (Input.Pressed("character")) Toggle(() => new CharacterScreen());
            if (Session.HasMagic)
            {
                if (Input.Pressed("rite_panel")) Toggle(() => new RiteScreen());
                if (Input.Pressed("constellation")) Toggle(() => new ConstellationScreen());
            }
            if (Input.Pressed("map_overlay") && Hud.Wayfinder.HasMap) Toggle(() => new AreaMapScreen());
            if (Input.Pressed("journal")) Toggle(() => new JournalScreen());
        }

        /// <summary>File of the last picture taken.</summary>
        public string LastPicture { get; private set; }

        // The engine writes the picture at the end of the frame, so the message about it comes later and is not in it.
        private void TakePicture()
        {
            string folder = (GameFiles.FolderOverride ?? Application.persistentDataPath) + "/Screenshots";
            System.IO.Directory.CreateDirectory(folder);
            LastPicture = folder + "/" + DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss-fff") + ".png";
            ScreenCapture.CaptureScreenshot(LastPicture);
            _top.schedule.Execute(() => Say("Picture saved in the Screenshots folder of the game")).StartingIn(300);
        }

        /// <summary>Mouse position in panel units.</summary>
        public Vector2 MousePosition()
        {
            if (Mouse.current == null) return Vector2.zero;
            Vector2 p = Mouse.current.position.ReadValue();
            return RuntimePanelUtils.ScreenToPanel(_root.panel, new Vector2(p.x, Screen.height - p.y));
        }

        /// <summary>Panel position of a point in the world; false when it is behind the camera.</summary>
        public bool ToPanel(Camera camera, Vector3 world, out Vector2 at)
        {
            // By share of the picture, so that it also fits when the camera draws into a texture.
            Vector3 v = camera.WorldToViewportPoint(world);
            Vector2 size = _root.panel.visualTree.layout.size;
            at = new Vector2(v.x * size.x, (1 - v.y) * size.y);
            return Vector3.Dot(camera.transform.forward, world - camera.transform.position) > 0;
        }

        private VisualElement _veil;

        /// <summary>Shows or hides everything that belongs to playing (a great moment is on).</summary>
        public void ShowHud(bool on) => _hudLayer.Show(on);

        /// <summary>Covers the whole picture with a colour; 0 takes it away.</summary>
        public void Veil(Color color, float share)
        {
            if (_veil == null)
            {
                _veil = Ui.Box(_top, "ds-layer");
                _veil.name = "veil";
                _veil.pickingMode = PickingMode.Ignore;
            }
            color.a = share;
            _veil.style.backgroundColor = color;
            _veil.Show(share > 0);
        }

        /// <summary>Shows a short message.</summary>
        public void Say(string text)
        {
            _notice.text = text;
            _notice.Show(true);
            _noticeUntil = Time.unscaledTime + 3;
        }

        /// <summary>Applies and keeps changed settings.</summary>
        public void OnSettingsChanged()
        {
            ApplyTextSize();
            SettingsChanged?.Invoke();
        }

        // The whole UI scales with the text, so no line can outgrow its frame.
        private void ApplyTextSize()
        {
            float scale = Mathf.Clamp((float)Settings.Accessibility.TextScale, 0.8f, 1.2f);
            _panel.referenceResolution = new Vector2Int(Mathf.RoundToInt(1920 / scale), Mathf.RoundToInt(1080 / scale));
        }

        // ------------------------------------------------------------------ item on the cursor

        /// <summary>Takes an item onto the cursor.</summary>
        public void Hold(ItemInstance item)
        {
            Ui.Sound?.Invoke(item != null ? "sfx_ui_item_pickup" : Held != null ? "sfx_ui_item_place" : null);
            Held = item;
            Reagent = null;
            _ghost?.RemoveFromHierarchy();
            _ghost = null;
            HideTooltip();
            if (item == null) return;
            (int w, int h) = Session.Catalog.SizeOf(item);
            _ghost = Ui.Box(_top);
            _ghost.style.position = Position.Absolute;
            _ghost.style.width = w * GridView.Cell;
            _ghost.style.height = h * GridView.Cell;
            _ghost.style.opacity = 0.8f;
            _ghost.Add(Icon.For(item, Session.Db));
        }

        /// <summary>Returns the held item to the inventory, or to the ground when it is full.</summary>
        public void PutBack()
        {
            if (Held == null) return;
            ItemInstance item = Held;
            Hold(null);
            if (!Session.Items.TryPickUp(item)) Host.DropItem(item);
        }

        /// <summary>Drops the held item on the ground.</summary>
        public void DropHeld()
        {
            if (Held == null) return;
            ItemInstance item = Held;
            Hold(null);
            Host.DropItem(item);
        }

        /// <summary>The next item clicked gets this reagent.</summary>
        public void AimReagent(ItemInstance reagent)
        {
            Reagent = reagent;
            Say(Session.Catalog.DisplayName(reagent) + ": click an item");
        }

        /// <summary>Uses the waiting reagent on an item.</summary>
        public void ApplyReagent(ItemInstance target)
        {
            string id = Reagent.DefinitionId;
            CraftResult r = Session.UseReagent(id, target);
            Ui.Sound?.Invoke(r.Success ? "sfx_ui_craft" : "sfx_ui_error");
            if (!r.Success) Say(r.Outcome == CraftOutcome.NothingToDo ? "It would do nothing" : "Does not work: " + Spaced(r.Outcome.ToString()));
            if (Session.Items.Inventory.CountOf(id) == 0 || !r.Success) Reagent = null;
            HideTooltip();
        }

        /// <summary>"NotEnoughWill" as "not enough will".</summary>
        public static string Spaced(string name)
        {
            var s = new System.Text.StringBuilder();
            foreach (char c in name)
            {
                if (char.IsUpper(c) && s.Length > 0) s.Append(' ');
                s.Append(char.ToLowerInvariant(c));
            }
            return s.ToString();
        }

        // ------------------------------------------------------------------ tooltip

        /// <summary>Shows a tooltip beside an element until the mouse leaves it.</summary>
        public void ShowTooltip(VisualElement anchor, Action<VisualElement> fill)
        {
            HideTooltip();
            _tooltipAnchor = anchor;
            _tooltip = Ui.Box(_top, "ds-row");
            _tooltip.name = "tooltip";
            _tooltip.style.position = Position.Absolute;
            _tooltip.style.alignItems = Align.FlexStart;
            _tooltip.style.opacity = 0; // until it is placed
            VisualElement box = TooltipBox(_tooltip);
            fill(box);
        }

        /// <summary>Shows the tooltip of an item, with a comparison and optionally the price.</summary>
        public void ShowItem(VisualElement anchor, ItemInstance item, string price = null)
        {
            ShowTooltip(anchor, box => Fill(box, item, price));
            ItemInstance worn = Worn(item);
            bool compare = Keyboard.current != null && Keyboard.current.shiftKey.isPressed;
            if (worn == null || worn == item || !compare) return;
            VisualElement second = TooltipBox(_tooltip);
            second.style.marginLeft = 8;
            Ui.Label(second, "Worn now", "ds-faint", "ds-centre-text", "ds-small");
            Fill(second, worn, null);
        }

        private ItemInstance Worn(ItemInstance item)
        {
            if (item.Kind != ItemKind.Equipment) return null;
            var slot = Session.Items.Equipment.DefaultSlotFor(item);
            return slot == null ? null : Session.Items.Equipment.Get(slot.Value);
        }

        private void Fill(VisualElement box, ItemInstance item, string price)
        {
            box.Border(Ui.RarityBorder(item));
            Label name = Ui.Label(box, Session.Catalog.DisplayName(item) + (item.StackCount > 1 ? " ×" + item.StackCount : ""), "ds-tooltip-name");
            name.style.color = Ui.RarityColor(item);
            bool details = Keyboard.current != null && Keyboard.current.altKey.isPressed;
            Lines(box, Session.Describer.Describe(item), details);
            List<TextLine> change = Session.Describer.Compare(item);
            if (change.Count > 0)
            {
                Ui.Rule(box);
                Ui.Label(box, "If you wear it", "ds-faint", "ds-small");
                Lines(box, change, details);
            }
            if (price != null) { Ui.Rule(box); Ui.Label(box, price, "ds-amber"); }
        }

        /// <summary>Adds description lines.</summary>
        public static void Lines(VisualElement box, List<TextLine> lines, bool details = false)
        {
            foreach (TextLine l in lines)
            {
                if (l.Tone == TextTone.Divider) { Ui.Rule(box); continue; }
                Label label = Ui.Label(box, details && l.Detail != null ? l.Text + "  (" + l.Detail + ")" : l.Text, Ui.ClassOf(l.Tone));
                if (l.Tone == TextTone.Bonus) label.style.color = Ui.Rgb(0xA9BEE8);
            }
        }

        private static VisualElement TooltipBox(VisualElement parent)
        {
            VisualElement box = Ui.Box(parent, "ds-tooltip");
            box.style.position = Position.Relative;
            box.style.borderLeftWidth = box.style.borderRightWidth = box.style.borderTopWidth = box.style.borderBottomWidth = 1;
            box.Border(Ui.LineDim);
            return box;
        }

        private void PlaceTooltip()
        {
            if (_tooltipAnchor.panel == null) { HideTooltip(); return; }
            Rect a = _tooltipAnchor.worldBound, all = _root.panel.visualTree.worldBound;
            float w = _tooltip.resolvedStyle.width, h = _tooltip.resolvedStyle.height;
            if (float.IsNaN(w) || w <= 0) return;
            float x = a.xMax + 10;
            if (x + w > all.width - 8) x = a.xMin - w - 10;
            _tooltip.style.left = Mathf.Clamp(x, 8, Mathf.Max(8, all.width - w - 8));
            _tooltip.style.top = Mathf.Clamp(a.yMin, 8, Mathf.Max(8, all.height - h - 8));
            _tooltip.style.opacity = 1;
        }

        /// <summary>Hides the tooltip.</summary>
        public void HideTooltip()
        {
            _tooltip?.RemoveFromHierarchy();
            _tooltip = null;
            _tooltipAnchor = null;
        }

        /// <summary>Gives an element a tooltip.</summary>
        public void Hover(VisualElement v, Action<VisualElement> fill)
        {
            v.pickingMode = PickingMode.Position;
            v.RegisterCallback<PointerEnterEvent>(_ => { if (Held == null) ShowTooltip(v, fill); });
            v.RegisterCallback<PointerLeaveEvent>(_ => { if (_tooltipAnchor == v) HideTooltip(); });
        }
    }

    /// <summary>What a scene does for the UI.</summary>
    public interface IUiHost
    {
        /// <summary>Lays an item on the ground beside the player.</summary>
        void DropItem(ItemInstance item);
        /// <summary>Wakes the dead player.</summary>
        void Respawn();
        /// <summary>Saves and returns to the main menu.</summary>
        void SaveAndQuit(bool toDesktop);
        /// <summary>Writes the settings to disk and applies them.</summary>
        void ApplySettings();
        /// <summary>Goes to a known waystone. False when that is not possible.</summary>
        bool TravelTo(string waypointId);
        /// <summary>Starts a saved or new character.</summary>
        void Play(GameLaunch launch);
        /// <summary>The save files.</summary>
        SaveStore Saves { get; }
        /// <summary>The camera that shows the world.</summary>
        Camera WorldCamera { get; }
        /// <summary>Where the player looks.</summary>
        Vector3 PlayerFacing { get; }
        /// <summary>Exits and stairs of the zone.</summary>
        IReadOnlyList<World.Interactable> Ways { get; }
        /// <summary>Why an exit or stair cannot be used, or null.</summary>
        string WhyClosed(World.Interactable way);
        /// <summary>The game data.</summary>
        Core.Data.GameDatabase Db { get; }
        /// <summary>True in the test level, where the pause page offers other classes and levels.</summary>
        bool IsTestLevel { get; }
    }
}

using DrownedStar.Core.Session;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Where a screen sits. Two screens on different sides can be open together.</summary>
    public enum ScreenSide { Left, Right, Full }

    /// <summary>A window or full page. It is built when it opens, so it always shows the present state.</summary>
    public abstract class UiScreen
    {
        /// <summary>The container of this screen.</summary>
        public VisualElement Root { get; private set; }
        /// <summary>The UI it belongs to.</summary>
        protected GameUi Owner { get; private set; }
        /// <summary>The running session (null in the main menu).</summary>
        protected GameSession Session => Owner.Session;

        /// <summary>Where it sits.</summary>
        public virtual ScreenSide Side => ScreenSide.Full;
        /// <summary>True when the world stands still behind it.</summary>
        public virtual bool Pauses => false;
        /// <summary>False for screens that Esc must not close.</summary>
        public virtual bool Dismissable => true;

        /// <summary>Fills the screen.</summary>
        protected abstract void Build(VisualElement root);
        /// <summary>Runs every frame while open.</summary>
        public virtual void Tick() { }
        /// <summary>Runs when it closes.</summary>
        public virtual void OnClosed() { }

        /// <summary>Builds the screen again.</summary>
        public void Rebuild()
        {
            Owner.HideTooltip();
            Root.Clear();
            Build(Root);
        }

        /// <summary>Closes the screen.</summary>
        protected void Close() => Owner.Close(this);

        internal void Attach(GameUi owner, VisualElement layer)
        {
            Owner = owner;
            Root = Ui.Box(layer, "ds-layer");
            Root.name = GetType().Name;
            if (Side == ScreenSide.Full)
            {
                Root.pickingMode = PickingMode.Position; // the world behind a full page takes no clicks
                Root.AddToClassList("ds-centre");
                Root.AddToClassList("ds-dim");
            }
            Build(Root);
        }
    }
}

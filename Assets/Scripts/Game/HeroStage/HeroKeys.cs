using System.Text;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>The small list of keys in the corner. H hides it.</summary>
    [DefaultExecutionOrder(220)]
    [RequireComponent(typeof(HeroStage), typeof(UIDocument))]
    public sealed class HeroKeys : MonoBehaviour
    {
        private static readonly string[] Names = { "Body", "Hands", "Feet", "Belt", "Off hand" };
        private readonly StringBuilder _text = new();
        private HeroStage _stage;
        private Label _label;
        private string _shown;

        /// <summary>The text of the list as it is shown now.</summary>
        public string Text()
        {
            _text.Clear();
            _text.Append("WASD  walk     Shift  run     Space  roll\nLeft mouse  cast     Right mouse  strike\n");
            for (int i = 0; i < _stage.Gear.Slots.Length && i < Names.Length; i++)
                _text.Append(i + 1).Append("  ").Append(Names[i]).Append(": ").Append(_stage.Gear.NameOf(_stage.Gear.Slots[i])).Append('\n');
            _text.Append("0  everything off     9  whole set\nC  close camera, the mouse turns it     Wheel  zoom\nH  hide this list     Esc  free the mouse");
            return _text.ToString();
        }

        private void OnEnable() => Show();

        /// <summary>Puts the list into the panel; again after the panel was exchanged.</summary>
        public void Show()
        {
            _stage = GetComponent<HeroStage>();
            _label?.RemoveFromHierarchy();
            _shown = null;
            _label = new Label { pickingMode = PickingMode.Ignore };
            IStyle s = _label.style;
            s.position = Position.Absolute;
            s.left = 24;
            s.bottom = 20;
            s.fontSize = 17;
            s.whiteSpace = WhiteSpace.Pre;
            s.color = new Color(0.80f, 0.77f, 0.68f, 0.88f);
            s.textShadow = new TextShadow { offset = new Vector2(1, 1), blurRadius = 2, color = new Color(0, 0, 0, 0.85f) };
            VisualElement root = GetComponent<UIDocument>().rootVisualElement;
            if (root == null) return;
            root.pickingMode = PickingMode.Ignore;
            root.Add(_label);
        }

        private void LateUpdate()
        {
            if (_label == null || _stage.Gear == null) return;
            _label.style.display = _stage.ShowKeys ? DisplayStyle.Flex : DisplayStyle.None;
            if (!_stage.ShowKeys) return;
            string now = Text();
            if (now != _shown) _label.text = _shown = now;
        }
    }
}

using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Animation
{
    /// <summary>What the player holds: the equipped weapon, or the thing a Rite needs while it plays.</summary>
    public sealed class HeldProps
    {
        private readonly ViewCatalog _views;
        private readonly Equipment _equipment;
        private readonly GameDatabase _db;
        private readonly Transform _right, _left;
        private readonly Dictionary<string, GameObject> _made = new Dictionary<string, GameObject>();
        private readonly bool _bookOnBelt;
        private string _rightId, _leftId;

        /// <summary>A book is equipped in the off hand.</summary>
        public bool HasBook { get; private set; }

        /// <summary>Finds the hand sockets of a body.</summary>
        public HeldProps(GameObject body, ViewCatalog views, GameSession session)
        {
            _views = views;
            _equipment = session.Items.Equipment;
            _db = session.Db;
            _bookOnBelt = body.GetComponent<HeroStage.HeroWorn>() != null; // she carries it chained to her belt, not in her hand
            foreach (Transform t in body.GetComponentsInChildren<Transform>(true))
            {
                if (t.name == "prop_r") _right = t;
                else if (t.name == "prop_l") _left = t;
            }
        }

        /// <summary>The thing in the right hand, or null.</summary>
        public Transform Right => _rightId != null && _made.TryGetValue("r" + _rightId, out GameObject go) && go != null ? go.transform : null;

        /// <summary>Shows the right things. <paramref name="riteProp"/> replaces the main hand while a Rite uses it.</summary>
        public void Tick(string riteProp)
        {
            string main = ClassOf(EquipmentSlot.MainHand), off = ClassOf(EquipmentSlot.OffHand);
            HasBook = off == "tome";
            if (HasBook && _bookOnBelt) off = null;
            string right = riteProp ?? main;
            Swap(ref _rightId, right, _right, "r");
            Swap(ref _leftId, off ?? (right == "brass_knuckles" ? right : null), _left, "l");
        }

        private string ClassOf(EquipmentSlot slot)
        {
            ItemInstance item = _equipment.Get(slot);
            return item == null ? null : _db.ItemBases.Get(item.DefinitionId).ItemClass;
        }

        private void Swap(ref string now, string wanted, Transform socket, string side)
        {
            if (wanted != null && (socket == null || _views.PropPrefab(wanted) == null)) wanted = null;
            if (now == wanted) return;
            if (now != null) _made[side + now].SetActive(false);
            now = wanted;
            if (now == null) return;
            if (_made.TryGetValue(side + now, out GameObject go)) { go.SetActive(true); return; }
            go = Object.Instantiate(_views.PropPrefab(now), socket, false);
            go.transform.localRotation = Quaternion.identity; // weapons are modelled in the frame of the hand; the model file adds a turn of its own
            if (side == "l" && now == "brass_knuckles") go.transform.localScale = new Vector3(-1, 1, 1);
            Layers.Set(go, Layers.Actors);
            _made[side + now] = go;
        }
    }
}

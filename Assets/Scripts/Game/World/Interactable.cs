using DrownedStar.Core.Data;
using DrownedStar.Game.Animation;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>What happens when the player uses it.</summary>
    public enum InteractKind { Npc, Stash, Lore, Waypoint, Haven, Chest, Exit, QuestItem, Stairs, Meeting, Brazier, Artifact }

    /// <summary>Something in a scene that the interact key or a click uses.</summary>
    public sealed class Interactable : MonoBehaviour
    {
        [SerializeField] private InteractKind kind;
        [SerializeField] private string id;
        [SerializeField] private float range = 2.6f;
        private ActorAnimator _animator;

        /// <summary>What it is.</summary>
        public InteractKind Kind => kind;
        /// <summary>Data id (NPC or lore).</summary>
        public string Id => id;
        /// <summary>Extra text: an exit's name, a container's loot table.</summary>
        public string Label { get; set; }
        /// <summary>True while there is nothing to do with it.</summary>
        public bool Idle { get; set; }
        /// <summary>Reach in metres.</summary>
        public float Range => range;

        /// <summary>Configures it (level builders).</summary>
        public void Configure(InteractKind newKind, string newId, float reach = 2.6f)
        {
            range = reach;
            kind = newKind;
            id = newId;
        }

        /// <summary>Gives an NPC its body.</summary>
        public void Dress(ViewCatalog views)
        {
            if (kind != InteractKind.Npc && kind != InteractKind.Meeting) return;
            GameObject prefab = views.NpcPrefab(id) ?? (kind == InteractKind.Meeting ? views.EnemyPrefab(id) : null);
            if (prefab == null) return;
            GameObject body = Instantiate(prefab, transform.position, transform.rotation, transform);
            _animator = new ActorAnimator(body.GetComponent<Animator>(), views.Clips, ClipLibrary.PeopleSet(id), ClipLibrary.Shared);
        }

        /// <summary>The line shown when it is in reach.</summary>
        public string Prompt(GameDatabase db)
        {
            switch (kind)
            {
                case InteractKind.Npc: return Label ?? "Talk to " + db.Npcs.Get(id).Name;
                case InteractKind.Meeting: return "Speak to " + (db.Npcs.Contains(id) ? db.Npcs.Get(id).Name : db.Enemies.Get(id).Name);
                case InteractKind.Stairs: return Label;
                case InteractKind.Stash: return "Open the stash";
                case InteractKind.Waypoint: return "Touch the waystone";
                case InteractKind.Haven: return "Light the lamp";
                case InteractKind.Chest: return "Open";
                case InteractKind.Brazier: return "Light the brazier";
                case InteractKind.Artifact: return "Touch it";
                case InteractKind.Exit: return Label ?? db.Zones.Get(id).Name;
                case InteractKind.QuestItem: return "Take: " + db.QuestItems.Get(id).Name;
                default: return "Read: " + db.LorePickups.Get(id).Title;
            }
        }

        /// <summary>Makes a body lie still at the end of a clip.</summary>
        public void Lie(string clip) => _pose = new ActionPose { Clip = clip, Key = 1, Progress = 1 };

        private ActionPose _pose;

        private void Update() => _animator?.Tick(Vector3.zero, _pose, Time.deltaTime, false);
        private void OnDestroy() => _animator?.Dispose();
    }
}

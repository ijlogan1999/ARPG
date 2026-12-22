using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// The Tide-Bishop's cavern: the water rises and falls with the fight, the door shuts behind the player, and when he is
    /// dead the fragment goes dark, lamps show the way out and the sea comes back. A zone without these parts has none of it.
    /// </summary>
    public sealed class CisternEffects
    {
        // The dais is a low step, so the water is drawn at less than its true depth and stays below the top of it.
        private const float Drawn = 0.4f, Highest = 0.24f, Dry = -0.12f, FloodHeight = 0.3f, DoorDistance = 17.5f;
        private readonly GameSession _session;
        private readonly List<ArenaPoint> _water, _flood, _door, _star, _lamps;
        private bool _shut;

        /// <summary>Finds the parts and puts them into their state of rest.</summary>
        public CisternEffects(GameSession session, ZoneRuntime zone)
        {
            _session = session;
            _water = new List<ArenaPoint>(zone.Parts("water"));
            _flood = new List<ArenaPoint>(zone.Parts("flood"));
            _door = new List<ArenaPoint>(zone.Parts("door"));
            _star = new List<ArenaPoint>(zone.Parts("fragment"));
            _lamps = new List<ArenaPoint>(zone.Parts("escape"));
        }

        /// <summary>Height above the ground at which marks on it are seen.</summary>
        public float Surface { get; private set; }

        /// <summary>True while the arena is locked.</summary>
        public bool DoorShut => _shut;

        /// <summary>Follows the fight.</summary>
        public void Tick()
        {
            if (_water.Count == 0) return;
            TideBishopBehaviour b = _session.TideBishop;
            bool fight = b != null && b.Agent.Monster.IsAlive && b.Encounter.Started && _session.Player.IsAlive;
            float depth = (float)_session.WaterDepth;
            float y = depth <= 0.001f ? Dry : Mathf.Min(depth * Drawn, Highest);
            Vector3 at = _water[0].transform.position;
            _water[0].transform.position = new Vector3(at.x, y, at.z);
            Show(_water, y > Dry);
            Surface = b != null ? Highest + 0.06f : 0;

            // It shuts once the player is inside, never in front of them.
            if (!fight) _shut = false;
            else if (AiMath.Dist(_session.Player.Position, b.ArenaCenter(b.Agent)) < DoorDistance) _shut = true;
            Show(_door, _shut);

            float reach = b != null ? (float)b.EscapeWaterRadius : 0;
            Show(_flood, reach > 0);
            if (reach > 0)
            {
                Transform f = _flood[0].transform;
                f.position = new Vector3(f.position.x, FloodHeight, f.position.z);
                f.localScale = new Vector3(reach * 2, 1, reach * 2);
            }
            bool over = _session.EndingDue || (b != null && !b.Agent.Monster.IsAlive);
            foreach (ArenaPoint p in _star) foreach (Light l in p.GetComponentsInChildren<Light>(true)) l.enabled = !over;
            Show(_lamps, over);
        }

        private static void Show(List<ArenaPoint> parts, bool on)
        {
            foreach (ArenaPoint p in parts) if (p.gameObject.activeSelf != on) p.gameObject.SetActive(on);
        }
    }
}

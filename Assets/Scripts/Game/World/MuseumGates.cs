using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// The two folding gates of the great skeleton's room. The one before the research room ("gate_out") is shut while it is
    /// awake; the one to the long gallery ("gate_in") falls shut once both are inside. Both open when either is dead.
    /// </summary>
    public sealed class MuseumGates
    {
        private const float Inside = 1.6f, FallSeconds = 0.35f, Height = 3.1f;
        private readonly GameSession _session;
        private readonly List<ArenaPoint> _in, _out;
        private bool _shutIn, _shutOut;

        /// <summary>Finds the gates and opens them.</summary>
        public MuseumGates(GameSession session, ZoneRuntime zone)
        {
            _session = session;
            _in = new List<ArenaPoint>(zone.Parts("gate_in"));
            _out = new List<ArenaPoint>(zone.Parts("gate_out"));
            foreach (ArenaPoint p in _in) p.gameObject.SetActive(false);
            foreach (ArenaPoint p in _out) p.gameObject.SetActive(false);
        }

        /// <summary>True while the way to the research room is barred.</summary>
        public bool OutShut => _shutOut;
        /// <summary>True while the player is locked in.</summary>
        public bool InShut => _shutIn;

        /// <summary>Follows the fight.</summary>
        public void Tick()
        {
            if (_in.Count == 0 || _out.Count == 0) return;
            var b = _session.Boss?.Behaviour as GreatSkeletonBehaviour;
            bool fight = b != null && b.IsAwake && _session.Player.IsAlive;
            Vector3 gate = _in[0].transform.position, player = _session.Player.Position.ToUnity();
            // The room lies west of the gallery gate and north of the other one.
            bool inRoom = player.x < gate.x - Inside && player.z > _out[0].transform.position.z + Inside;
            bool bossIn = b != null && b.Agent.Position.X < gate.x - Inside;
            Set(ref _shutOut, fight && (_shutOut || inRoom || player.x > gate.x), _out);
            Set(ref _shutIn, fight && (_shutIn || (inRoom && bossIn)), _in);
            Fall(_out);
            Fall(_in);
        }

        private void Set(ref bool shut, bool want, List<ArenaPoint> gate)
        {
            if (shut == want) return;
            shut = want;
            foreach (ArenaPoint p in gate)
            {
                Vector3 at = p.transform.position;
                p.transform.position = new Vector3(at.x, want ? Height : 0, at.z);
                p.GetComponentInChildren<UnityEngine.AI.NavMeshObstacle>(true).enabled = want;
                p.gameObject.SetActive(want);
            }
        }

        // It comes down from the lintel.
        private static void Fall(List<ArenaPoint> gate)
        {
            foreach (ArenaPoint p in gate)
            {
                Vector3 at = p.transform.position;
                if (p.gameObject.activeSelf && at.y > 0) p.transform.position = new Vector3(at.x, Mathf.Max(0, at.y - Height / FallSeconds * Time.deltaTime), at.z);
            }
        }
    }
}

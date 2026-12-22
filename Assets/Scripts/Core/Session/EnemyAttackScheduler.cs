using System.Collections.Generic;
using DrownedStar.Core.AI;

namespace DrownedStar.Core.Session
{
    /// <summary>Holds enemy attack requests until their impact time, then resolves them through the session.</summary>
    public sealed class EnemyAttackScheduler
    {
        private struct Pending
        {
            public double At;
            public AttackRequest Request;
        }

        private readonly GameSession _session;
        private readonly List<Pending> _pending = new List<Pending>();

        /// <summary>Creates the scheduler for a session.</summary>
        public EnemyAttackScheduler(GameSession session) { _session = session; }

        /// <summary>Enemy hits that landed on the player.</summary>
        public int HitsLanded { get; private set; }

        /// <summary>Raised at the impact of every attack, hit or miss.</summary>
        public event System.Action<AttackRequest> Impact;

        /// <summary>Takes the director's requests of this tick and resolves everything that is due.</summary>
        public void Tick()
        {
            AiDirector director = _session.Director;
            foreach (AttackRequest r in director.Attacks) _pending.Add(new Pending { At = director.Time + r.ImpactDelay, Request = r });
            for (int i = 0; i < _pending.Count;)
            {
                if (_pending[i].At > director.Time + 1e-9) { i++; continue; }
                AttackRequest due = _pending[i].Request;
                _pending.RemoveAt(i);
                Impact?.Invoke(due);
                if (_session.ResolveEnemyAttack(due)) HitsLanded++;
            }
        }
    }
}

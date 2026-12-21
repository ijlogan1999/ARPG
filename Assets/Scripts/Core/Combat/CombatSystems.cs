using DrownedStar.Core.Data;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Builds and wires the combat systems: a <see cref="DamagePipeline"/> whose surviving hits feed an
    /// <see cref="AilmentSystem"/> that ticks its DoTs back through the pipeline. Pass a forked "combat" RNG stream.
    /// </summary>
    public sealed class CombatSystems
    {
        /// <summary>The damage pipeline.</summary>
        public DamagePipeline Pipeline { get; }

        /// <summary>The ailment system.</summary>
        public AilmentSystem Ailments { get; }

        /// <summary>Creates and wires both systems.</summary>
        public CombatSystems(GameDatabase db, IRandom rng, IEventBus bus)
        {
            Pipeline = new DamagePipeline(db, rng, bus);
            Ailments = new AilmentSystem(db, rng, bus, Pipeline);
            Pipeline.Ailments = Ailments;
        }

        /// <summary>Advances ailments (DoT ticks, timers). Call once per simulation step.</summary>
        public void Tick(double deltaSeconds) => Ailments.Tick(deltaSeconds);
    }
}

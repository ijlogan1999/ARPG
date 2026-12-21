using DrownedStar.Core.Events;

namespace DrownedStar.Core.World
{
    /// <summary>The player entered a zone.</summary>
    public readonly struct OnZoneEntered : IGameEvent
    {
        /// <summary>Zone id.</summary>
        public readonly string ZoneId;
        /// <summary>Zone left (null at new game).</summary>
        public readonly string FromZoneId;
        /// <summary>True on the first visit.</summary>
        public readonly bool FirstVisit;

        /// <summary>Creates the event.</summary>
        public OnZoneEntered(string zoneId, string fromZoneId, bool firstVisit) { ZoneId = zoneId; FromZoneId = fromZoneId; FirstVisit = firstVisit; }
    }

    /// <summary>The player reached a location: a submap or a quest marker (zones.json ids), fired by trigger volumes.</summary>
    public readonly struct OnLocationReached : IGameEvent
    {
        /// <summary>Submap or quest-marker id.</summary>
        public readonly string LocationId;

        /// <summary>Creates the event.</summary>
        public OnLocationReached(string locationId) { LocationId = locationId; }
    }

    /// <summary>A waypoint was discovered or unlocked.</summary>
    public readonly struct OnWaypointDiscovered : IGameEvent
    {
        /// <summary>Waypoint id.</summary>
        public readonly string WaypointId;

        /// <summary>Creates the event.</summary>
        public OnWaypointDiscovered(string waypointId) { WaypointId = waypointId; }
    }

    /// <summary>A safe haven lamp was relit.</summary>
    public readonly struct OnHavenLit : IGameEvent
    {
        /// <summary>Haven id.</summary>
        public readonly string HavenId;

        /// <summary>Creates the event.</summary>
        public OnHavenLit(string havenId) { HavenId = havenId; }
    }

    /// <summary>A lore pickup was read. <see cref="SanityCost"/> is non-zero only on the first read of a forbidden text (DN24).</summary>
    public readonly struct OnLoreRead : IGameEvent
    {
        /// <summary>Lore id.</summary>
        public readonly string LoreId;
        /// <summary>Sanity lost (before sanity resistance), 0 on re-reads.</summary>
        public readonly double SanityCost;
        /// <summary>True on the first read.</summary>
        public readonly bool FirstRead;

        /// <summary>Creates the event.</summary>
        public OnLoreRead(string loreId, double sanityCost, bool firstRead) { LoreId = loreId; SanityCost = sanityCost; FirstRead = firstRead; }
    }

    /// <summary>An Unseen spawn point was cleared (its Unseen enemies killed).</summary>
    public readonly struct OnUnseenPointCleared : IGameEvent
    {
        /// <summary>Unseen point id (zones.json unseen_points).</summary>
        public readonly string PointId;

        /// <summary>Creates the event.</summary>
        public OnUnseenPointCleared(string pointId) { PointId = pointId; }
    }

    /// <summary>A feature (e.g. <c>stash</c>) was unlocked.</summary>
    public readonly struct OnFeatureUnlocked : IGameEvent
    {
        /// <summary>Feature id.</summary>
        public readonly string FeatureId;

        /// <summary>Creates the event.</summary>
        public OnFeatureUnlocked(string featureId) { FeatureId = featureId; }
    }
}

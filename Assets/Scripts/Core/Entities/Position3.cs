namespace DrownedStar.Core.Entities
{
    /// <summary>
    /// An engine-free world position in metres (Unity axes: x east, y up, z north). The Unity layer converts
    /// to and from <c>Vector3</c>; Core never references UnityEngine.
    /// </summary>
    public readonly struct Position3
    {
        /// <summary>East.</summary>
        public readonly float X;
        /// <summary>Up.</summary>
        public readonly float Y;
        /// <summary>North.</summary>
        public readonly float Z;

        /// <summary>Creates a position.</summary>
        public Position3(float x, float y, float z) { X = x; Y = y; Z = z; }

        /// <summary>Distance on the ground plane (ignores Y).</summary>
        public float GroundDistance(Position3 other)
        {
            float dx = X - other.X, dz = Z - other.Z;
            return (float)System.Math.Sqrt(dx * dx + dz * dz);
        }

        /// <inheritdoc/>
        public override string ToString() => "(" + X + ", " + Y + ", " + Z + ")";
    }
}

using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>How deep the stones lie under the puddles, so that she stands in the water and not on it. Where there is no such yard the ground is flat.</summary>
    public sealed class HeroGround : MonoBehaviour
    {
        [SerializeField, Tooltip("Black: level ground, white: the deepest place. Readable, seen from above")] private Texture2D depth;
        [SerializeField, Tooltip("Metres the picture covers")] private float size = 40;
        [SerializeField, Tooltip("Metres down where it is white")] private float deep = 0.046f;
        [SerializeField, Tooltip("Height of the water")] private float water = -0.007f;

        private static HeroGround _yard;

        /// <summary>The picture of the depth, or none.</summary>
        public static Texture Map => _yard != null ? _yard.depth : null;
        /// <summary>x: metres the picture covers, y: height of the water.</summary>
        public static Vector4 Measure => _yard != null ? new Vector4(_yard.size, _yard.water, 0, 0) : new Vector4(1, -1000, 0, 0);

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Texture2D picture) => depth = picture;

        /// <summary>Height of the stones at this place, or <paramref name="flat"/> where nobody has measured them.</summary>
        public static float Level(Vector3 at, float flat) => _yard != null && _yard.depth != null ? -_yard.deep * _yard.Share(at) : flat;

        /// <summary>Metres of water over the stones at this place, 0 where it is dry.</summary>
        public static float Water(Vector3 at) => _yard != null && _yard.depth != null ? Mathf.Max(0, _yard.water + _yard.deep * _yard.Share(at)) : 0;

        private float Share(Vector3 at)
        {
            float u = at.x / size + 0.5f, v = at.z / size + 0.5f;
            return u < 0 || u > 1 || v < 0 || v > 1 ? 0 : depth.GetPixelBilinear(u, v).r;
        }

        private void OnEnable() => _yard = this;
        private void OnDisable() { if (_yard == this) _yard = null; }
    }
}

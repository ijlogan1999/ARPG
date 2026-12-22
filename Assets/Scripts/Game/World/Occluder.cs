using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace DrownedStar.Game.World
{
    /// <summary>A tall set piece that is not drawn (its shadow stays) while it stands between the camera and the player.</summary>
    public sealed class Occluder : MonoBehaviour
    {
        private const float Margin = 0.6f;
        private static readonly List<Occluder> Active = new List<Occluder>();
        private Renderer[] _renderers;
        private Bounds _bounds;
        private bool _hidden;

        private void Awake()
        {
            _renderers = GetComponentsInChildren<Renderer>();
            _bounds = _renderers.Length > 0 ? _renderers[0].bounds : new Bounds(transform.position, Vector3.zero);
            foreach (Renderer r in _renderers) _bounds.Encapsulate(r.bounds);
            _bounds.Expand(Margin);
        }

        private void OnEnable() => Active.Add(this);
        private void OnDisable() => Active.Remove(this);

        /// <summary>Hides what covers <paramref name="target"/> and shows the rest.</summary>
        public static void Tick(Vector3 camera, Vector3 target)
        {
            Vector3 to = target - camera;
            var ray = new Ray(camera, to);
            foreach (Occluder o in Active) o.SetHidden(o._bounds.IntersectRay(ray, out float d) && d < to.magnitude);
        }

        private void SetHidden(bool hidden)
        {
            if (hidden == _hidden) return;
            _hidden = hidden;
            foreach (Renderer r in _renderers) r.shadowCastingMode = hidden ? ShadowCastingMode.ShadowsOnly : ShadowCastingMode.On;
        }
    }
}

using System;
using DrownedStar.Core.Sanity;
using UnityEngine;
using UnityEngine.Rendering;

namespace DrownedStar.Game.Vfx
{
    /// <summary>Lets the picture follow the player's Sanity (constants.json <c>sanity.distortion_levels</c>).</summary>
    public sealed class SanityVision : IDisposable
    {
        private const float FadeSeconds = 1.5f, FlashSeconds = 0.35f;
        private readonly SanitySystem _sanity;
        private readonly SanityDistortion _picture;
        private readonly VolumeProfile _profile;
        private Vector4 _now;
        private float _untilFlash = -1, _flash;

        /// <summary>Creates the volume.</summary>
        public SanityVision(SanitySystem sanity, Transform parent)
        {
            _sanity = sanity;
            SanityDistortion.Register();
            _profile = ScriptableObject.CreateInstance<VolumeProfile>();
            _picture = _profile.Add<SanityDistortion>(true);
            var volume = new GameObject("Sanity").AddComponent<Volume>();
            volume.transform.SetParent(parent, false);
            volume.isGlobal = true;
            volume.priority = 10;
            volume.sharedProfile = _profile;
        }

        /// <summary>Vignette, chromatic, grain, wave as shown now.</summary>
        public Vector4 Weights => _now;
        /// <summary>Flashes of the Hue so far.</summary>
        public int Flashes { get; private set; }

        /// <summary>Follows the mind.</summary>
        public void Tick(float dt)
        {
            DistortionWeights w = _sanity.GetDistortionWeights();
            _now = Vector4.MoveTowards(_now, new Vector4((float)w.Vignette, (float)w.Chromatic, (float)w.Grain, (float)w.Wave), dt / FadeSeconds);
            if (!w.HueFlash) _untilFlash = -1;
            else if (_untilFlash < 0) _untilFlash = UnityEngine.Random.Range((float)w.HueFlashMinInterval, (float)w.HueFlashMaxInterval);
            else if ((_untilFlash -= dt) <= 0) { _untilFlash = -1; _flash = FlashSeconds; Flashes++; }
            _flash = Mathf.Max(0, _flash - dt);
            _picture.weights.value = _now;
            _picture.flash.value = 0.55f * Mathf.Sin(Mathf.PI * _flash / FlashSeconds);
        }

        /// <summary>Removes what it made.</summary>
        public void Dispose()
        {
            UnityEngine.Object.Destroy(_picture);
            UnityEngine.Object.Destroy(_profile);
        }
    }
}

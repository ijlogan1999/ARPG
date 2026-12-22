using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.Vfx
{
    /// <summary>What a burst of particles is made of.</summary>
    public enum Stuff
    {
        /// <summary>Hot streaks that fall.</summary>
        Sparks,
        /// <summary>Glowing dots that rise.</summary>
        Embers,
        /// <summary>Tongues of fire.</summary>
        Flame,
        /// <summary>Grey smoke that lingers.</summary>
        Smoke,
        /// <summary>Dust from the ground.</summary>
        Dust,
        /// <summary>Dark drops of blood.</summary>
        Blood,
        /// <summary>Black drops from things that are not alive.</summary>
        Ichor,
        /// <summary>Sea water.</summary>
        Water,
        /// <summary>Frost crystals.</summary>
        Frost,
        /// <summary>Glass, paper, wood: sharp pieces, tinted.</summary>
        Shards,
        /// <summary>Signs in ash black.</summary>
        AshLetters,
        /// <summary>Signs in the Hue.</summary>
        HueLetters,
        /// <summary>Motes of the Hue that rise.</summary>
        HueMotes,
        /// <summary>Pale gold motes.</summary>
        Gold,
        /// <summary>Short crooked arcs.</summary>
        Arcs,
        /// <summary>A round glow that is gone at once.</summary>
        Flash,
        /// <summary>The same in the Hue.</summary>
        HueFlash,
        /// <summary>A star-shaped glint.</summary>
        Glint,
        /// <summary>A ring on the ground that grows.</summary>
        Ring,
        /// <summary>The same in the Hue.</summary>
        HueRing,
        /// <summary>Ripples on the ground.</summary>
        Ripple,
        /// <summary>A burnt place that fades.</summary>
        Scorch,
        /// <summary>Cracks in the ground that fade.</summary>
        Cracks,
        /// <summary>A circle of signs on the ground.</summary>
        Circle,
        /// <summary>Drops on the ground that fade.</summary>
        Stain,
    }

    /// <summary>
    /// All particles of a scene: one particle system per kind of stuff, from which every effect emits. Nothing is created or
    /// destroyed during play. Also keeps a few lights for flashes.
    /// </summary>
    public sealed class Particles
    {
        private sealed class Kind
        {
            public ParticleSystem System;
            public float Size, SizeSpread, Life, LifeSpread, Speed;
            public Color Color;
            public bool Flat;
        }

        private sealed class Spark
        {
            public Light Light;
            public float Left, Seconds, Candela;
        }

        private const int Tiles = 4;
        private const float NightExposure = 3.4f;
        private Exposure _exposure;
        private readonly Dictionary<Stuff, Kind> _kinds = new Dictionary<Stuff, Kind>();
        private readonly List<Spark> _flares = new List<Spark>();
        private readonly Transform _root;
        private readonly EffectSet _set;

        /// <summary>Creates the systems.</summary>
        public Particles(EffectSet set, Transform parent)
        {
            _set = set;
            _root = new GameObject("Particles").transform;
            _root.SetParent(parent, false);
            // Stuff, tiles of the atlas, size, life, speed, upward pull, how it changes.
            Make(Stuff.Sparks, set.Add, 2, 1, 0.055f, 0.35f, 7, -14, new Color(3, 1.7f, 0.6f), stretch: 0.035f);
            Make(Stuff.Embers, set.Add, 0, 1, 0.09f, 1.3f, 1.4f, 1.1f, new Color(3, 1.05f, 0.25f), wander: 0.8f);
            Make(Stuff.Flame, set.Add, 10, 1, 0.75f, 0.5f, 0.9f, 3, new Color(1.9f, 0.75f, 0.18f, 0.8f), end: 0.25f, upright: true);
            Make(Stuff.Smoke, set.Cover, 1, 1, 0.8f, 1.6f, 0.8f, 0.5f, new Color(0.42f, 0.4f, 0.38f, 0.32f), end: 2.4f, turn: 40);
            Make(Stuff.Dust, set.Cover, 1, 1, 0.55f, 0.8f, 1.9f, -0.4f, new Color(0.5f, 0.45f, 0.38f, 0.34f), end: 2, turn: 60, drag: 3);
            Make(Stuff.Blood, set.Cover, 6, 1, 0.17f, 0.45f, 3.4f, -11, new Color(0.42f, 0.04f, 0.035f, 1), end: 1.3f, turn: 200);
            Make(Stuff.Ichor, set.Cover, 6, 1, 0.19f, 0.55f, 3, -9, new Color(0.02f, 0.035f, 0.032f, 1), end: 1.3f, turn: 200);
            Make(Stuff.Water, set.Cover, 6, 1, 0.21f, 0.7f, 4.6f, -11, new Color(0.62f, 0.74f, 0.73f, 0.7f), end: 1.5f, turn: 120);
            Make(Stuff.Frost, set.Add, 11, 1, 0.24f, 0.8f, 1.5f, -0.7f, new Color(0.75f, 1.1f, 1.4f, 0.9f), turn: 60, drag: 2);
            Make(Stuff.Shards, set.Cover, 7, 1, 0.16f, 0.7f, 4, -11, new Color(0.6f, 0.62f, 0.6f, 1), turn: 500);
            Make(Stuff.AshLetters, set.Cover, 3, 3, 0.17f, 0.9f, 1.3f, 0.2f, new Color(0.02f, 0.02f, 0.02f, 1), turn: 90, drag: 2.5f);
            Make(Stuff.HueLetters, set.Hue, 3, 3, 0.2f, 0.9f, 0.9f, 0.5f, new Color(1.5f, 1.5f, 1.5f, 1), turn: 60, drag: 2);
            Make(Stuff.HueMotes, set.Hue, 0, 1, 0.13f, 1.1f, 1.2f, 1, new Color(1.7f, 1.7f, 1.7f, 1), wander: 1);
            Make(Stuff.Gold, set.Add, 0, 1, 0.1f, 1, 0.8f, 0.5f, new Color(1.8f, 1.35f, 0.6f, 1), wander: 0.5f);
            Make(Stuff.Arcs, set.Add, 9, 1, 0.8f, 0.1f, 0.3f, 0, new Color(1.7f, 1.9f, 3, 1), end: 1.2f);
            Make(Stuff.Flash, set.Add, 0, 1, 1.1f, 0.09f, 0, 0, new Color(3, 2.1f, 1.1f, 1), end: 0.5f);
            Make(Stuff.HueFlash, set.Hue, 0, 1, 1.2f, 0.14f, 0, 0, new Color(2.2f, 2.2f, 2.2f, 1), end: 0.5f);
            Make(Stuff.Glint, set.Add, 11, 1, 0.7f, 0.25f, 0, 0, new Color(2, 1.9f, 1.6f, 1), end: 0.3f, turn: 90);
            Make(Stuff.Ring, set.Add, 8, 1, 1, 0.45f, 0, 0, new Color(1.6f, 1.4f, 1, 1), start: 0.15f, end: 1, flat: true);
            Make(Stuff.HueRing, set.Hue, 8, 1, 1, 0.5f, 0, 0, new Color(1.4f, 1.4f, 1.4f, 1), start: 0.15f, end: 1, flat: true);
            Make(Stuff.Ripple, set.Add, 12, 1, 1, 0.9f, 0, 0, new Color(0.6f, 0.8f, 0.8f, 0.8f), start: 0.3f, end: 1, flat: true);
            Make(Stuff.Scorch, set.Cover, 13, 1, 1, 5, 0, 0, new Color(0.01f, 0.008f, 0.007f, 0.7f), end: 1, flat: true);
            Make(Stuff.Cracks, set.Cover, 9, 1, 1, 4, 0, 0, new Color(0.01f, 0.01f, 0.01f, 0.9f), end: 1, flat: true);
            Make(Stuff.Circle, set.Add, 15, 1, 1, 1.2f, 0, 0, new Color(1.6f, 1.45f, 1.05f, 1), end: 1, flat: true, turn: 25);
            Make(Stuff.Stain, set.Cover, 6, 1, 1, 7, 0, 0, new Color(0.09f, 0.008f, 0.006f, 0.75f), end: 1, flat: true);
            for (int i = 0; i < 6; i++)
            {
                var l = new GameObject("Flash " + i).AddComponent<Light>();
                l.transform.SetParent(_root, false);
                l.type = LightType.Point;
                l.gameObject.AddComponent<HDAdditionalLightData>();
                l.shadows = LightShadows.None;
                l.enabled = false;
                _flares.Add(new Spark { Light = l });
            }
        }

        /// <summary>No sudden lights (settings: reduce flashing).</summary>
        public bool Gentle { get; set; }
        /// <summary>Particles sent out so far (tests).</summary>
        public int Emitted { get; private set; }
        /// <summary>Particles alive.</summary>
        public int Alive { get { int n = 0; foreach (Kind k in _kinds.Values) n += k.System.particleCount; return n; } }

        private void Make(Stuff stuff, Material material, int tile, int tiles, float size, float life, float speed, float up, Color color,
            float start = 1, float end = 0.6f, float turn = 0, float drag = 0, float stretch = 0, float wander = 0, bool flat = false, bool upright = false)
        {
            var go = new GameObject(stuff.ToString());
            go.transform.SetParent(_root, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop();
            ParticleSystem.MainModule main = ps.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.playOnAwake = false;
            main.maxParticles = flat ? 80 : 400;
            main.gravityModifier = 0;
            main.startSpeed = 0;
            ParticleSystem.EmissionModule emission = ps.emission;
            emission.enabled = false;
            ParticleSystem.ShapeModule shape = ps.shape;
            shape.enabled = false;
            ParticleSystem.ForceOverLifetimeModule force = ps.forceOverLifetime;
            force.enabled = up != 0;
            force.space = ParticleSystemSimulationSpace.World;
            force.y = up;
            ParticleSystem.LimitVelocityOverLifetimeModule limit = ps.limitVelocityOverLifetime;
            limit.enabled = drag > 0;
            limit.drag = drag;
            limit.limit = 100;
            ParticleSystem.NoiseModule noise = ps.noise;
            noise.enabled = wander > 0;
            noise.strength = wander;
            noise.frequency = 0.7f;
            ParticleSystem.SizeOverLifetimeModule growth = ps.sizeOverLifetime;
            growth.enabled = true;
            growth.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, start, 0, (end - start) * 2), new Keyframe(1, end, 0, 0)));
            ParticleSystem.RotationOverLifetimeModule rotation = ps.rotationOverLifetime;
            rotation.enabled = turn != 0;
            rotation.z = new ParticleSystem.MinMaxCurve(-turn * Mathf.Deg2Rad, turn * Mathf.Deg2Rad);
            ParticleSystem.ColorOverLifetimeModule fade = ps.colorOverLifetime;
            fade.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                new[] { new GradientAlphaKey(material == _set.Cover && !flat ? 0.6f : 1, 0), new GradientAlphaKey(1, 0.12f), new GradientAlphaKey(flat ? 0.9f : 0.75f, 0.5f), new GradientAlphaKey(0, 1) });
            fade.color = g;
            ParticleSystem.TextureSheetAnimationModule sheet = ps.textureSheetAnimation;
            sheet.enabled = true;
            sheet.numTilesX = sheet.numTilesY = Tiles;
            sheet.animation = ParticleSystemAnimationType.WholeSheet;
            float all = Tiles * Tiles;
            sheet.startFrame = tiles > 1 ? new ParticleSystem.MinMaxCurve((tile + 0.05f) / all, (tile + tiles - 0.05f) / all) : new ParticleSystem.MinMaxCurve((tile + 0.5f) / all);
            sheet.frameOverTime = 0;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = material;
            var block = new MaterialPropertyBlock();
            block.SetFloat("_Glow", Mathf.Max(1, color.maxColorComponent)); // vertex colours end at 1
            r.SetPropertyBlock(block);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.maxParticleSize = 5;
            r.sortingFudge = flat ? 50 : 0;
            r.renderMode = flat ? ParticleSystemRenderMode.HorizontalBillboard : stretch > 0 ? ParticleSystemRenderMode.Stretch : upright ? ParticleSystemRenderMode.VerticalBillboard : ParticleSystemRenderMode.Billboard;
            r.velocityScale = stretch;
            r.lengthScale = 1;
            ps.Play();
            _kinds[stuff] = new Kind { System = ps, Size = size, SizeSpread = flat ? 0 : 0.45f, Life = life, LifeSpread = flat ? 0 : 0.35f, Speed = speed, Color = color, Flat = flat };
        }

        /// <summary>
        /// Sends out particles. With a direction they fly mostly that way, without one to all sides and a little upwards. For
        /// marks on the ground <paramref name="scale"/> is the diameter in metres.
        /// </summary>
        public void Burst(Stuff stuff, Vector3 at, int count = 1, Vector3 direction = default, float scale = 1, float speed = 1, float radius = 0, Color? tint = null, float life = 1)
        {
            Kind k = _kinds[stuff];
            bool aimed = direction.sqrMagnitude > 1e-4f;
            if (aimed) direction.Normalize();
            if (k.Flat) at.y += 0.045f;
            for (int i = 0; i < count; i++)
            {
                Vector3 any = Random.onUnitSphere;
                Vector3 way = aimed ? (direction + any * 0.45f).normalized : new Vector3(any.x, Mathf.Abs(any.y) * 0.8f + 0.15f, any.z);
                Vector2 off = radius > 0 ? Random.insideUnitCircle * radius : Vector2.zero;
                Color c = tint ?? k.Color;
                if (tint.HasValue) c.a *= k.Color.a;
                var p = new ParticleSystem.EmitParams
                {
                    position = at + new Vector3(off.x, 0, off.y),
                    velocity = way * (k.Speed * speed * Random.Range(0.45f, 1.15f)),
                    startSize = k.Size * scale * Random.Range(1 - k.SizeSpread, 1 + k.SizeSpread),
                    startLifetime = k.Life * life * Random.Range(1 - k.LifeSpread, 1 + k.LifeSpread),
                    rotation = k.Flat || stuff == Stuff.Smoke || stuff == Stuff.Dust || stuff == Stuff.Arcs ? Random.Range(0, 360f) : 0,
                };
                float bright = Mathf.Max(1, c.maxColorComponent);
                p.startColor = new Color(c.r / bright, c.g / bright, c.b / bright, Mathf.Clamp01(c.a));
                k.System.Emit(p, 1);
            }
            Emitted += count;
        }

        /// <summary>A short light.</summary>
        public void Flare(Vector3 at, Color color, float candela, float range, float seconds)
        {
            if (_exposure == null) _exposure = UnityEngine.Rendering.VolumeManager.instance.stack?.GetComponent<Exposure>();
            // Bright zones need brighter flashes: the numbers are meant for the night of the harbour.
            candela *= Mathf.Pow(2, (_exposure != null ? Mathf.Max(0, _exposure.fixedExposure.value - NightExposure) : 0) * 0.7f);
            if (Gentle) { candela *= 0.3f; seconds *= 2.5f; }
            Spark best = _flares[0];
            foreach (Spark f in _flares) if (f.Left < best.Left) best = f;
            best.Light.transform.position = at;
            best.Light.color = color;
            best.Light.range = range;
            best.Left = best.Seconds = seconds;
            best.Candela = candela;
            best.Light.intensity = candela;
            best.Light.enabled = true;
        }

        /// <summary>Fades the lights.</summary>
        public void Tick(float dt)
        {
            foreach (Spark f in _flares)
            {
                if (f.Left <= 0) continue;
                f.Left -= dt;
                if (f.Left <= 0) { f.Light.enabled = false; continue; }
                f.Light.intensity = f.Candela * f.Left / f.Seconds;
            }
        }
    }
}

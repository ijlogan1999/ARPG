using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Player;
using DrownedStar.Game.Vfx;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>
    /// What each class shows on its body: pages circling the Scholar (Marginalia), candles circling the Zealot (Fervour), and
    /// what leaves the muzzle of a gun.
    /// </summary>
    public sealed class ClassEffects
    {
        private const float PageHeight = 1.35f, CandleHeight = 0.16f, FervourPerFlame = 20, FlameStep = 0.09f;
        private static readonly Color Paper = new Color(0.72f, 0.65f, 0.48f), Wax = new Color(0.8f, 0.74f, 0.6f), GunLight = new Color(1, 0.72f, 0.4f);
        private readonly GameSession _session;
        private readonly PlayerView _player;
        private readonly Particles _particles;
        private readonly List<GameObject> _marks = new List<GameObject>();
        private readonly bool _pages;
        private float _turn, _flame;

        /// <summary>Creates the shapes of the session's class.</summary>
        public ClassEffects(Transform root, EffectSet set, GameSession session, PlayerView player, Particles particles)
        {
            _session = session;
            _player = player;
            _particles = particles;
            _pages = session.Skills.Marginalia != null;
            int count = _pages ? 6 : session.Skills.Fervour != null ? Mathf.CeilToInt((float)session.Skills.Fervour.Max / FervourPerFlame) : 0;
            for (int i = 0; i < count; i++)
            {
                GameObject mark = _pages ? RiteEffects.Solid(PrimitiveType.Cube, "Marginalia", Paper, new Vector3(0.16f, 0.22f, 0.012f), root, set.Paper)
                    : RiteEffects.Solid(PrimitiveType.Cylinder, "Fervour", Wax, new Vector3(0.07f, 0.09f, 0.07f), root, set.Paper);
                if (_pages)
                    for (int line = 0; line < 3; line++) // lines of writing in a colour ink does not have
                    {
                        GameObject ink = RiteEffects.Solid(PrimitiveType.Cube, "Line", Color.white, new Vector3(0.7f - 0.15f * line, 0.07f, 1.6f), mark.transform, set.HueSolid);
                        ink.transform.localPosition = new Vector3(-0.04f * line, 0.24f - 0.22f * line, 0);
                    }
                mark.SetActive(false);
                _marks.Add(mark);
            }
        }

        /// <summary>Number of pages or candles shown.</summary>
        public int Marks { get; private set; }
        /// <summary>Muzzle flashes shown so far.</summary>
        public int Flashes { get; private set; }

        /// <summary>A Rite struck: guns flash, and a spell leaves the hand.</summary>
        public void OnUse(SkillActivation use)
        {
            Vector3 forward = _player.transform.forward;
            if (use.Skill.RoundsPerUse <= 0)
            {
                if (!_pages) return;
                Vector3 hand = _player.transform.position + Vector3.up * 1.25f + forward * 0.6f;
                _particles.Burst(Stuff.HueLetters, hand, 3, forward, 0.8f, 0.8f);
                _particles.Burst(Stuff.HueFlash, hand, scale: 0.45f);
                return;
            }
            Transform gun = _player.Props.Right;
            Vector3 at = (gun != null ? gun.position + forward * MuzzleReach(gun) : _player.transform.position + Vector3.up * 1.3f + forward * 0.8f) + forward * 0.1f;
            bool big = use.Skill.Rite.Use.WeaponProp == "shotgun";
            _particles.Burst(Stuff.Flash, at, scale: big ? 1.1f : 0.5f);
            _particles.Burst(Stuff.Flame, at, big ? 4 : 1, forward, big ? 0.5f : 0.3f, 2, life: 0.25f);
            _particles.Burst(Stuff.Sparks, at, big ? 9 : 3, forward, 0.8f);
            _particles.Burst(Stuff.Smoke, at, big ? 4 : 1, forward, big ? 0.6f : 0.35f, 1, life: 0.6f);
            _particles.Flare(at + Vector3.up * 0.2f, GunLight, big ? 1600 : 700, big ? 9 : 6, 0.07f);
            Flashes++;
        }

        private static float MuzzleReach(Transform gun)
        {
            var r = gun.GetComponentInChildren<Renderer>();
            return r == null ? 0.2f : r.localBounds.max.magnitude * 0.9f;
        }

        /// <summary>Moves the shapes with the body.</summary>
        public void Tick(float dt)
        {
            SkillRuntime k = _session.Skills;
            Marks = _pages ? k.Marginalia.Stacks : k.Fervour != null ? Mathf.FloorToInt((float)k.Fervour.Value / FervourPerFlame) : 0;
            if (!_session.Player.IsAlive) Marks = 0;
            // The Scholar is strongest close to the edge: the pages grow and circle faster as Sanity runs out.
            float strain = _pages ? 1 - Mathf.Clamp01((float)_session.Player.Sanity.Current / 100) : 0;
            _turn += dt * ((_pages ? 70 : 40) + 160 * strain);
            Vector3 centre = _player.transform.position;
            bool burn = !_pages && Marks > 0 && (_flame -= dt) <= 0;
            if (burn) _flame = FlameStep;
            for (int i = 0; i < _marks.Count; i++)
            {
                bool on = i < Marks;
                if (_marks[i].activeSelf != on) _marks[i].SetActive(on);
                if (!on) continue;
                if (_pages) _marks[i].transform.localScale = new Vector3(0.16f, 0.22f, 0.012f) * (1 + 0.8f * strain);
                float wave = Mathf.Sin(Time.time * 3 + i * 1.7f);
                Quaternion around = Quaternion.Euler(0, _turn + 360f / Marks * i, 0);
                Vector3 at = centre + around * Vector3.forward * (_pages ? 0.62f : 0.8f) + Vector3.up * (_pages ? PageHeight + wave * 0.08f : CandleHeight + 0.03f * wave);
                _marks[i].transform.SetPositionAndRotation(at, around * Quaternion.Euler(0, _pages ? 25 * wave : 0, _pages ? 12 * wave : 0));
                if (burn) _particles.Burst(Stuff.Flame, at + Vector3.up * 0.2f, 1, Vector3.up, 0.32f, 0.2f, life: 0.5f);
                else if (_pages && Random.value < dt * (0.5f + 2 * strain)) _particles.Burst(Stuff.HueMotes, at, 1, scale: 0.6f, speed: 0.3f);
            }
        }
    }
}

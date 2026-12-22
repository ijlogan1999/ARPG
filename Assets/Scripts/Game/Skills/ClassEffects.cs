using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Player;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>
    /// What each class shows on its body: pages circling the Scholar (Marginalia), candle flames circling the Zealot
    /// (Fervour), and the muzzle flash of a gun. Placeholder shapes until the VFX step.
    /// </summary>
    public sealed class ClassEffects
    {
        private const float FlashSeconds = 0.06f, PageHeight = 1.35f, FlameHeight = 0.12f, FervourPerFlame = 20;
        private static readonly Color Hue = new Color32(0xC6, 0xFF, 0x3A, 255), Flame = new Color32(0xFF, 0xA8, 0x3C, 255), Muzzle = new Color32(0xFF, 0xE0, 0xA0, 255);
        private readonly GameSession _session;
        private readonly PlayerView _player;
        private readonly List<GameObject> _marks = new List<GameObject>();
        private readonly GameObject _flash;
        private readonly bool _pages;
        private float _flashLeft, _turn;

        /// <summary>Creates the shapes of the session's class.</summary>
        public ClassEffects(Transform root, Material material, GameSession session, PlayerView player)
        {
            _session = session;
            _player = player;
            _pages = session.Skills.Marginalia != null;
            int count = _pages ? 6 : session.Skills.Fervour != null ? Mathf.CeilToInt((float)session.Skills.Fervour.Max / FervourPerFlame) : 0;
            for (int i = 0; i < count; i++)
            {
                GameObject mark = RiteEffects.Shape(_pages ? PrimitiveType.Cube : PrimitiveType.Sphere, _pages ? "Marginalia" : "Fervour", _pages ? Hue : Flame, material, root);
                mark.transform.localScale = _pages ? new Vector3(0.16f, 0.22f, 0.015f) : new Vector3(0.10f, 0.24f, 0.10f);
                mark.SetActive(false);
                _marks.Add(mark);
            }
            _flash = RiteEffects.Shape(PrimitiveType.Sphere, "Muzzle flash", Muzzle, material, root);
            _flash.SetActive(false);
        }

        /// <summary>Number of pages or flames shown.</summary>
        public int Marks { get; private set; }
        /// <summary>Muzzle flashes shown so far.</summary>
        public int Flashes { get; private set; }

        /// <summary>A Rite struck: guns flash.</summary>
        public void OnUse(SkillActivation use)
        {
            if (use.Skill.RoundsPerUse <= 0) return;
            Transform gun = _player.Props.Right;
            Vector3 forward = _player.transform.forward;
            Vector3 at = gun != null ? gun.position + forward * MuzzleReach(gun) : _player.transform.position + Vector3.up * 1.3f + forward * 0.8f;
            bool big = use.Skill.Rite.Use.WeaponProp == "shotgun";
            _flash.transform.SetPositionAndRotation(at + forward * 0.12f, Quaternion.LookRotation(forward));
            _flash.transform.localScale = big ? new Vector3(0.5f, 0.5f, 0.8f) : new Vector3(0.22f, 0.22f, 0.5f);
            _flash.SetActive(true);
            _flashLeft = FlashSeconds;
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
            if (_flashLeft > 0 && (_flashLeft -= dt) <= 0) _flash.SetActive(false);
            SkillRuntime k = _session.Skills;
            Marks = _pages ? k.Marginalia.Stacks : k.Fervour != null ? Mathf.FloorToInt((float)k.Fervour.Value / FervourPerFlame) : 0;
            if (!_session.Player.IsAlive) Marks = 0;
            _turn += dt * (_pages ? 70 : 40);
            Vector3 centre = _player.transform.position;
            // The Scholar is strongest close to the edge: the pages grow and circle faster as Sanity runs out.
            float strain = _pages ? 1 - Mathf.Clamp01((float)_session.Player.Sanity.Current / 100) : 0;
            _turn += dt * 160 * strain;
            for (int i = 0; i < _marks.Count; i++)
            {
                bool on = i < Marks;
                if (_marks[i].activeSelf != on) _marks[i].SetActive(on);
                if (!on) continue;
                if (_pages) _marks[i].transform.localScale = new Vector3(0.16f, 0.22f, 0.015f) * (1 + 0.8f * strain);
                float angle = _turn + 360f / Marks * i, wave = Mathf.Sin(Time.time * 3 + i * 1.7f);
                Quaternion around = Quaternion.Euler(0, angle, 0);
                _marks[i].transform.SetPositionAndRotation(
                    centre + around * Vector3.forward * (_pages ? 0.62f : 0.8f) + Vector3.up * (_pages ? PageHeight + wave * 0.08f : FlameHeight + 0.03f * wave),
                    around * Quaternion.Euler(0, _pages ? 25 * wave : 0, _pages ? 12 * wave : 0));
            }
        }
    }
}

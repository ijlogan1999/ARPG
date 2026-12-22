using UnityEngine;

namespace DrownedStar.Game.Vfx
{
    /// <summary>The materials all effects are drawn with (editor builder).</summary>
    public sealed class EffectSet : ScriptableObject
    {
        [SerializeField] private Material cover, add, hue, ground, hueSolid, paper;

        /// <summary>Covers what is behind it: smoke, dust, drops.</summary>
        public Material Cover => cover;
        /// <summary>Adds light: sparks, flames, glints.</summary>
        public Material Add => add;
        /// <summary>Adds light in the Hue.</summary>
        public Material Hue => hue;
        /// <summary>Marks on the ground.</summary>
        public Material Ground => ground;
        /// <summary>Solid things of the Hue.</summary>
        public Material HueSolid => hueSolid;
        /// <summary>Lit matt material for small solid things; tinted per object.</summary>
        public Material Paper => paper;

        /// <summary>Fills the set.</summary>
        public void Set(Material coverMaterial, Material addMaterial, Material hueMaterial, Material groundMaterial, Material hueSolidMaterial, Material paperMaterial)
        {
            cover = coverMaterial;
            add = addMaterial;
            hue = hueMaterial;
            ground = groundMaterial;
            hueSolid = hueSolidMaterial;
            paper = paperMaterial;
        }
    }
}

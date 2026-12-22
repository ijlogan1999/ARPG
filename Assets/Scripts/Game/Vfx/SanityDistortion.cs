using System;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.Vfx
{
    /// <summary>The picture of a failing mind, as an HDRP post process. <see cref="Register"/> must run first.</summary>
    [Serializable, VolumeComponentMenu("Drowned Star/Sanity Distortion")]
    public sealed class SanityDistortion : CustomPostProcessVolumeComponent, IPostProcessComponent
    {
        /// <summary>Name of the shader.</summary>
        public const string ShaderName = "Hidden/DrownedStar/SanityVision";
        private static readonly int Weights = Shader.PropertyToID("_Weights"), Flash = Shader.PropertyToID("_Flash"), Main = Shader.PropertyToID("_MainTex");

        /// <summary>Vignette, chromatic, grain, wave.</summary>
        public Vector4Parameter weights = new Vector4Parameter(Vector4.zero);
        /// <summary>The Hue over everything, 0 to 1.</summary>
        public ClampedFloatParameter flash = new ClampedFloatParameter(0, 0, 1);
        private Material _material;

        /// <summary>Frames drawn so far (tests).</summary>
        public static int Drawn { get; private set; }

        /// <summary>
        /// HDRP draws only listed post processes. The list in its global settings is no use here: Unity reads it before the
        /// game's code is loaded and drops every type it does not know yet. So the game adds itself at the start; the list
        /// has no public API.
        /// </summary>
        public static void Register()
        {
            Type settings = typeof(HDRenderPipeline).Assembly.GetType("UnityEngine.Rendering.HighDefinition.CustomPostProcessOrdersSettings", true);
            foreach (MethodInfo m in typeof(GraphicsSettings).GetMethods())
            {
                if (m.Name != "GetRenderPipelineSettings" || m.GetParameters().Length > 0) continue;
                object orders = m.MakeGenericMethod(settings).Invoke(null, null);
                object list = settings.GetProperty("afterPostProcessCustomPostProcesses").GetValue(orders);
                list.GetType().GetMethod("Add", new[] { typeof(string) }).Invoke(list, new object[] { typeof(SanityDistortion).AssemblyQualifiedName });
                return;
            }
            throw new MissingMethodException("GraphicsSettings.GetRenderPipelineSettings");
        }

        /// <summary>False while there is nothing to draw.</summary>
        public bool IsActive() => _material != null && (weights.value != Vector4.zero || flash.value > 0);

        /// <summary>After everything else.</summary>
        public override CustomPostProcessInjectionPoint injectionPoint => CustomPostProcessInjectionPoint.AfterPostProcess;
        /// <summary>Not in the scene view.</summary>
        public override bool visibleInSceneView => false;

        /// <summary>Makes the material.</summary>
        public override void Setup()
        {
            Shader shader = Shader.Find(ShaderName);
            if (shader == null) Debug.LogError("[Vfx] no shader " + ShaderName);
            else _material = new Material(shader);
        }

        /// <summary>Draws it.</summary>
        public override void Render(CommandBuffer cmd, HDCamera camera, RTHandle source, RTHandle destination)
        {
            Drawn++;
            _material.SetVector(Weights, weights.value);
            _material.SetFloat(Flash, flash.value);
            _material.SetTexture(Main, source);
            HDUtils.DrawFullScreen(cmd, _material, destination);
        }

        /// <summary>Removes the material.</summary>
        public override void Cleanup() => CoreUtils.Destroy(_material);
    }
}

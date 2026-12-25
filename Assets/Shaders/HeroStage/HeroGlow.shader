// The Hue as light: #B8FF2E to #E040FF, laid over the picture after fog, film look, grain and dither, so that nothing greys or bleaches it (ART_BIBLE: "Everything else in the picture gets duller with distance; the Hue does not").
// HDRP draws this queue into a buffer of its own and adds it at the very end. No depth buffer is bound there while the picture is smoothed over time, so the shader compares depths itself.
// It is the second material on the floor of the holes: a renderer with one material more than it has parts draws the last part again.
Shader "DrownedStar/Hero Glow"
{
    Properties
    {
        [NoScaleOffset] _Mask("Where it shines (UV0)", 2D) = "white" {}
        _Glow("Brightness", Float) = 1.0
        _Depth("Depth behind the skin in metres", Float) = 0.022
        _Scale("Veins per metre", Float) = 70
        _Speed("Speed", Float) = 0.12
    }
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+700" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One One, Zero One
            ZWrite Off
            ZTest Always
            Cull Back
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "HeroHue.hlsl"

            float4 Frag(Varying i) : SV_Target
            {
                float facing, pixel = Pixel(i), eye = i.clip.w, close = 0, loose = 0;
                float3 hue = Shine(i, facing);
                float2 mask = SAMPLE_TEXTURE2D(_Mask, sampler_Mask, i.sheet).gb;

                // What stands in front of it? Near by the tendons have to cut into the light. Far away they are thinner than a pixel and would flicker: then only the arm itself counts, and the wall of the hole by its angle.
                const float2 taps[5] = { float2(0, 0), float2(0.7, 0.3), float2(-0.3, 0.7), float2(-0.7, -0.3), float2(0.3, -0.7) };
                [unroll] for (int k = 0; k < 5; k++)
                {
                    float2 at = clamp(i.clip.xy + taps[k], 0, _ScreenSize.xy - 1);
                    float scene = LinearEyeDepth(LoadCameraDepth(uint2(at)), _ZBufferParams);
                    close += 0.2 * step(eye - 0.0015 - 0.001 * pixel, scene);
                    loose += 0.2 * step(eye - 0.030, scene);
                }
                float steep = sqrt(saturate(1 - facing * facing)) / max(facing, 0.05);
                loose *= saturate(1 - steep * 11.2 / 40);          // the holes are 11 mm deep and about 40 mm long
                float seen = lerp(close, loose, saturate((pixel - 2.4) / 2.6));

                float far = clamp(pixel / 0.8, 1, 2);                // the holes get smaller with distance, their light does not
                return float4(min(hue * mask.x * far + Violet * 0.10 * mask.y, 1) * (seen * _Glow), 0);
            }
            ENDHLSL
        }
    }
}

// The Hue from far away. From the game's camera a hole in her arm is smaller than one pixel and its colour was lost in the skin round it.
// One small round light for each hole that never gets smaller than a few pixels, laid over the finished picture like HeroGlow. Close by it is gone and the hole itself is seen.
Shader "DrownedStar/Hero Glint"
{
    Properties
    {
        _Glow("Brightness", Float) = 1.0
        _Least("Least radius in pixels", Float) = 2.6
    }
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+701" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One One, Zero One
            ZWrite Off
            ZTest Always
            Cull Off
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
            #include "../Hue.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Glow, _Least;
            CBUFFER_END
            struct Input { float3 at : POSITION; float3 normal : NORMAL; float2 corner : TEXCOORD0; float2 size : TEXCOORD1; }; // size: half its length and width in metres
            struct Varying { float4 clip : SV_POSITION; float2 corner : TEXCOORD0; float3 light : TEXCOORD1; };

            Varying Vert(Input v)
            {
                Varying o;
                float3 near = TransformObjectToWorld(v.at), normal = normalize(TransformObjectToWorldNormal(v.normal)), view = GetWorldSpaceNormalizeViewDir(near);
                float4 clip = TransformWorldToHClip(near);
                float facing = dot(normal, view), eye = clip.w, metre = eye * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y); // metres of one pixel here
                float2 at = float2(clip.x / clip.w * 0.5 + 0.5, 0.5 - clip.y / clip.w * 0.5) * _ScreenSize.xy;
                float seen = 0;
                const float2 taps[5] = { float2(0, 0), float2(1.2, 0.4), float2(-0.4, 1.2), float2(-1.2, -0.4), float2(0.4, -1.2) };
                [unroll] for (int k = 0; k < 5; k++) seen += 0.2 * step(eye - 0.045, LinearEyeDepth(LoadCameraDepth(uint2(clamp(at + taps[k], 0, _ScreenSize.xy - 1))), _ZBufferParams));
                float far = smoothstep(0.0035, 0.0075, metre), radius = _Least * lerp(0.8, 1.15, saturate(v.size.x / 0.034));
                o.clip = clip;
                o.clip.xy += v.corner * radius * 2 * _ScreenSize.zw * clip.w;
                const float3 green = float3(0.9193, -0.1403, 0.1804), magenta = float3(0.6811, 0.2163, -0.1785); // #B8FF2E straight on, #E040FF from the side
                o.light = (OkToLinear(green) * smoothstep(0.34, 0.60, facing) + OkToLinear(magenta) * (1 - smoothstep(0.26, 0.50, facing))) * (smoothstep(0.02, 0.22, facing) * seen * far * _Glow);
                o.corner = v.corner;
                return o;
            }

            float4 Frag(Varying i) : SV_Target
            {
                float r2 = dot(i.corner, i.corner);
                return float4(min(i.light * exp(-3.2 * r2) * saturate((1 - r2) * 4), 1), 0);
            }
            ENDHLSL
        }
    }
}

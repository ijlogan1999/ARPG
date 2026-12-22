// What a failing mind does to the picture: dark edges, colours that come apart, grain, a slow swell and the Hue for a moment.
Shader "Hidden/DrownedStar/SanityVision"
{
    Properties { _MainTex("Picture", 2DArray) = "grey" {} }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/PostProcessing/Shaders/FXAA.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/PostProcessing/Shaders/RTUpscale.hlsl"
    #include "../Hue.hlsl"
    TEXTURE2D_X(_MainTex);
    float4 _Weights; // vignette, chromatic, grain, wave
    float _Flash;

    struct Input { uint id : SV_VertexID; UNITY_VERTEX_INPUT_INSTANCE_ID };
    struct Varying { float4 clip : SV_POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };

    Varying Vert(Input v)
    {
        Varying o;
        UNITY_SETUP_INSTANCE_ID(v);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
        o.clip = GetFullScreenTriangleVertexPosition(v.id);
        o.uv = GetFullScreenTriangleTexCoord(v.id);
        return o;
    }

    float3 At(float2 uv) { return SAMPLE_TEXTURE2D_X(_MainTex, s_linear_clamp_sampler, ClampAndScaleUVForBilinearPostProcessTexture(saturate(uv))).rgb; }

    float4 Frag(Varying i) : SV_Target
    {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
        float2 uv = i.uv, c = uv - 0.5;
        float edge = saturate(dot(c, c) * 2); // 0 in the middle, 1 in the corners: the character stays clear
        float t = _Time.y;
        uv += float2(sin(uv.y * 9 + t * 0.9) + sin(uv.y * 23 - t * 1.4) * 0.4, cos(uv.x * 8 - t * 0.7)) * _Weights.w * 0.022 * smoothstep(0.03, 0.6, edge);
        float2 apart = c * edge * _Weights.y * 0.035;
        float3 color = float3(At(uv + apart).r, At(uv).g, At(uv - apart).b);
        float dark = smoothstep(0.12, 1, edge * (1 + 0.08 * sin(t * 1.3))) * _Weights.x * 1.7;
        color = lerp(color, float3(0.012, 0.006, 0.02), saturate(dark));
        float grain = HueHash(float3(i.clip.xy, floor(t * 24))) - 0.5;
        color += grain * _Weights.z * 0.16 * (0.3 + Luminance(color));
        color = lerp(color, HueCycle(t * 0.35 + edge * 0.5) * (0.25 + Luminance(color)), _Flash * (0.25 + 0.6 * edge));
        return float4(max(color, 0), 1);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" }
        Pass
        {
            Name "SanityVision"
            ZWrite Off
            ZTest Always
            Blend Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
    Fallback Off
}

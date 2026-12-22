// Particles, trails and flat glowing shapes: vertex colour times one tile of the effect atlas. Above 1 the colour blooms.
Shader "DrownedStar/Effect"
{
    Properties
    {
        _MainTex("Atlas", 2D) = "white" {}
        _Hue("Share of the Hue", Range(0, 1)) = 0
        _Glow("Brightness", Float) = 1
        _Soft("Fades this far before solid things (m)", Float) = 0.4
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst("Destination blend (1 adds, 10 covers)", Float) = 10
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "Hue.hlsl"
    TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
    CBUFFER_START(UnityPerMaterial)
    float4 _MainTex_ST;
    float _Hue, _Glow, _Soft, _Dst;
    CBUFFER_END
    struct Input { float3 at : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };
    struct Varying { float4 clip : SV_POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; };

    Varying Vert(Input v)
    {
        Varying o;
        float3 near = TransformObjectToWorld(v.at); // relative to the camera
        o.world = GetAbsolutePositionWS(near);
        o.clip = TransformWorldToHClip(near);
        o.color = v.color;
        o.uv = v.uv * _MainTex_ST.xy + _MainTex_ST.zw;
        return o;
    }

    float4 Frag(Varying i) : SV_Target
    {
        float4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
        float4 c = i.color * t;
        c.rgb = lerp(c.rgb, HueCycle(HuePhase(i.world) + t.r * 0.1) * t.rgb * Luminance(i.color.rgb), _Hue) * _Glow;
        float behind = LinearEyeDepth(LoadCameraDepth(i.clip.xy), _ZBufferParams);
        if (_Soft > 0) c.a *= saturate((behind - i.clip.w) / _Soft);
        if (_Dst < 2) { c.rgb *= c.a; c.a = 0; } else c.rgb *= c.a; // premultiplied
        return c;
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+50" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

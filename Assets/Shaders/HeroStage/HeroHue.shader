// What lies behind the holes in her forearm: a colour that is green when met straight on and magenta along the edge (ART_DIRECTION 1.2).
// Drawn after the fog, so no fog greys it. It lies on the floor of the holes, behind the tendons, and its depth is made in the shader.
Shader "DrownedStar/Hero Hue"
{
    Properties
    {
        [NoScaleOffset] _Mask("Where it shines (UV0)", 2D) = "white" {}
        _Glow("Brightness", Float) = 1.5
        _Depth("Depth behind the skin in metres", Float) = 0.022
        _Scale("Veins per metre", Float) = 70
        _Speed("Speed", Float) = 0.12
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "../Hue.hlsl"
    TEXTURE2D(_Mask); SAMPLER(sampler_Mask);
    CBUFFER_START(UnityPerMaterial)
    float _Glow, _Depth, _Scale, _Speed;
    CBUFFER_END
    struct Input { float3 at : POSITION; float3 normal : NORMAL; float2 sheet : TEXCOORD0; float2 uv : TEXCOORD1; };
    struct Varying { float4 clip : SV_POSITION; float3 normal : TEXCOORD0; float3 near : TEXCOORD1; float2 uv : TEXCOORD2; float2 sheet : TEXCOORD3; };

    Varying Vert(Input v)
    {
        Varying o;
        float3 near = TransformObjectToWorld(v.at);
        o.near = near;
        o.clip = TransformWorldToHClip(near);
        o.normal = TransformObjectToWorldNormal(v.normal);
        o.uv = v.uv;
        o.sheet = v.sheet;
        return o;
    }

    float Veins(float3 p)
    {
        float a = HueNoise(p + HueNoise(p * 0.5 + 3) * 2.2), b = HueNoise(p * 2.3 + 11);
        return smoothstep(0.42, 0.78, a * 0.72 + b * 0.38);
    }

    float4 Frag(Varying i) : SV_Target
    {
        float3 view = GetWorldSpaceNormalizeViewDir(i.near), normal = normalize(i.normal);
        float facing = saturate(dot(normal, view));
        float3 slide = view - normal * facing;                 // how far the depth moves under the opening
        float t = _Time.y * _Speed, light = 0;
        [unroll] for (int k = 0; k < 3; k++)
        {
            float d = _Depth * (k + 0.6) / 2.6;
            float2 at = i.uv * _Scale;
            float3 p = float3(at, k * 7.3 + t * (1 + k * 0.4)) - float3(slide.xy + slide.zz * 0.5, 0) * d * _Scale;
            light += Veins(p) * (1 - 0.28 * k);
        }
        light = 0.10 + 0.75 * light;
        const float3 green = float3(0.9193, -0.1403, 0.1804), magenta = float3(0.6811, 0.2163, -0.1785);
        float turn = saturate(pow(1 - facing, 1.25) + 0.12 * sin(_Time.y * 0.6 + i.uv.x * 40));
        float3 lab = lerp(green, magenta, smoothstep(0.45, 0.95, turn));
        float mask = SAMPLE_TEXTURE2D(_Mask, sampler_Mask, i.sheet).r;
        return float4(float3(0.0060, 0.0050, 0.0042) + OkToLinear(lab) * light * mask * _Glow * (0.92 + 0.08 * sin(_Time.y * 2.03)), 1); // the floor itself is nearly black
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent-200" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            ZWrite On
            Cull Back
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

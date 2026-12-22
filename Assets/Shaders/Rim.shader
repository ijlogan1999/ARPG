// Light around the edge of a body, added over its own skin. Marks magic, rare and unique monsters.
Shader "DrownedStar/Rim"
{
    Properties
    {
        _Tint("Colour", Color) = (1, 1, 1, 1)
        _Glow("Brightness", Float) = 1.1
        _Sharp("Narrowness", Float) = 2.6
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float4 _Tint;
    float _Glow, _Sharp;
    CBUFFER_END
    struct Input { float3 at : POSITION; float3 normal : NORMAL; };
    struct Varying { float4 clip : SV_POSITION; float3 normal : TEXCOORD0; float3 view : TEXCOORD1; };

    Varying Vert(Input v)
    {
        Varying o;
        float3 normal = TransformObjectToWorldNormal(v.normal);
        float3 near = TransformObjectToWorld(v.at) + normal * 0.006;
        o.clip = TransformWorldToHClip(near);
        o.normal = normal;
        o.view = GetWorldSpaceNormalizeViewDir(near);
        return o;
    }

    float4 Frag(Varying i) : SV_Target
    {
        float edge = pow(1 - saturate(dot(normalize(i.normal), normalize(i.view))), _Sharp);
        return float4(_Tint.rgb * (edge + 0.04) * _Glow, 0);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent-100" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One One
            ZWrite Off
            ZTest LEqual
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

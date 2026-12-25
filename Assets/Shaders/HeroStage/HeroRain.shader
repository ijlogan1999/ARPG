// Thin rain round the hero: one still mesh of streaks that the shader lets fall. Lit by the lamp and a little by the sky, thinner than a pixel means fainter.
Shader "DrownedStar/Hero Rain"
{
    Properties
    {
        _Box("Size of the falling box in metres", Vector) = (30, 12, 30, 0)
        _Fall("Speed in m/s", Float) = 8.5
        _Long("Length of a streak in metres", Float) = 0.12
        _Wide("Width of a streak in metres", Float) = 0.0017
        _Sky("Light of the sky in nits", Color) = (0.44, 0.49, 0.53, 1)
        _LampGain("Light of the lamp", Float) = 0.20
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float4 _Box, _Sky;
    float _Fall, _Long, _Wide, _LampGain;
    CBUFFER_END
    float4 _Middle, _LampAt, _LampColour, _Slant;
    struct Input { float3 seed : POSITION; float2 corner : TEXCOORD0; float2 kind : TEXCOORD1; };
    struct Varying { float4 clip : SV_POSITION; float3 light : TEXCOORD0; float2 corner : TEXCOORD1; };

    Varying Vert(Input v)
    {
        Varying o;
        float speed = _Fall * (0.85 + 0.3 * v.kind.x);
        float3 fall = float3(_Slant.x, -1, _Slant.z) * speed;
        float3 p = v.seed * _Box.xyz + fall * _Time.y, low = _Middle.xyz - float3(_Box.x, 0.5, _Box.z) * float3(0.5, 1, 0.5);
        p = low + frac((p - low) / _Box.xyz) * _Box.xyz;                 // falls out below, comes in above
        float3 at = p - _WorldSpaceCameraPos, along = normalize(fall), side = normalize(cross(along, normalize(at)));
        float away = length(at), pixel = away * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y), wide = max(_Wide, pixel);
        float3 here = GetCameraRelativePositionWS(p) + along * (v.corner.y - 0.5) * _Long * (0.35 + 1.5 * v.kind.y * v.kind.y) + side * v.corner.x * 0.5 * wide;
        o.clip = TransformWorldToHClip(here);
        float3 way = _LampAt.xyz - p;
        // Before a camera close to her nothing falls between the two: a single lit streak over black cloth looks like a scratch in it.
        float2 her = _Middle.xz - _WorldSpaceCameraPos.xz, it = at.xz;
        float clear = smoothstep(0.5, 1.1, length(it - her * saturate(dot(it, her) / max(dot(her, her), 0.01))));
        clear = lerp(clear, 1, saturate((length(her) - 6) / 4)) * saturate((length(her) - 1.4) / 1.2); // and none at all in a portrait of her face
        o.light = (_LampColour.rgb * _LampGain / max(dot(way, way), 0.05) + _Sky.rgb) * (_Wide / wide) * saturate((away - 1) / 1.5) * saturate(2 - _Long / pixel / 90) * saturate((p.y - _Middle.y) * 4 + 1) * clear;
        o.corner = v.corner;
        return o;
    }

    float4 Frag(Varying i) : SV_Target
    {
        float soft = saturate(1 - abs(i.corner.x)) * 4 * i.corner.y * (1 - i.corner.y);
        return float4(i.light * soft * GetCurrentExposureMultiplier(), 0);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+20" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One One
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

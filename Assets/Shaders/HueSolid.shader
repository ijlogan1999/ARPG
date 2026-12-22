// Solid things that carry the Hue. Drawn after the fog, so the fog does not grey them (ART_DIRECTION 1.2, point 4).
Shader "DrownedStar/Hue Solid"
{
    Properties
    {
        _Glow("Brightness", Float) = 1.6
        _Dark("Brightness of the dark parts", Range(0, 1)) = 0.12
        _Pulse("Pulse", Range(0, 1)) = 0.25
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "Hue.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float _Glow, _Dark, _Pulse;
    CBUFFER_END
    float _HueJitter; // 0 when the player turned distortion down
    struct Input { float3 at : POSITION; float3 normal : NORMAL; };
    struct Varying { float4 clip : SV_POSITION; float3 normal : TEXCOORD0; float3 world : TEXCOORD1; float3 view : TEXCOORD2; };

    Varying Vert(Input v)
    {
        Varying o;
        float3 near = TransformObjectToWorld(v.at), world = GetAbsolutePositionWS(near);
        float tick = floor(_Time.y * 23);
        near += (float3(HueHash(world + tick), HueHash(world + tick + 7), HueHash(world + tick + 13)) - 0.5) * 0.004 * _HueJitter;
        o.world = world;
        o.clip = TransformWorldToHClip(near);
        o.normal = TransformObjectToWorldNormal(v.normal);
        o.view = GetWorldSpaceNormalizeViewDir(near);
        return o;
    }

    float4 Frag(Varying i) : SV_Target
    {
        float facing = saturate(dot(normalize(i.normal), i.view));
        float veins = HueNoise(i.world * 5 + HueNoise(i.world * 2) * 2);
        float light = lerp(_Dark, 1, saturate(pow(1 - facing, 1.5) + smoothstep(0.55, 0.75, veins)));
        light *= 1 + _Pulse * sin(_Time.y * 6.2832 / 3.1 + i.world.x);
        return float4(HueCycle(HuePhase(i.world) + 0.25 * (1 - facing)) * light * _Glow, 1);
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
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

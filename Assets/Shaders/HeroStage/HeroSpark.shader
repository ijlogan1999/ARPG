// The light that a lamp and the sky leave on a wet eye. Each square is laid on the clear bulge at the place where it mirrors its light into the camera. A lantern and still more the sky are wide:
// if their middle is mirrored beside the bulge or under the lid, their near edge still shines in the open part of the eye.
// It never gets smaller than about a pixel, so it is still there in a portrait of the whole figure; from the game's camera, where an eye is two pixels wide, it is gone.
Shader "DrownedStar/Hero Spark"
{
    Properties
    {
        _Lamp("Lamp, in nits", Float) = 26
        _Sky("Sky, in nits", Color) = (3.0, 3.3, 3.6, 1)
        _Least("Least radius in pixels", Float) = 0.8
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float4 _Sky;
    float _Lamp, _Least;
    CBUFFER_END
    float4 _Eyes[2], _Gaze, _LampAt, _LampColour, _Night;
    struct Input { float3 which : POSITION; float2 corner : TEXCOORD0; };
    struct Varying { float4 clip : SV_POSITION; float3 light : TEXCOORD0; float2 corner : TEXCOORD1; };

    Varying Vert(Input v)
    {
        Varying o;
        float4 eye = _Eyes[(int)(v.which.x + 0.5)];
        bool sky = v.which.y > 0.5;
        float3 view = normalize(_WorldSpaceCameraPos - eye.xyz), way = _LampAt.xyz - eye.xyz, light = sky ? _Night.xyz : normalize(way), half_ = normalize(view + light);
        float facing = dot(half_, _Gaze.xyz);
        float3 over = normalize(float3(0, 1, 0) - _Gaze.xyz * _Gaze.y), beside = cross(over, _Gaze.xyz);
        float2 open = float2(clamp(dot(half_, beside), -0.46, 0.46), clamp(dot(half_, over), -0.20, sky ? 0.23 : 0.20));
        half_ = beside * open.x + over * open.y + _Gaze.xyz * sqrt(1 - dot(open, open));
        float3 here = GetCameraRelativePositionWS(eye.xyz + half_ * eye.w + view * 0.0004);
        float metre = length(here) * 2 / (abs(UNITY_MATRIX_P._m11) * _ScreenParams.y), size = sky ? 0.00075 : 0.00048, radius = max(size, metre * _Least);
        float3 right = normalize(cross(float3(0, 1, 0), view)), up = cross(view, right);
        o.clip = TransformWorldToHClip(here + (right * v.corner.x + up * v.corner.y) * radius * 1.6);
        float seen = smoothstep(sky ? 0.10 : 0.45, sky ? 0.40 : 0.70, facing) * (1 - smoothstep(0.0032, 0.0055, metre)) * lerp(1, 0.55, saturate(radius / size - 1));
        o.light = (sky ? _Sky.rgb : _LampColour.rgb * _Lamp * saturate(5 / dot(way, way) + 0.25)) * seen;
        o.corner = v.corner * 1.6;
        return o;
    }

    float4 Frag(Varying i) : SV_Target { return float4(i.light * exp(-2.2 * dot(i.corner, i.corner)) * GetCurrentExposureMultiplier(), 0); }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+30" }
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

// The colour behind the holes in her forearm, shared by the floor of the holes (HeroHue) and the light drawn over the finished picture (HeroGlow).
// The painted sheet carries two things: green channel, how strongly the floor shines; blue channel, the violet it throws round itself.
#ifndef DROWNED_STAR_HERO_HUE
#define DROWNED_STAR_HERO_HUE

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

static const float3 Violet = float3(0.198, 0.051, 1); // #7B3CFF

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

// #B8FF2E met straight on, #E040FF from the side, moving slowly behind the opening. facing: cosine of the angle of sight.
float3 Shine(Varying i, out float facing)
{
    float3 view = GetWorldSpaceNormalizeViewDir(i.near), normal = normalize(i.normal);
    facing = saturate(dot(normal, view));
    float3 slide = view - normal * facing;                 // how far the depth moves under the opening
    float t = _Time.y * _Speed, light = 0;
    [unroll] for (int k = 0; k < 3; k++)
    {
        float d = _Depth * (k + 0.6) / 2.6;
        float2 at = i.uv * _Scale;
        float3 p = float3(at, k * 7.3 + t * (1 + k * 0.4)) - float3(slide.xy + slide.zz * 0.5, 0) * d * _Scale;
        light += Veins(p) * (1 - 0.28 * k);
    }
    light = (0.45 + 0.45 * light) * (0.92 + 0.08 * sin(_Time.y * 2.03));
    const float3 green = float3(0.9193, -0.1403, 0.1804), magenta = float3(0.6811, 0.2163, -0.1785);
    float turn = saturate(facing + 0.06 * (HueNoise(float3(i.uv * _Scale * 0.4, 4 + t * 0.6)) - 0.5)); // the angle alone decides, no crumbs of the other colour
    return light * (OkToLinear(green) * smoothstep(0.40, 0.74, turn) + OkToLinear(magenta) * (1 - smoothstep(0.30, 0.62, turn))); // dim between them, or their mixture would be a dull beige
}

// Millimetres of the arm that one pixel covers.
float Pixel(Varying i) { return length(fwidth(i.near)) * 707; }

#endif

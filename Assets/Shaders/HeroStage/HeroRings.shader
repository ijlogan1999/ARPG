// Rings of raindrops as a detail map (R colour 0.5, G slope y, B smoothness 0.5, A slope x). Drawn once per frame into a small tiling picture.
Shader "Hidden/DrownedStar/Hero Rings"
{
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    float _Clock, _Cells, _Strength, _Swell;
    struct Varying { float4 clip : SV_POSITION; float2 uv : TEXCOORD0; };
    Varying Vert(uint id : SV_VertexID) { Varying o; o.uv = float2((id << 1) & 2, id & 2); o.clip = float4(o.uv * 2 - 1, 0, 1); return o; }

    float3 Chance(float2 cell, float round)
    {
        float3 p = frac(float3(cell.xyx) * float3(0.1031, 0.1030, 0.0973) + round * 0.137);
        p += dot(p, p.yxz + 33.33);
        return frac((p.xxy + p.yzz) * p.zyx);
    }

    float4 Frag(Varying i) : SV_Target
    {
        float2 slope = 0;
        for (int layer = 0; layer < 2; layer++)
        {
            float cells = _Cells * (layer + 1);
            float2 at = i.uv * cells, home = floor(at);
            for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
            {
                float2 cell = home + float2(x, y), wrap = fmod(cell + cells, cells);
                float offset = Chance(wrap + layer * 17, 0).z, beat = _Clock * (0.55 + 0.35 * layer) + offset, round = fmod(floor(beat), 64), t = frac(beat);
                float3 c = Chance(wrap + layer * 17, round + 1);
                if (c.z > 0.36) continue;                              // not every place is hit each time
                float2 way = at - (cell + 0.2 + 0.6 * c.xy);
                float far = length(way), ring = far - t * lerp(0.35, 0.8, c.z / 0.36);
                float wave = sin(ring * 42) * exp(-ring * ring * 90) * (1 - t) * (1 - t);
                slope += way / max(far, 1e-3) * wave;
            }
        }
        // The wind: low waves three to five centimetres long, more does not fit into a puddle behind a wall. Whole numbers of waves, or the tile would show.
        const float3 swell[5] = { float3(41, 28, 5.2), float3(-33, 52, 5.9), float3(58, -17, 5.6), float3(24, 63, 6.4), float3(-71, 31, 7.1) };
        // They come in gusts, and their crests are bent: straight waves of one strength look woven where the edge of a roof is mirrored.
        const float2 gust[5] = { float2(1, 2), float2(2, -1), float2(-1, 1), float2(3, 1), float2(1, -3) };
        float2 bent = i.uv + float2(sin(6.2831853 * (i.uv.x + 2 * i.uv.y) + _Clock * 0.5), sin(6.2831853 * (3 * i.uv.x - i.uv.y) + _Clock * 0.37 + 1.3)) * 0.032;
        slope *= _Strength;
        for (int w = 0; w < 5; w++)
        {
            float blow = 0.5 + 0.5 * sin(6.2831853 * dot(gust[w], i.uv) + _Clock * 0.23 + w * 2.1);
            slope += normalize(swell[w].xy) * cos(6.2831853 * dot(swell[w].xy, bent) + _Clock * swell[w].z + w * 1.7) * _Swell * 1.6 * blow;
        }
        slope = clamp(slope, -1, 1) * 0.5 + 0.5;
        return float4(0.5, slope.y, 0.5, slope.x);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" }
        Pass { ZWrite Off ZTest Always Cull Off HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL }
    }
}

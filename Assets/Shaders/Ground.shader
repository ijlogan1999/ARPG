// Marks on the ground: a crisp rim and a filling that grows from the edge to the middle until the blow lands.
Shader "DrownedStar/Ground"
{
    Properties
    {
        _Color("Colour", Color) = (1, 0.35, 0.12, 1)
        _Rim("Rim colour", Color) = (1, 0.35, 0.12, 1)
        _Fill("Filled", Range(0, 1)) = 0
        _Base("Strength of the unfilled part", Range(0, 1)) = 0.16
        _Look("0 plain, 1 eldritch, 2 fire, 3 water, 4 grey dust, 5 salt, 6 Hue, 7 lamplight", Float) = 0
        _Shape("Outer, inner radius, half angle (rad), or half width, length, -1", Vector) = (1, 0, 3.15, 0)
        _Alpha("Alpha", Range(0, 1)) = 1
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "Hue.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float4 _Color, _Rim, _Shape;
    float _Fill, _Base, _Look, _Alpha;
    CBUFFER_END
    struct Input { float3 at : POSITION; };
    struct Varying { float4 clip : SV_POSITION; float3 local : TEXCOORD0; float3 world : TEXCOORD1; };

    Varying Vert(Input v)
    {
        Varying o;
        float3 near = TransformObjectToWorld(v.at);
        o.world = GetAbsolutePositionWS(near);
        o.clip = TransformWorldToHClip(near);
        o.local = v.at;
        return o;
    }

    float4 Frag(Varying i) : SV_Target
    {
        float2 p = i.local.xz;
        float3 w = i.world;
        float edge, grown; // metres to the nearest edge; 0 where the filling starts, 1 where it ends
        if (_Shape.z < 0) // a strip along z
        {
            edge = min(_Shape.x - abs(p.x), min(p.y, _Shape.y - p.y));
            grown = p.y / _Shape.y;
        }
        else
        {
            float r = length(p);
            edge = _Shape.x - r;
            if (_Shape.y > 0) edge = min(edge, r - _Shape.y);
            if (_Shape.z < 3.1) edge = min(edge, r * sin(min(1.57, _Shape.z - abs(atan2(p.x, p.y)))));
            grown = _Shape.z < 3.1 ? r / _Shape.x : 1 - r / _Shape.x;
            if (_Shape.y > 0) grown = 1 - (r - _Shape.y) / (_Shape.x - _Shape.y);
        }
        float pixel = max(fwidth(edge), 1e-4);
        float rim = 1 - smoothstep(max(0.035, pixel * 1.5), max(0.07, pixel * 3), edge);
        float filled = grown <= _Fill ? 1 : 0;
        float front = filled * exp(-max(0, _Fill - grown) * 9); // the moving line is brighter
        float3 color = _Color.rgb, line_ = _Rim.rgb;
        // A wide mark covers much of the screen and often lies over others: its filling is fainter, its rim is not.
        float wide = pow(saturate(4 / max(_Shape.z < 0 ? _Shape.x * 2 : _Shape.x, 0.1)), 1.6);
        float a = (_Base + filled * 0.24 + front * 0.25) * wide;
        float n = HueNoise(float3(w.xz * 2.3, _Time.y * 0.4));

        if (_Look > 0.5 && _Look < 1.5)
        {
            float3 h = HueCycle(HuePhase(w));
            color = line_ = h;
            a *= 0.55 + 0.9 * step(0.5, frac((w.x + w.z) * 2.2)); // hatching
        }
        else if (_Look > 1.5 && _Look < 2.5)
        {
            float f = HueNoise(float3(w.xz * 3.1 - _Time.y * float2(0.2, 1.1), _Time.y * 1.3));
            f = saturate(f * 1.6 - 0.35) * smoothstep(0, 0.5, edge + (n - 0.5) * 0.6);
            color = lerp(float3(0.5, 0.06, 0.01), float3(2.6, 1.1, 0.25), f);
            a = f * 0.85; rim = 0;
        }
        else if (_Look > 2.5 && _Look < 3.5)
        {
            float2 q = w.xz * 1.6;
            float ripple = HueNoise(float3(q + HueNoise(float3(q, _Time.y * 0.5)) * 1.4, _Time.y * 0.6));
            float shine = smoothstep(0.62, 0.7, ripple) - smoothstep(0.7, 0.8, ripple);
            color = _Color.rgb + shine * 0.35;
            a = _Color.a * smoothstep(0, 0.35, edge + (n - 0.5) * 0.5); rim *= 0.25;
        }
        else if (_Look > 3.5 && _Look < 4.5)
        {
            color = _Color.rgb * (0.65 + 0.6 * HueNoise(float3(w.xz * 9, 1)));
            a = _Color.a * smoothstep(0, 0.6, edge + (n - 0.5) * 0.9); rim = 0;
        }
        else if (_Look > 4.5 && _Look < 5.5)
        {
            a = _Color.a * step(0.32, HueNoise(float3(w.xz * 22, 3))) * smoothstep(0, 0.12, edge); rim = 0;
        }
        else if (_Look > 5.5 && _Look < 6.5)
        {
            // Dead grey ground, and the Hue comes up through its cracks.
            float v = abs(HueNoise(float3(w.xz * 1.7, 5)) - 0.5) + abs(HueNoise(float3(w.xz * 4.3, 9)) - 0.5) * 0.4;
            float crack = 1 - smoothstep(0.03, 0.1, v);
            float body = smoothstep(0, 0.7, edge + (n - 0.5) * 0.9);
            color = lerp(float3(0.13, 0.13, 0.14), HueCycle(HuePhase(w)) * 1.6, crack * (0.6 + 0.4 * sin(_Time.y * 2 + n * 6)));
            a = body * lerp(0.6, 0.95, crack); rim = 0;
        }
        else if (_Look > 6.5)
        {
            a = _Color.a * pow(saturate(1 - length(p) / _Shape.x), 1.5); rim = 0;
        }
        a = saturate(max(a, rim * _Rim.a)) * _Alpha * step(0, edge);
        return float4(lerp(color, line_, rim) * a, a);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+10" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend One OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            Offset -1, -1
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            ENDHLSL
        }
    }
}

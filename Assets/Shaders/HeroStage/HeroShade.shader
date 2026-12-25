// What she takes away from the light on the ground round her: the open sky, the lamp, and what wet stone would mirror if she did not stand there.
// She is a string of balls (HeroShade.cs); the ground is found again from the depth of the picture and what is there is multiplied. Shadow maps alone do not show on wet stone, it lives from reflections.
// In a puddle there is no shade: the water mirrors her itself. There the feet draw a thin dark line and send out rings.
Shader "DrownedStar/Hero Shade"
{
    Properties
    {
        _Sky("Sky held off", Range(0, 1)) = 0.86
        _Mirror("Her mirror image in wet stone", Range(0, 1)) = 0.62
        _Least("What is left in the darkest place", Range(0, 1)) = 0.14
        _Lamp("Shadow of the lamp", Range(0, 1)) = 0.8
        _Rough("Width of the mirror image per metre", Float) = 0.26
        _Pond("Depth of the puddles", 2D) = "black" {}
        _Line("Dark line where she stands in the water", Range(0, 1)) = 0.45
        _Wave("Rings round her feet", Range(0, 1)) = 0.55
    }
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "RenderType" = "HDUnlitShader" "Queue" = "Transparent+10" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend DstColor SrcColor, Zero One // twice the product: a half leaves the picture as it is
            ZWrite Off
            ZTest Always
            Cull Front
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
            #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Sky, _Mirror, _Lamp, _Rough, _Least, _Line, _Wave;
            CBUFFER_END
            float4 _Balls[64], _LampAt, _Middle; // _LampAt.w: light of the lamp against that of the sky at one metre; _Middle.w: half the width of the patch
            float4 _Rings[8], _PondSize; // x, z, age, strength; metres of the picture, height of the water
            float _Count;
            TEXTURE2D(_Pond);

            float4 Vert(float3 at : POSITION) : SV_POSITION { return TransformWorldToHClip(TransformObjectToWorld(at)); }

            float4 Frag(float4 clip : SV_POSITION) : SV_Target
            {
                float3 near = ComputeWorldSpacePosition(clip.xy * _ScreenSize.zw, LoadCameraDepth(uint2(clip.xy)), UNITY_MATRIX_I_VP), at = GetAbsolutePositionWS(near);
                float low = (1 - smoothstep(0.035, 0.075, at.y - _Middle.y)) * (1 - smoothstep(0.7, 1, length(at.xz - _Middle.xz) / _Middle.w));
                if (low <= 0) return 0.5;
                float3 view = normalize(-near), ray = float3(-view.x, view.y, -view.z), lamp = _LampAt.xyz - at;
                float pond = at.y < _PondSize.y ? smoothstep(0.05, 0.12, SAMPLE_TEXTURE2D_LOD(_Pond, s_linear_clamp_sampler, at.xz / _PondSize.x + 0.5, 0).r) : 0;
                if (pond > 0)
                {
                    float3 top = at - view * ((_PondSize.y - at.y) / min(view.y, -0.05)); // the place on the water through which this stone is seen
                    float gap = 1;
                    for (int b = 0; b < (int)_Count; b++) { float up = _Balls[b].y - top.y, r = _Balls[b].w; if (abs(up) < r) gap = min(gap, length(_Balls[b].xz - top.xz) - sqrt(r * r - up * up)); }
                    float wave = 0;
                    for (int k = 0; k < 8; k++)
                    {
                        float age = _Rings[k].z, front = 0.075 + 0.36 * age, s = length(top.xz - _Rings[k].xy) - front, left = saturate(1 - age / 1.1);
                        wave += _Rings[k].w * left * left * sin(s * 6.2831853 / 0.042) * exp(-s * s / 0.0011);
                    }
                    float still = (1 - _Line * exp(-max(gap, 0) / 0.022)) * (1 + _Wave * wave);
                    if (pond >= 1) return lerp(1, max(still, 0), low) * 0.5;
                    low *= 1 - pond;
                }
                float far = length(lamp), sky = 1, image = 1, dark = 1;
                lamp /= far;
                for (int i = 0; i < (int)_Count; i++)
                {
                    float3 to = _Balls[i].xyz - at;
                    float r = _Balls[i].w, d2 = max(dot(to, to), 1e-5), d = sqrt(d2);
                    sky *= 1 - saturate(to.y / d) * saturate(r * r / d2);
                    float along = dot(to, ray), off = length(to - ray * along), wide = 0.02 + _Rough * max(along, 0);
                    image *= 1 - step(0, along) * (1 - smoothstep(max(r - wide, 0), r + wide, off)) * min(1, r * r / (wide * wide));
                    along = dot(to, lamp); off = length(to - lamp * along); wide = 0.012 + 0.05 * max(along, 0);
                    dark *= 1 - step(0, along) * step(along, far) * (1 - smoothstep(max(r - wide, 0), r + wide, off)) * min(1, r * r / (wide * wide));
                }
                float share = _LampAt.w * lamp.y / (far * far); share /= 1 + share; // how much of the light here comes from the lamp
                float left = lerp(1, sky, _Sky) * lerp(1, image, _Mirror) * (1 - _Lamp * share * (1 - dark));
                return lerp(1, _Least + (1 - _Least) * left, low) * 0.5;
            }
            ENDHLSL
        }
    }
}

// The floor of the holes in her forearm: nearly black, with a rest of the colour that lies there (ART_BIBLE, the Hue). It is what the bloom and the mirrors see.
// The colour itself is drawn by HeroGlow over the finished picture, because the film look cannot show it: it bleaches green light to a pale yellow.
Shader "DrownedStar/Hero Hue"
{
    Properties
    {
        [NoScaleOffset] _Mask("Where it shines (UV0)", 2D) = "white" {}
        _Glow("Brightness", Float) = 0.4
        _Depth("Depth behind the skin in metres", Float) = 0.022
        _Scale("Veins per metre", Float) = 70
        _Speed("Speed", Float) = 0.12
    }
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
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "HeroHue.hlsl"

            float4 Frag(Varying i) : SV_Target
            {
                float facing;
                float3 hue = Shine(i, facing);
                float2 mask = SAMPLE_TEXTURE2D(_Mask, sampler_Mask, i.sheet).gb;
                float far = clamp(Pixel(i) / 0.6, 1, 1.6);
                return float4(float3(0.0060, 0.0050, 0.0042) + (hue * mask.x + Violet * 0.20 * mask.y) * _Glow * far, 1);
            }
            ENDHLSL
        }
    }
}

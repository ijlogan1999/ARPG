// The Hue (ART_DIRECTION 1.2): a colour cycle of constant lightness that no two places agree on.
#ifndef DROWNED_STAR_HUE
#define DROWNED_STAR_HUE

float HueHash(float3 p)
{
    p = frac(p * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return frac((p.x + p.y) * p.z);
}

float HueNoise(float3 p)
{
    float3 i = floor(p), f = frac(p);
    f = f * f * (3 - 2 * f);
    return lerp(lerp(lerp(HueHash(i), HueHash(i + float3(1, 0, 0)), f.x), lerp(HueHash(i + float3(0, 1, 0)), HueHash(i + float3(1, 1, 0)), f.x), f.y),
                lerp(lerp(HueHash(i + float3(0, 0, 1)), HueHash(i + float3(1, 0, 1)), f.x), lerp(HueHash(i + float3(0, 1, 1)), HueHash(i + float3(1, 1, 1)), f.x), f.y), f.z);
}

float3 OkToLinear(float3 lab)
{
    float l = lab.x + 0.3963377774 * lab.y + 0.2158037573 * lab.z;
    float m = lab.x - 0.1055613458 * lab.y - 0.0638541728 * lab.z;
    float s = lab.x - 0.0894841775 * lab.y - 1.2914855480 * lab.z;
    l = l * l * l; m = m * m * m; s = s * s * s;
    return max(0, float3(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s));
}

// #B8FF2E, #E040FF and #2EF7D0 in OKLab.
float3 HueCycle(float phase)
{
    const float3 a = float3(0.9193, -0.1403, 0.1804), b = float3(0.6811, 0.2163, -0.1785), c = float3(0.8750, -0.1572, 0.0136);
    float t = frac(phase) * 3;
    float3 lab = t < 1 ? lerp(a, b, t) : t < 2 ? lerp(b, c, t - 1) : lerp(c, a, t - 2);
    lab.x = lerp(lab.x, 0.83, 0.7); // the lightness stays while the colour turns
    return OkToLinear(lab);
}

float HuePhase(float3 world) { return _Time.y * 0.07 + world.y * 0.15 + HueNoise(world * 0.4) * 0.6; }

#endif

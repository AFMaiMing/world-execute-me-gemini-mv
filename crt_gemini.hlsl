Texture2D shaderTexture : register(t0);
SamplerState samplerState : register(s0);

cbuffer PixelShaderSettings : register(b0) {
    float Time;
    float Scale;
    float2 Resolution;
    float4 Background;
};

float2 curveUV(float2 uv) {
    float2 c = uv * 2.0 - 1.0;
    float2 offset = abs(c.yx) / float2(6.2, 4.8);
    c = c + c * offset * offset;
    return c * 0.5 + 0.5;
}

float4 main(float4 pos : SV_POSITION, float2 tex : TEXCOORD) : SV_TARGET {
    float2 uv = curveUV(tex);
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
        return float4(0.01, 0.02, 0.05, 1.0);
    }

    // 模拟Gemini星芒蓝电子枪边缘微色散采样与径向荧光辉光
    float2 px = 1.0 / max(Resolution, float2(1.0, 1.0));
    float fringe = (0.6 + 0.3 * sin(Time * 2.4)) * px.x * 1.4;
    float r = shaderTexture.Sample(samplerState, uv - float2(fringe, 0.0)).r;
    float g = shaderTexture.Sample(samplerState, uv).g;
    float b = shaderTexture.Sample(samplerState, uv + float2(fringe, 0.0)).b;
    float3 col = float3(r, g, b);

    float3 bloom = float3(0.0, 0.0, 0.0);
    bloom += shaderTexture.Sample(samplerState, uv + float2(px.x * 2.0, 0.0)).rgb;
    bloom += shaderTexture.Sample(samplerState, uv - float2(px.x * 2.0, 0.0)).rgb;
    bloom += shaderTexture.Sample(samplerState, uv + float2(0.0, px.y * 2.0)).rgb;
    bloom += shaderTexture.Sample(samplerState, uv - float2(0.0, px.y * 2.0)).rgb;
    col += bloom * float3(0.05, 0.09, 0.16);

    // 叠加特丽珑水平电子扫描线、亚像素孔栅与球面暗角
    float scanline = 0.88 + 0.12 * sin(uv.y * Resolution.y * 3.14159265);
    float grille = 0.95 + 0.05 * cos(uv.x * Resolution.x * 2.094395);
    float2 vigUV = uv * (1.0 - uv.yx);
    float vig = pow(saturate(vigUV.x * vigUV.y * 16.0), 0.22);

    col *= scanline * grille * vig;
    return float4(saturate(col), 1.0);
}

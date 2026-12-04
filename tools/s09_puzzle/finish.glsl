uniform sampler2D scene, bloom;
in vec2 uv;
out vec4 outColor;
void main() {
    vec3 c=texture(scene,uv).rgb+.62*texture(bloom,uv).rgb;
    c=c/(1.+.19*c);
    outColor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.);
}

uniform sampler2D image;
uniform vec2 stepSize;
uniform bool threshold;
in vec2 uv;
out vec4 outColor;
void main() {
    vec3 glow=vec3(0.);
    for(int i=-4;i<=4;i++) {
        vec3 tap=texture(image,uv+float(i)*stepSize).rgb;
        if(threshold) tap=max(tap-vec3(.47),vec3(0.));
        glow+=tap*exp(-float(i*i)*.115);
    }
    outColor=vec4(glow/5.15,1.);
}

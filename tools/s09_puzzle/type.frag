uniform sampler2D ink;
uniform float opacity, writing, shine, displayInk;
in vec2 uv;
out vec4 outColor;
void main() {
    vec4 a=texture(ink,vec2(uv.x,1.-uv.y));
    float writeX=uv.x+.065*sin(uv.y*17.);
    float factor=1.-smoothstep(writing-.10,writing+.04,writeX);
    float rim=exp(-pow((writeX-writing+.06)*17.,2.))*shine;
    outColor=vec4(mix(srgb(a.rgb),a.rgb,displayInk)*(1.+rim),a.a*opacity*factor);
}

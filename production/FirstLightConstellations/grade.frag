#version 330
in vec2 uv;out vec4 c;uniform sampler2D hdr;uniform float power,pulse,titling;
void main(){
 vec3 scene=textureLod(hdr,uv,0.).rgb;
 vec3 bloom=.18*textureLod(hdr,uv,2.2).rgb+.22*textureLod(hdr,uv,4.1).rgb+.16*textureLod(hdr,uv,6.0).rgb;
 vec3 col=scene+bloom*(.82+.33*power);
 float low=(1.-smoothstep(.11,.40,uv.y))*(1.-smoothstep(.28,.66,uv.x));col*=1.-low*.38*titling;
 col*=1.-.11*pow(length(uv-.5)*1.55,2.);col*=.88+.16*power;
 col=pow(clamp(col/(.69+col)*1.09,0.,1.),vec3(.66));c=vec4(col,1.);
}

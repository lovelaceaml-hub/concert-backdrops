#version 330
in vec2 uv;out vec4 c;uniform sampler2D hdr;uniform float power,pulse,titling,sweep,speed,treble;uniform vec2 source;
void main(){
 vec2 d=uv-vec2(.51,.52);
 vec3 s=textureLod(hdr,uv,0.).rgb;
 // Optical streaks contract back into points as the camera settles on the inscription.
 vec3 trail=vec3(0.);for(int i=1;i<=5;i++){float j=float(i);trail+=textureLod(hdr,uv-d*j*.0028*speed,1.1).rgb*(.12-.012*j);}
 vec3 bloom=.19*textureLod(hdr,uv,2.2).rgb+.25*textureLod(hdr,uv,4.45).rgb+.19*textureLod(hdr,uv,6.45).rgb;
 vec3 col=s+speed*trail+bloom*(.83+.54*power+.36*treble);
 vec2 v=(uv-source)*vec2(1.7778,1.);
 float veil=exp(-abs(v.y)*300.)*exp(-abs(v.x)*7.)+.18*exp(-length(v)*29.);
 col+=sweep*veil*vec3(.38,.21,.08)*(.66+.52*pulse);
 float foot=(1.-smoothstep(.07,.30,uv.y))*(1.-smoothstep(.2,.58,uv.x));col*=1.-foot*.50*titling;
 col*=1.-.13*pow(length(d)*1.55,2.);col*=.88+.17*power;
 col=pow(clamp(col/(.73+col)*1.10,0.,1.),vec3(.66));c=vec4(col,1.);
}

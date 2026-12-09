#version 330
in vec2 uv;out vec4 c;uniform sampler2D hdr;uniform float power,finale,caption,room;
void main(){vec3 base=textureLod(hdr,uv,0.).rgb;
 vec3 a=.22*textureLod(hdr,uv,2.6).rgb+.26*textureLod(hdr,uv,4.4).rgb+.21*textureLod(hdr,uv,6.4).rgb;
 vec3 v=base+a*(.48+.55*power+.9*finale);float foot=(1.-smoothstep(.07,.32,uv.y))*(1.-smoothstep(.4,.84,uv.x));v*=1.-.72*foot*caption;
 v*=1.-.12*dot(uv-.5,uv-.5);vec3 film=(v*(2.03*v+.045))/(v*(1.96*v+.61)+.13);
 if(room>.5)film=v/(v+vec3(.83));
 c=vec4(pow(clamp(film,0.,1.),vec3(.51)),1.);}

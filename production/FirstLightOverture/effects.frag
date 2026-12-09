#version 330
in vec3 light;in float streak;out vec4 color;
void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);float core=exp(-d*8.)+.12*exp(-d*2.4);color=vec4(light*core*(1.-smoothstep(.5,1.,d)),1.);}

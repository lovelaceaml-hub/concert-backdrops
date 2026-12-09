#version 330
in vec3 col;in float nova;out vec4 c;void main(){vec2 p=gl_PointCoord*2.-1.;float d=dot(p,p);float w=exp(-d*8.)+.16*exp(-d*3.5)+nova*(exp(-abs(p.x)*37.-abs(p.y)*3.6)+exp(-abs(p.y)*39.-abs(p.x)*3.1));c=vec4(col*w*(1.-smoothstep(.73,1.,d)),1.);}

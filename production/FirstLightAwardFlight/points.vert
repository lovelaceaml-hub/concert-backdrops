#version 330
in vec3 pos,tint;in float sz,kind;in vec2 seed;
uniform mat4 model,vp;uniform float t,form,mirror,pixels,gain,beat,isChoir;
out vec3 rgb;out float flare,tilt,soft;
void main(){vec3 p=pos;float k=seed.x,s=seed.y;
 if(isChoir>.5){
  float h=clamp((p.y-mod(max(0.,-p.z+.3),1.3)*.14)/1.8,0.,1.);
  p.x+=.045*h*sin(t*2.38+p.z*.20+floor(p.x+.5)*.06);
  p.y+=.012*h*(.65+.35*sin(t*2.60+p.x*.09))+.014*beat*h;
 } else{
  float level=clamp(pos.y/4.4,0.,1.);float settle=smoothstep(.03+.14*k+.13*level,.60+.19*level+.17*k,form);float drift=1.-settle;
  float a=k*6.28318+t*.77+drift*(1.3+2.2*s);
  vec3 source=vec3(6.8*cos(a)+1.7*sin(a*2.0),.3+4.*k+1.3*sin(a*2.),4.7*sin(a));p=mix(pos,source,drift)+sin(3.14159*drift)*vec3(sin(a),cos(a),sin(a*2.))*(.28+.70*s);
 }
 vec4 x=model*vec4(p,1.);x.y*=mirror;vec4 clip=vp*x;gl_Position=clip;
 float px=pixels*sz*length(model[0].xyz)/max(clip.w,.14);
 flare=step(.94,k)*float(kind<1.5)+step(3.5,kind)*step(.988,s);tilt=.2+.36*s;soft=0.;
 float youth=1.-form;float glint=pow(.5+.5*sin(t*(2.0+s*1.1)+k*51.),14.);
 if(isChoir<.5&&youth>.002){px*=1.+youth*2.1*pow(s,7.);flare=max(flare,step(.985,s)*youth);}
 gl_PointSize=clamp(px*(1.+.52*glint)+flare*glint*8.*pixels/1100.,1.0,25.*pixels/1100.);
 rgb=tint*gain*(.70+.40*glint+.22*beat)*(mirror<0.?.17:1.);
 if(isChoir<.5)rgb*=mix(2.5,1.,form);
 if(clip.w<.2)gl_Position=vec4(9.,9.,4.,1);
}

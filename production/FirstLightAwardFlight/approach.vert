#version 330
in vec3 goal;in vec2 grain;
uniform mat4 vp,model;uniform float u,t,height,beat;
out vec3 rgb;out float flare,tilt,soft;
void main(){
 float tail=float(gl_VertexID%11)/10.;
 float arrival=.23+.21*grain.x+.19*clamp(goal.y/4.3,0.,1.);
 float q=clamp((u-(arrival-.38)-tail*.043)/.38,0.,1.);
 q=q*q*(3.-2.*q);
 float drift=1.-q;float arm=floor(grain.y*5.)*1.256637;
 float theta=arm+drift*3.9+.28*sin(grain.x*4.);
 vec3 start=vec3(cos(theta)*(3.5+grain.x*2.5),1.48+sin(theta)*1.8+.55*sin(grain.x*3.),2.05+1.6*sin(theta));
 vec3 p=mix(goal,start,drift)+sin(3.14159*drift)*vec3(sin(theta)*.85,.25+cos(theta)*.6,1.15);
 vec4 v=vp*model*vec4(p,1.);gl_Position=v;
 float landing=exp(-pow((u-arrival)*25.,2.));
 float lifeGain=(1.-smoothstep(arrival+.03,arrival+.15,u))*smoothstep(arrival-.43,arrival-.30,u);
 float flicker=pow(max(0.,sin(4.*t+grain.y*89.)),25.);
 float settled=step(.92,grain.y)*flicker*smoothstep(arrival,arrival+.10,u);
 float intensity=lifeGain*(1.-.88*tail)*(.52+1.4*landing)+settled*(1.-tail)*.90;
 if(tail>0.&&q>.995)intensity=0.;
 float sx=pow(grain.x,7.);gl_PointSize=clamp(height*(.024+.07*sx+.035*landing)*(1.-.64*tail)/max(.45,v.w),1.3,38.*height/1080.);
 flare=(tail<.05?.82:0.);tilt=.18;soft=.15;
 rgb=mix(vec3(1.08,.65,.21),vec3(.67,.87,1.18),step(.74,grain.y))*(.68+1.35*sx)*intensity*(1.+.20*beat);
 if(v.w<.2||intensity<.007)gl_Position=vec4(4.,4.,3.,1.);
}

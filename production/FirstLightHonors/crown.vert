#version 330
in vec4 seed;uniform mat4 vp;uniform float secs,progress,beat,height;out vec3 rgb;out float flare,tilt,soft;
void main(){
 float strand=floor(seed.x*83.),layer=mod(strand,4.);float wing=mod(strand,2.)*2.-1.;
 float tail=float(gl_VertexID%4)*.006;
 float appear=.05+layer*.107+.075*fract(strand*.618);
 float age=max(0.,progress-appear);float flight=age*(1.76+layer*.08)-seed.y*.55-tail;
 float r=11.5*flight+12.*flight*flight;float a=strand*2.399963+.81*flight;
 vec3 dir=vec3(cos(a)*1.25,.31+.88*sin(a)*.63,-.25+.51*cos(1.25*a));
 vec3 p=vec3(0.,2.4,-3.6)+r*dir;
 p.y+=2.65*sin(3.14*flight)-2.1*flight*flight;
 p+=vec3(cos(a+2.5*flight),sin(a+2.5*flight),sin(2.*a))*seed.w*(.08+.54*flight);
 vec4 v=vp*vec4(p,1);gl_Position=v;
 float core=pow(seed.w,11.);
 gl_PointSize=clamp(height*(.065+.14*core)*(1.-8.*tail)/max(v.w,.25),1.,42.*height/1080.);
 float alpha=smoothstep(0.,.12,flight)*(1.-smoothstep(.80,1.33,flight))*(1.-35.*tail);
 rgb=mix(vec3(1.70,.71,.20),vec3(.66,.94,1.40),step(.67,seed.z))*alpha*(.68+core*1.5+beat*.38);
 flare=.33+.96*core;tilt=a;soft=.2;
 if(flight<=0.||v.w<.3||alpha<.005)gl_Position=vec4(4,4,4,1);}

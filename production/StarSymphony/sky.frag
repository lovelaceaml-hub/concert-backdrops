#version 330
in vec2 uv; out vec4 result;
uniform sampler3D noiseVol;
uniform vec3 eye,right,up,forward;
uniform float lens,clockT,power,birth,sunrise,theme;
float turbulenceSample(vec3 q){return texture(noiseVol,q).r;}
float clouds(vec3 p){
 return turbulenceSample(p*.038)*.51+turbulenceSample(p*.091+vec3(.19,.37,.17))*.28+turbulenceSample(p*.213)*.14+turbulenceSample(p*.522)*.07;
}
void main(){
 vec2 xy=uv*2.-1.;vec3 r=normalize(forward+lens*(right*xy.x*1.777778+up*xy.y));
 vec3 drift=vec3(clockT*.016,clockT*.007,clockT*.013);
 vec3 base=vec3(.0025,.0048,.019)+vec3(.006,.009,.025)*(.5+.5*r.y);
 // Project the ray through successive moving layers of a stellar nursery.
 vec3 total=vec3(0.);float trans=1.;
 for(int i=0;i<19;i++){
  float s=float(i);float rayD=28.+s*(3.4+s*.16);
  vec3 p=(r*rayD+eye*.30)*.25+drift;
  float h=p.y+.24*p.x+3.05*sin(p.x*.13+p.z*.055+clockT*.011)+1.9*sin(p.z*.18-p.x*.07);
  float ridge=exp(-h*h*.105);
  float f=clouds(p*.57+vec3(2.,5.,8.));
  float dust=(.14*smoothstep(.36,.67,f)+.86*smoothstep(.50,.76,f))*ridge;
  float strands=pow(max(0.,1.-abs(clouds(p+1.4)*2.-.995)),5.);
  float flame=smoothstep(.48,.72,turbulenceSample(p*.024+vec3(.21,.42,.03)));
  vec3 cool=mix(vec3(.030,.07,.29),vec3(.25,.048,.31),smoothstep(-2.,8.,h));
  vec3 hot=mix(vec3(.53,.127,.087),vec3(1.5,.68,.20),flame);
  vec3 ink=mix(cool,hot,flame*(.42+.49*power));
  total+=trans*ink*dust*(.19+.40*strands)*(.74+.6*power);
  trans*=1.-.11*dust;
 }
 // Polar curtains drift in the far sky, running in layers with distinct folds.
 float lon=atan(r.x,-r.z);
 float veil=.23+.15*sin(lon*3.+clockT*.044)+.08*sin(lon*7.-clockT*.025);
 float v=r.y-veil;
 float flow=turbulenceSample(vec3(r.x*2.7+clockT*.006,r.z*2.7,r.y*.17));
 float silk=pow(max(0.,flow),2.)*exp(-abs(v)*9.)*(.46+.54*pow(.5+.5*sin(64.*lon+flow*8.+clockT*.16),2.));
 vec3 aur=mix(vec3(.10,.44,.53),vec3(.48,.11,.63),.5+.5*sin(lon*2.+.4));
 base+=total*(.115+.18*power)*(1.-.46*theme)+aur*silk*(.28+.88*birth);
 vec3 sun=normalize(vec3(-.65,.23,-.71));float align=max(0.,dot(r,sun));
 base+=vec3(1.,.47,.18)*(.05*pow(align,4.)+.9*pow(align,130.)+3.*pow(align,2000.))*(.15+.85*sunrise);
 vec3 day=mix(vec3(.62,.45,.52),vec3(.20,.48,.83),smoothstep(-.15,.52,r.y));
 day+=vec3(.60,.38,.19)*pow(align,5.);
 result=vec4(mix(base,day,sunrise*.66),1.);
}

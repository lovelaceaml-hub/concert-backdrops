#version 330
in vec2 uv;out vec4 c;uniform sampler3D vol;
uniform vec3 fw,rt,up,eye,lightDir;uniform float fov,t,dawn,energy,day,space,card;
float field(vec3 p){return texture(vol,p*.041).r*.53+texture(vol,p*.089+.34).r*.29+texture(vol,p*.213).r*.13+texture(vol,p*.49).r*.05;}
void main(){
 vec2 xy=uv*2.-1.;vec3 r=normalize(fw+(rt*xy.x*1.77778+up*xy.y)*fov);
 float h=r.y;float alt=smoothstep(-.08,.68,h);float toward=max(0.,dot(r,lightDir));
 vec3 lo=mix(vec3(.048,.031,.105),vec3(1.05,.52,.225),dawn);
 vec3 hi=mix(vec3(.004,.009,.035),vec3(.047,.143,.345),dawn);
 vec3 col=mix(lo,hi,alt);col+=vec3(.4,.19,.12)*exp(-abs(h-.03)*12.)*dawn;
 vec3 total=vec3(0.);float trans=1.;
 for(int i=0;i<13;i++){
  float k=float(i);vec3 p=r*(9.+k*2.55)+eye*.011+vec3(t*.010,0.,t*.005);
  float warp=field(p*.55+7.);float band=dot(p,normalize(vec3(.53,.79,.30)))+2.6*sin(p.z*.23)+1.1*sin(p.x*.4);
  float f=field(p*.8+vec3(0.,warp*.6,.2));float gas=exp(-band*band*.040)*smoothstep(.43,.70,f)*.36;
  float hue=field(p*.38+.34);
  vec3 tint=mix(vec3(.045,.11,.30),vec3(.45,.115,.178),smoothstep(.39,.68,hue));
  tint=mix(tint,vec3(.85,.44,.21),smoothstep(.57,.74,f)*(.49+.47*dawn));
  total+=trans*tint*gas;trans*=1.-gas*.32;
 }
 col+=total*(.35+energy*.43);
 // Animated silk-like aurora, sculpted into shifting curtains above the mountains.
 float lon=atan(r.x,-r.z);float ridge=.31+.10*sin(lon*3.8+t*.043)+.083*sin(lon*8.2-t*.022);
 float sh=h-ridge;float creases=field(vec3(r.x*12.,t*.17,r.z*12.));
 float strands=.28+.72*pow(.5+.5*sin(lon*111.+creases*17.+t*.23),2.);
 float curtains=exp(-abs(sh)*(sh>0.?5.7:26.))*strands*(.4+.6*creases);
 col+=mix(vec3(.085,.43,.53),vec3(.36,.15,.59),.5+.5*sin(lon*2.9+t*.03))*curtains*(.50+.37*energy)*(1.-.45*dawn);
 vec3 sun=vec3(1.,.69,.38)*(.16*pow(toward,8.)+.37*pow(toward,35.)+1.55*pow(toward,550.)+4.*smoothstep(.99981,.99996,toward));
 col+=sun*(.09+2.35*dawn);
 // Parallel shafts emerge through cloud gaps at the horizon as dawn reaches the pass.
 float rays=pow(max(0.,.5+.5*cos(lon*33.+.90*sin(lon*11.)+t*.060)),6.);
 col+=vec3(.63,.35,.14)*rays*pow(toward,6.)*exp(-abs(h-.20)*3.1)*dawn;
 vec3 outer=vec3(.002,.006,.022)+total*(1.6+.8*energy)+sun*.18;
 col=mix(col,outer,space);
 vec3 pale=mix(vec3(1.08,.78,.67),vec3(.40,.68,1.),smoothstep(-.18,.62,h))+vec3(.53,.34,.16)*pow(toward,9.);
 col=mix(col,pale,day*.95);
 c=vec4(col,1.);
}

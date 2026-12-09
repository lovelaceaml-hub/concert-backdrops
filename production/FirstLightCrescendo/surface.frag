#version 330
in vec3 wp,nrm,albedo,local;flat in int mat;out vec4 frag;
uniform vec3 eye;uniform float time,power,accent,room;
float hash(vec2 p){return fract(sin(dot(p,vec2(124.23,53.758)))*43758.54);}
uniform mat4 lamp;uniform sampler2DShadow shadows;
uniform vec3 ages,weights;
uniform float crescendo;
vec3 auroraSpectrum(float t){
 vec3 teal=vec3(.025,.68,.62),violet=vec3(.31,.09,.78),rose=vec3(.81,.11,.31),amber=vec3(1.,.47,.10);
 t=fract(t)*4.;
 if(t<1.)return mix(teal,violet,smoothstep(0.,1.,t));
 if(t<2.)return mix(violet,rose,smoothstep(1.,2.,t));
 if(t<3.)return mix(rose,amber,smoothstep(2.,3.,t));
 return mix(amber,teal,smoothstep(3.,4.,t));
}
float travellingPulse(float arc){
 vec3 phase=(vec3(arc)-ages*.61)/.105;
 vec3 fronts=exp(-phase*phase)*exp(-ages*.50);
 return dot(fronts,weights);
}
vec3 lightCurtains(vec3 direction,float clock,float grain,float lift){
 float az=atan(direction.z,direction.x);
 float fold=.23*sin(2.*az+clock*.044)+.105*sin(5.*az+grain*3.)+.29*(grain-.5);
 float h=direction.y-fold;
 float veil=exp(-abs(h-.16)*5.2)*(.28+.72*pow(.5+.5*cos(19.*az+5.*grain+clock*.13),2.));
 float pleat=exp(-abs(h-.12-.035*sin(12.*az+clock*.12))*20.);
 float wave=travellingPulse(.40+.42*direction.y+.19*sin(az+grain*4.));
 vec3 hue=auroraSpectrum(.55+.14*az+.57*grain+clock*.0021);
 return hue*((.045+.18*crescendo+.09*lift)*veil+pleat*(.026+.085*lift)+wave*(.20+.64*crescendo)*(veil+.65*pleat))+
        mix(vec3(.03,.045,.11),vec3(.20,.095,.04),grain)*crescendo*(.28+grain*.72);
}

void main(){vec3 n=normalize(nrm),v=normalize(eye-wp);if(dot(v,n)<0.)n=-n;
 vec3 L=room>.5?normalize(vec3(-.35,.8,.46)):normalize(vec3(-.48,.60,.53));
 vec3 rr=reflect(-v,n);float side=max(0.,dot(L,n)),edge=pow(1.-max(0.,dot(v,n)),2.5);
 float strip=pow(max(0.,1.-abs(rr.x+.44*rr.y+.12)*1.3),9.);
 float bar=pow(max(0.,1.-abs(rr.y-.53+.17*rr.z)*2.2),7.);
 float spec=pow(max(0.,dot(n,normalize(v+L))),58.);
 float channel=exp(-abs(wp.x)*.24)*exp(-abs(wp.z+4.)*.037);
 float wash=power*(.26+.70*channel)+.07*accent;
 vec3 light=vec3(1.,.76,.43);vec3 c=albedo*(.25+.55*side+.11*n.y);
 if(mat==2 || mat==5){c=albedo*(.27+.35*side)+light*(strip*.50+bar*.36+spec*1.5+edge*.22)+albedo*wash*.75;
  if(mat==5){vec2 tile=vec2(atan(local.z,local.x)*2.55,(wp.y+.1)*2.9);vec2 f=abs(fract(tile)-.5);
  float win=(1.-smoothstep(.28,.42,f.x))*(1.-smoothstep(.22,.40,f.y));c+=win*vec3(1.,.85,.57)*(.35+power*1.3);}}
 if(mat==3){float facet=sin(wp.x*2.1+wp.z*.67+wp.y*2.4);
  c=albedo*(.29+.44*side+.28*strip+wash*.47)+vec3(.5,.78,.97)*edge*.62+light*(strip*.43+bar*.54+spec*2.);
  c+=albedo*(.35+.65*pow(.5+.5*facet,7.))*power*.48;}
 if(mat==4){float film=rr.y*2.2+rr.x*1.53;vec3 nacre=.67+.24*cos(vec3(.28,2.3,4.6)+film*3.9);
  c=mix(nacre,vec3(1.,.95,.84),.53)*(.45+.54*side+edge*.65+power*.48)+vec3(.66,.77,.94)*bar*.77+light*spec*1.45;}
 if(mat==6)c=albedo*(1.8+1.4*power+.28*accent);
 if(mat==7){float water=sin(8.*wp.z-2.5*time+sin(wp.x*6.+wp.z*2.))*sin(wp.x*13.+.5*time+wp.z*2.4);
  float glint=pow(.5+.5*water,5.);c=mix(vec3(.035,.21,.32),vec3(.40,.78,.81),edge*.78)+light*(.06+.6*power)*glint+vec3(.58,.95,1.1)*glint*1.35+albedo*.19;}
 if(mat==8){vec2 uv=abs(n.y)>.65?wp.xz:vec2(wp.x+wp.z,wp.y);float row=floor(uv.x/.49);
  float seam=step(.018,fract(uv.x/.49))*step(.009,fract(uv.y/4.9+hash(vec2(row,2.1))));
  float grain=.8+.15*sin(uv.x*36.+1.7*sin(.8*uv.y+row)+1.4*sin(uv.y*1.33));
  c=albedo*(.46+.64*side)*grain*(.54+.46*seam)+vec3(.47,.37,.24)*(.095*bar+.08*strip);
  if(n.y>.85){float pools=exp(-pow((abs(wp.x)-7.3)/6.,2.)-pow((wp.z-18.)/11.,2.));c+=vec3(.15,.088,.030)*pools;
  c*=.86+.14*smoothstep(.1,2.5,abs(wp.z-4.7));}}
 vec4 pr=lamp*vec4(wp,1.);vec3 st=pr.xyz*.5+.5;st.z-=.00125;
 float lit=0.;for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++)lit+=texture(shadows,st+vec3(k,j,0)*.00065)/9.;
 if(mat!=6)c*=mix(.30,1.,lit);
 if(room>.5){c*=mix(.19,.46,smoothstep(-.1,6.,wp.y));if(mat==8){float beam=exp(-pow((wp.z-18.)/9.,2.)-pow(wp.x/11.,2.));c*=.64+.90*beam;}}
 else{float fill=smoothstep(.16,1.8,power);c*=mix(.34,1.10,fill);if(mat==3 && wp.y>0.){
 float vein=sin(wp.x*2.7+wp.y*1.8+2.2*sin(wp.z*1.8+wp.x*.4));
 c*=.81+.21*smoothstep(-.6,1.,vein);c+=vec3(.17,.34,.30)*pow(max(0.,vein),18.)*(.3+edge);}}
 if(mat==9)c=albedo*.37;
 if(mat==10 || mat==11){
  float radius=length((wp.xz-vec2(0.,10.))*vec2(1.,1.04));float theta=atan(wp.z-10.,wp.x);
  float sweep=travellingPulse(clamp(radius/23.,0.,1.15));vec3 hue=auroraSpectrum(.44+.16*sin(theta)+.012*radius+time*.003);
  float rings=pow(.5+.5*cos(radius*3.68),31.);
  float spokes=pow(.5+.5*cos(14.*theta+.33*radius),90.);
  float skyReflection=pow(.5+.5*cos(3.1*theta+.21*radius+.14*time),6.);
  c=albedo*(.44+.31*side)+hue*(.048*skyReflection+.11*rings+.041*spokes)*(1.+2.2*sweep)+vec3(.62,.46,.26)*(.33*spec+.18*bar);
  if(mat==11)c=vec3(.59,.40,.21)*(.62+1.6*sweep)+hue*.48;
 }
 frag=vec4(max(c,vec3(.001)),1.);}

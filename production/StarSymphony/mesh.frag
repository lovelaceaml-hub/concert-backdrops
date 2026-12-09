#version 330
in vec3 wp,nrm,local;flat in int mat;out vec4 outC;
uniform vec3 eye;uniform float T,energy,mode; uniform sampler3D noiseVol;uniform sampler2D coast;
void main(){
 vec3 n=normalize(nrm),v=normalize(eye-wp);if(dot(n,v)<0.)n=-n;
 vec3 l=normalize(vec3(-.5,.7,.56)),rim=normalize(vec3(.65,.3,-.5));
 float df=max(0.,dot(n,l)),back=max(0.,dot(n,rim)),fr=pow(1.-max(0.,dot(n,v)),3.);
 float spec=pow(max(0.,dot(n,normalize(v+l))),46.);
 float edge=pow(max(0.,dot(n,normalize(v+rim))),25.);
 vec3 gold=vec3(.85,.41,.08),base=gold;
 if(mat==1){
  float wood=.48+.17*sin(local.y*132.+local.x*27.+3.*sin(local.y*4.3+local.x*2.))+.23*texture(noiseVol,vec3(local.x*.35,local.y*1.4,local.z*.8)).r;
  base=mix(vec3(.093,.012,.004),vec3(.73,.21,.025),wood);
 }else if(mat==2)base=vec3(.032,.023,.037);
 else if(mat==3)base=vec3(.74,.76,.77);
 else if(mat==4)base=vec3(.59,.30,.075);
 else if(mat==5)base=vec3(.04,.09,.21);
 else if(mat==6)base=vec3(.87,.77,.59);
 else if(mat==8)base=vec3(.70,.45,.22);
 else if(mat==9)base=vec3(.014,.069,.20);
 else if(mat==10)base=mix(vec3(.07,.19,.18),vec3(.38,.40,.22),texture(noiseVol,local*.17).r);
 vec3 lit=base*(vec3(.12,.15,.24)+vec3(1.,.84,.59)*df*1.3+vec3(.34,.43,1.)*back*.7);
 lit+=spec*mix(vec3(.9,.72,.46),base,.30)*2.1+edge*vec3(.68,.69,1.)+.24*fr*vec3(.38,.49,.92);
 if(mat==0||mat==3||mat==4){lit+=base*.16+base*.33*pow(.5+.5*sin(T*1.3+local.z*2.+local.y*.65),8.);}
 if(mat==5)lit=vec3(.006,.012,.031)+.045*base*df+vec3(.025,.038,.060)*spec+.018*fr;
 if(mode==0.&&(mat==0||mat==4)){lit*=.57;lit+=vec3(.58,.40,.21)*spec;}
 if(mode==3.)lit+=base*(.38+energy*.38)+vec3(1.,.76,.32)*pow(.5+.5*cos(local.z*.7+T*2.),15.)*.48;
 if(mode==4.){
  vec3 g=normalize(local);float lat=asin(g.y);float lon=atan(g.x,g.z);
  float land=smoothstep(.44,.56,texture(coast,vec2(.5+lon/6.2831853,.5-lat/3.14159265)).r);
  float topo=texture(noiseVol,g*.79).r*.56+texture(noiseVol,g*3.9).r*.29+texture(noiseVol,g*8.8).r*.15;
  float dry=smoothstep(.48,.70,topo+.08*cos(lat*5.));
  vec3 terrain=mix(vec3(.083,.20,.124),vec3(.50,.33,.15),dry);
  terrain=mix(terrain,vec3(.70,.78,.83),smoothstep(.99,1.34,abs(lat)));
  vec3 surface=mix(vec3(.009,.062,.153)*(.80+.5*topo),terrain,land);
  vec3 sun=normalize(vec3(-.88,.24,.23));float daylight=max(0.,dot(n,sun));
  float shine=pow(max(dot(n,normalize(v+sun)),0.),165.)*(1.-land);
  vec3 q=local*.115+vec3(.0,T*.0018,.0);q.x+=.12*sin(lat*9.+g.z*3.);
  float f=texture(noiseVol,q).r*.49+texture(noiseVol,q*2.8).r*.27+texture(noiseVol,q*6.6).r*.16+texture(noiseVol,q*14.).r*.08;
  float clouds=smoothstep(.49,.67,f+.05*sin(lat*12.+g.x*3.));
  lit=surface*(vec3(.15,.21,.36)+vec3(1.13,1.02,.87)*daylight*1.45)+vec3(.76,.54,.30)*shine*.65;
  lit=mix(lit,vec3(.035,.081,.16)+vec3(.93,.91,.88)*daylight*1.30,clouds*.9);
  float towns=smoothstep(.74,.83,texture(noiseVol,g*17.).r)*smoothstep(.48,.62,topo)*land;
  lit+=towns*vec3(.9,.49,.15)*(1.-smoothstep(-.07,.28,dot(n,sun)))*(1.-clouds);
  lit+=vec3(.079,.26,.70)*pow(1.-abs(dot(n,v)),4.);
 }
 outC=vec4(lit,1.);
}

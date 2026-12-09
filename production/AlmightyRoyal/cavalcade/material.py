"""Camera-registered avenue and glitter fixed to the animated costume surfaces."""

VERT = """#version 330
uniform mat4 vp;uniform sampler2D poses,normals;uniform int frames,role;
uniform float mirror,clock,dz,dp,hoofStride;
in float vertex;in vec4 surface;in vec4 at;in vec4 cues;in vec3 dye;
out vec3 rest,N,world,base;out float seed,depth;flat out int kind;
void main(){
 int id=int(vertex);float stepPhase=cues.y+(role==2?-dz/(cues.x*hoofStride):dp);float f=fract(stepPhase)*frames;int i=int(f),j=(i+1)%frames;
 vec3 v=mix(texelFetch(poses,ivec2(id,i),0).xyz,texelFetch(poses,ivec2(id,j),0).xyz,fract(f));
 vec3 n=mix(texelFetch(normals,ivec2(id,i),0).xyz,texelFetch(normals,ivec2(id,j),0).xyz,fract(f));
 rest=texelFetch(poses,ivec2(id,0),0).xyz;kind=int(surface.w+.1);
 if(role==3&&(kind==1||kind==2)){
  float a=-(cues.z-dz/cues.x)/.952;mat2 r=mat2(cos(a),sin(a),-sin(a),cos(a));v.yz=r*(v.yz-vec2(.98,.68))+vec2(.98,.68);n.yz=r*n.yz;
 }
 if(role==4){
  if(kind==5){v.x+=.13*clamp(v.z,0.,1.4)*sin(clock*4.6+cues.w*13.+v.z*2.5);v.y+=.045*v.z*sin(clock*5.+v.x*3.);}
  v.y+=.045*sin(stepPhase*12.566);
 }
 mat2 r=mat2(cos(at.w),-sin(at.w),sin(at.w),cos(at.w));
 v.xz=r*v.xz;n.xz=r*n.xz;world=at.xyz+vec3(role==0?tan(at.w)*dz:0.,0,dz)+v*cues.x;world.y*=mirror;
 gl_Position=vp*vec4(world,1);depth=gl_Position.w;N=n;base=dye*surface.rgb;seed=cues.w;
}"""
FRAG = """#version 330
uniform vec3 eye;uniform int role;uniform float mirror,clock,dz,dp,hoofStride;
in vec3 rest,N,world,base;in float seed,depth;flat in int kind;out vec4 pixel;
float hash(vec3 p){p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
void main(){
 vec3 n=normalize(N);vec3 v=normalize(eye-world);if(dot(n,v)<0.)n=-n;
 float rim=pow(1.-abs(dot(n,v)),2.3);
 float key=max(dot(n,normalize(vec3(-.61,.69,-.46))),0.);
 float fill=max(dot(n,normalize(vec3(.56,.43,.71))),0.);
 vec3 c=base;
 if(role<2){
  float hem=smoothstep(.4,.62,rest.y)*(1.-smoothstep(.96,1.28,rest.y));
  c*=.79+.21*cos(rest.x*32.+rest.z*14.)*hem;
  c=mix(c,vec3(.88,.81,.71),smoothstep(role==0?1.35:1.49,role==0?1.49:1.60,rest.y)*.59);
 }else if(role==2){
  float breast=1.-smoothstep(.025,.075,abs(rest.z+.27*(rest.y-1.05)+.64));
  float bridle=1.-smoothstep(.017,.06,abs(rest.z-.63*(rest.y-1.8)+1.37));
  c=mix(c,vec3(1.,.76,.34),max(breast*smoothstep(.87,1.14,rest.y),bridle*smoothstep(1.53,1.8,rest.y)));
 }
 vec3 rgb=c*(.26+.43*key+.17*fill)+mix(vec3(.58,.72,.97),vec3(1.,.76,.33),float(role==1||role==3||role==4))*(.09+.46*rim);
 vec3 coords=rest*32.+seed*4.;vec3 cell=floor(coords);
 float grain=hash(cell),w=max(length(dFdx(coords)),length(dFdy(coords)));
 float tw=pow(.5+.5*sin(clock*(2.3+grain*2.2)+seed*61.+grain*31.),5.);
 float resolved=1.-smoothstep(.45,1.8,w);
 vec3 axis=abs(n);vec2 uv=axis.y>max(axis.x,axis.z)?rest.xz:(axis.z>axis.x?rest.xy:rest.zy);
 vec2 dust=uv*73.+vec2(seed,seed*.77)*41.;vec2 k=floor(dust);float salt=hash(vec3(k,seed));
 vec2 pt=fract(dust)-(.24+.52*vec2(hash(vec3(k,1.7)),hash(vec3(k,9.1))));
 float q=dot(pt,pt),dotLight=exp(-q*19.);
 float frequency=max(length(dFdx(dust)),length(dFdy(dust)));
 float grainVis=1.-smoothstep(.55,2.25,frequency);
 float pulse=pow(.5+.5*sin(clock*(2.4+salt*2.)+salt*41.),5.);
 float glint=grainVis*(dotLight*(.43+1.62*pow(salt,3.)*(.28+1.75*pulse))+
   exp(-min(abs(pt.x),abs(pt.y))*44.-q*9.)*.40*step(.94,salt)*pulse);
 float luminous=(role==4&&kind==5)?.82:1.;
 if(role==4&&kind==5)c=mix(c,vec3(.44,.24,.51),.43);
 if(role==3)c+=vec3(.12,.095,.063);
 if(role==1)c=mix(c,vec3(1.,.82,.56),.47);
 rgb+=(mix(vec3(.74,.87,1.),vec3(1.,.85,.54),float(role!=0&&role!=2)))*(luminous*glint*(.68+rim)+.045*tw);
 rgb=mix(rgb,vec3(.32,.32,.46),.40*smoothstep(65.,245.,depth));
 if(mirror<0.)pixel=vec4(rgb*.58,.12*(1.-smoothstep(15.,82.,depth)));
 else pixel=vec4(rgb,1.);
}"""
GROUND = """#version 330
uniform sampler2D plate;uniform mat4 inv;uniform vec3 eye;in vec2 st;out vec4 pixel;
float line(float x){return 1.-smoothstep(.015,.040+fwidth(x)*.75,abs(x));}
void main(){
 vec3 src=texture(plate,vec2(st.x,1.-st.y)).rgb;
 vec4 q=inv*vec4(st*2.-1.,.95,1.);vec3 dir=normalize(q.xyz/q.w-eye);
 float d=-eye.y/min(dir.y,-.0001);vec3 p=eye+dir*d;
 float cover=(1.-smoothstep(180.,255.,d))*smoothstep(-216.,-166.,p.z)*(1.-smoothstep(.0,.004,dir.y));
 vec3 tint=textureLod(plate,vec2(st.x,1.-st.y),6.).rgb;
 float avenue=1.-smoothstep(5.65,6.20,abs(p.x));
 float tone=.5+.5*cos(p.z*.135+sin(p.x*.32));
 vec3 stone=mix(vec3(.067,.059,.128),vec3(.125,.099,.19),tone)*(.85+.15*cos(p.x*.049));
 stone=mix(stone,vec3(.128,.091,.17)+.028*tone,avenue);
 float transverse=line(mod(p.z+2.,4.)-2.)*.12;
 float edge=line(abs(p.x)-5.5)+.65*line(abs(p.x)-5.18);
 stone+=vec3(.52,.32,.115)*(edge*.42+transverse*avenue*.46)*(1.-smoothstep(45.,150.,d));
 vec2 sky=vec2(st.x,clamp(.29*(1.-st.y)+.018*sin(p.z*.12+p.x*.09),.02,.36));
 vec3 reflection=textureLod(plate,sky,3.3).rgb;
 stone+=tint*mix(.20,.27,avenue)+.30*reflection;
 float cloud=.5+.5*sin(p.z*.043-p.x*.056+.9*sin(.087*p.x));
 stone+=vec3(.042,.026,.067)*cloud;
 vec2 gr=p.xz*4.7;vec2 cell=floor(gr);float seed=fract(sin(dot(cell,vec2(127.1,311.7)))*4375.43);
 vec2 off=fract(gr)-.5;float dist2=dot(off,off);
 stone+=vec3(.82,.73,.89)*step(.953,seed)*exp(-dist2*77.)*.45*(1.-smoothstep(.13,.94,max(fwidth(gr.x),fwidth(gr.y))));
 stone+=vec3(.11,.065,.016)*avenue*exp(-abs(p.x)*.59)*(.3+.7*tone);
 pixel=vec4(mix(src,stone,cover),1.);
}"""
FINISH = """#version 330
uniform sampler2D plate,scene,titles;uniform float fade,t,caption;in vec2 st;out vec4 pixel;
void main(){
 vec3 src=texture(plate,vec2(st.x,1.-st.y)).rgb;
 vec3 picture=texture(scene,st).rgb;
 vec2 ink=texture(titles,vec2(st.x,1.-st.y)).rg;
 float logo=ink.r;
 float lettering=smoothstep(.48,.79,min(src.r,min(src.g,src.b)));
 float text=float(t>120.78&&t<130.97)*ink.g;
 if(caption>.5)text=max(text,lettering*smoothstep(.46,.56,st.y)*(1.-smoothstep(.88,.95,st.y)));
 pixel=vec4(mix(src,picture,fade*(1.-max(logo,text))),1.);
}"""

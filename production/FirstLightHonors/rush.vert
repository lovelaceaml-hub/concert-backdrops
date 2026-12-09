#version 330
in vec4 seed;uniform mat4 vp;uniform float time,birth,beat,peak,px;out vec3 rgb;out float flare,tilt,soft;
void main(){
 float lane=floor(seed.x*41.);float tip=fract(seed.y*.88+time*(.122+.048*birth)+lane*.037);
 float tail=float(gl_VertexID%5)*.0027;float h=tip-tail;
 float ang=lane*2.39996+h*(2.2+2.*birth)+time*.034;
 float radius=4.85+1.8*sin(h*4.+lane*.48)+3.7*seed.w+1.8*h;
 vec3 p=vec3(cos(ang)*radius,2.0+sin(ang)*radius*.67,-30.+43.*h);
 p+=vec3(sin(seed.z*98.),cos(seed.y*92.),0)*(.065+seed.w*.12);
 vec4 v=vp*vec4(p,1.);gl_Position=v;
 float bright=(.48+.65*pow(seed.z,5.))*(.44+1.25*birth)*(1.+beat*.40+peak*.75);
 float core=pow(seed.w,16.);gl_PointSize=clamp(px*(.019+.099*core+.022*peak)*(1.-19.*tail)/max(v.w,.35),1.,41.*px/1080.);
 rgb=mix(vec3(.47,.72,1.2),vec3(1.6,.81,.23),step(.35,seed.z))*bright*(1.-66.*tail)*smoothstep(.005,.065,tip);
 flare=.33+.8*core;tilt=ang;soft=.3;
 if(v.w<.12 || h<0. || seed.x>birth)gl_Position=vec4(4,4,4,1);}

#version 330
in vec3 wp;out vec4 c;uniform sampler2D reflected;uniform sampler3D vol;uniform vec2 dims;
uniform vec3 eye,lightDir;uniform float t,dawn,day,pulse;
void main(){
 vec3 v=normalize(eye-wp);float dist=length(eye-wp);
 float a=wp.z*.72+wp.x*.21-t*.91,b=wp.x*1.19-wp.z*.15-t*.67;
 vec2 w=vec2(cos(a)*.17+.11*cos(b*2.+.4*t),sin(b)*.13+cos(a*1.81+b)*.09);
 float tiny=texture(vol,vec3(wp.xz*.097,t*.012)).r;
 vec3 norm=normalize(vec3(w.x*(.22+.18*tiny),1.,w.y*.36));
 float far=exp(-dist*.009);vec2 uv=gl_FragCoord.xy/dims;
 vec2 ripple=w*(.011+.024*far)*vec2(.8,1.)+vec2(tiny-.5)*.002;
 vec3 reflection=texture(reflected,clamp(uv+ripple,.001,.999)).rgb;
 float fres=.39+.59*pow(1.-abs(dot(v,norm)),3.);
 vec3 deep=mix(vec3(.007,.024,.069),vec3(.06,.135,.19),dawn);
 vec3 col=mix(deep,reflection,fres);
 float glint=pow(max(0.,dot(norm,normalize(lightDir+v))),130.);
 col+=vec3(1.,.60,.22)*glint*(.16+1.85*dawn)*(.5+tiny);
 col+=.020*vec3(.37,.53,1.)*(.5+.5*sin(a*2.1+3.*tiny))*far;
 c=vec4(mix(col,mix(vec3(.62,.52,.66),vec3(.91,.76,.73),tiny),day*.73),1.);
}

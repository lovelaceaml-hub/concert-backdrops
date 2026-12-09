#version 330
in vec3 wp,normal;out vec4 c;
uniform vec3 eye,lightDir;uniform float dawn,t,tree,mir,day,peak;uniform sampler3D vol;
float n(vec3 p){return texture(vol,p).r;}
void main(){
 if(mir>.5&&wp.y<-.15)discard;
 vec3 N=normalize(normal);if(tree>.5&&N.y<0.)N=-N;
 float alt=wp.y;float d=length(wp-eye);
 float coarse=n(wp*.019)*.59+n(wp*.081)*.28+n(wp*.32)*.13;
 float grit=n(wp*.81);float seam=n(wp*.046+vec3(0.,coarse*.14,0.));
 float snow=smoothstep(13.,34.,alt+(coarse-.5)*23.+10.*(N.y-.55))*
 smoothstep(.33,.77,N.y+.43*(seam-.5));
 float band=.5+.5*sin(wp.y*2.6+wp.x*.18+coarse*12.);
 vec3 rock=mix(vec3(.046,.053,.087),vec3(.19,.16,.187),coarse);
 rock*=.75+.2*band+.18*grit;
 vec3 snowBase=mix(vec3(.45,.56,.76),vec3(.9,.87,.82),coarse);
 vec3 surf=mix(rock,snowBase,snow);
 if(tree>.5)surf=mix(vec3(.008,.021,.035),vec3(.049,.088,.077),coarse);
 float sun=max(0.,dot(N,lightDir)),sky=.29+.60*max(0.,N.y);
 vec3 ambient=mix(vec3(.19,.245,.53),vec3(.52,.64,.90),dawn)*sky;
 vec3 key=mix(vec3(.44,.38,.59),vec3(1.9,1.13,.62),dawn);
 vec3 col=surf*(ambient+key*sun*(.42+1.20*dawn));
 float dust=exp(-abs(wp.x-4.*sin(wp.z*.045))*.064)*exp(-max(0.,alt)*.16);
 col+=vec3(.25,.108,.037)*dust*(.14+.86*dawn)*(.48+.52*sin(wp.z*.12+t*.57));
 vec3 fog=mix(vec3(.041,.044,.125),vec3(.63,.38,.27),dawn);
 float haze=1.-exp(-d*(.0048+.0018*dawn));
 col=mix(col,fog,haze*.78);
 if(day>.0)col=mix(col,mix(vec3(.31,.29,.47),vec3(.93,.73,.67),clamp(alt/50.+.2*sun,0.,1.)),day*.83);
 c=vec4(col,1.);
}

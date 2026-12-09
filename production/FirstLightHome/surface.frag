#version 330
uniform sampler2D skin;uniform vec3 eye;uniform float time,form,gain,accent;
in vec3 wp;in vec2 uv;in float metal;out vec4 col;
void main(){
 vec4 tex=texture(skin,uv,-.48);
 float frontier=(1.-uv.y)*.67+.14*sin(uv.x*4.)+.12*uv.x;
 if(frontier+.06>form || (metal<.5&&tex.a<.47))discard;
 vec3 derivatives=cross(dFdx(wp),dFdy(wp));vec3 N=derivatives*inversesqrt(max(dot(derivatives,derivatives),1.e-18));vec3 V=normalize(eye-wp);
 if(dot(N,V)<0.)N=-N;vec3 L=normalize(vec3(-.46,.63,.67));vec3 refl=reflect(-V,N);
 float edge=pow(max(0.,1.-abs(dot(N,V))),3.);
 float strip=exp(-abs(dot(refl,normalize(vec3(.73,.36,.59)))-.49)*12.);
 float second=exp(-abs(refl.y+.30+.13*refl.x)*17.);
 vec3 ink=pow(max(tex.rgb,vec3(0.)),vec3(2.05));
 vec3 gold=vec3(.80,.49,.17)*(.35+.65*max(0.,dot(N,L)))+vec3(1.24,.96,.57)*(.68*strip+.28*second+.23*edge);
 float gilded=smoothstep(.07,.38,tex.r-tex.b)*smoothstep(.20,.80,tex.r);
 vec3 face=ink*(.89+.18*max(dot(N,L),0.))*(1.-.055*edge)+gilded*(.15*strip+.065*second)*vec3(1.,.74,.30);
 if(metal>1.5&&metal<2.5)face=gold;
 if(metal>2.5&&metal<3.5)face=gold*vec3(.37,.30,.23)+vec3(.009,.006,.003);
 if(metal>3.5&&metal<4.5)face=vec3(.008,.013,.026)*(.72+.26*pow(.5+.5*sin(uv.x*95.+uv.y*130.),2.))+.010*strip;
 if(metal>4.5&&metal<5.5)face=ink*vec3(.98,.965,.925)+.006;
 if(metal>6.5)face+=gold*(.08+.25*strip)*gilded;
 if(metal>8.5){
   float diffuse=max(dot(N,L),0.);float soft=pow(max(dot(reflect(-L,N),V),0.),28.);
   face=mix(vec3(.062,.225,.015),vec3(.52,.79,.070),.24+.76*diffuse)
      +vec3(.68,.83,.47)*soft*.92+vec3(.34,.64,.16)*(.21*strip+.30*edge);
 }
 float heat=exp(-abs(frontier-form+.08)*38.)*(1.-step(.998,form));
 if(any(isnan(face))||any(isinf(face)))face=ink;
 // Preserve engraving, paper and case texture on fronts; the sidewalls catch the moving rim light.
 if(metal>1.5 && metal<4.5 && abs(dot(N,V))>.52){float strength=metal>3.5?.85:.71;face=mix(face,ink*(.95+.05*strip),strength);}
 if(metal>4.5 && metal<5.5)face=ink;
 col=vec4((face+heat*vec3(1.7,.89,.24)*(.72+.72*accent))*gain,-5.);
}

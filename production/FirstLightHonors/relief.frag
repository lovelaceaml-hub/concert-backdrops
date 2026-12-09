#version 330
uniform sampler2D skin;uniform vec3 eye;uniform float time,form,gain,accent;
in vec3 wp;in vec2 uv;in float metal;out vec4 col;
void main(){vec4 pigment=texture(skin,uv);
 float line=(1.-uv.y)*.67+.14*sin(uv.x*4.)+.12*uv.x;
 if(line+.06>form || (metal<.5&&pigment.a<.41))discard;
 vec3 deriv=cross(dFdx(wp),dFdy(wp));vec3 N=deriv*inversesqrt(max(dot(deriv,deriv),1.e-18));vec3 V=normalize(eye-wp);
 float glancing=pow(max(0.,1.-abs(dot(N,V))),2.8);
 float light=.81+.22*abs(dot(N,normalize(vec3(-.5,.7,.61))));
 float gold=max(0.,pigment.r-pigment.b);
 vec3 pigmentLinear=pow(pigment.rgb,vec3(1.8));
 vec3 face=pigmentLinear*vec3(.90,.86,.81)*light+.009+vec3(.22,.14,.044)*gold;
 float glint=pow(max(0.,dot(reflect(-V,N),normalize(vec3(-.32,.56,.78)))),20.);
 face+=glint*(.12+gold*.80)*vec3(1.,.83,.56);
 vec3 side=vec3(.18,.093,.037)+vec3(.86,.49,.20)*(glancing+.38*glint);
 vec3 c=mix(face,side,metal);float hot=exp(-abs(line-form+.08)*38.)*(1.-step(.997,form));
 if(any(isnan(c))||any(isinf(c)))c=face;col=vec4((c+hot*vec3(1.7,.89,.24))*gain*(1.+.07*accent),1);}

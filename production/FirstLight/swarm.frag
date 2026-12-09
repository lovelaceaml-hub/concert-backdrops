#version 330
in vec3 rgb;in float flare,tilt,soft;out vec4 c;
void main(){
 vec2 q=gl_PointCoord*2.-1.;float d=length(q);
 q=mat2(cos(tilt),-sin(tilt),sin(tilt),cos(tilt))*q;
 float disc=exp(-dot(q,q)*(21.-6.*soft))+.18*exp(-dot(q,q)*3.9);
 float ray=exp(-abs(q.x)*46.)*exp(-abs(q.y)*3.6)+exp(-abs(q.y)*49.)*exp(-abs(q.x)*2.7);
 vec2 d2=mat2(.707,-.707,.707,.707)*q;
 ray+=.38*(exp(-abs(d2.x)*60.-abs(d2.y)*5.5)+exp(-abs(d2.y)*61.-abs(d2.x)*5.5));
 float edge=1.-smoothstep(.76,1.,d);
 c=vec4(rgb*(disc+flare*ray)*edge,1.);
}

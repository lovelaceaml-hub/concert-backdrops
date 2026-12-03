in vec3 strip;
out vec3 at;
out vec3 material;
void main(){
    float u=strip.x, v=strip.y, lane=strip.z;
    float t=seconds, a=2.0*PI*u;
    float m=embrace(t);
    float phase=lane*.34+t*.55;
    vec3 path=normalize(vec3(cos(a),-sin(a),.41*sin(a+lane*.32)))*(1.29+.14*lane);
    vec3 base=heart(u,lane);
    vec3 tangent=normalize(heart(fract(u+.001),lane)-heart(fract(u-.001),lane));
    vec3 edge=normalize(cross(tangent,normalize(eye)));
    float width=(.078+.014*lane)*(.65+.35*cos(a*3.0+phase));
    vec3 fold=edge*(v-.5)*width+normalize(eye)*sin(a*9.0+phase+v*6.0)*width*.41;
    at=mix(path,base*(1.0+lane*.035),m)+fold;
    vec3 delta=at-eye;
    float depth=dot(delta,forward);
    vec2 screen=vec2(dot(delta,right)/(lens*res.x/res.y),dot(delta,up)/lens);
    gl_Position=vec4(2.0*screen+(2.0*shift-1.0)*depth,depth-.012,depth);
    material=strip;
}

in vec3 strip;
out vec3 at;
out vec3 material;
void main(){
    float u=strip.x, v=strip.y, band=strip.z;
    float t=seconds;
    float opening=ramp(8.20,12.85,t);
    float x=mix(-1.65,1.62,u);
    float z=0.34+0.115*sin(u*9.8+0.16*t+band)+0.093*sin(19.0*u-0.22*t+band*.7);
    z+=band*.114+.024*sin(u*46.0+band*1.8-0.45*t);
    if(band>=3.0) z-=1.27+(band-3.0)*.20;
    float height=(0.245+0.058*sin(15.0*u+band)+0.044*sin(30.0*u+t*.39))*mix(.71,1.15,opening);
    if(band>=3.0) height*=.70;
    float lift=0.023+v*height;
    vec3 n=normalize(vec3(x,-1.0,z));
    vec3 wing=vec3(.03*sin(u*15.0+t*.4),.022*sin(u*19.0+band),.026*cos(u*14.0+band));
    at=(1.0+lift)*n+wing*v;
    vec3 dir=at-eye;
    float depth=dot(dir,forward);
    float s=res.x/res.y;
    vec2 projected=vec2(dot(dir,right)/(lens*s),dot(dir,up)/lens);
    gl_Position=vec4(2.0*projected+(2.0*shift-1.0)*depth,depth-.012,depth);
    material=strip;
}

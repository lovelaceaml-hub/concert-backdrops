uniform vec2 res;
uniform vec3 eye, forward, right, up;
uniform vec2 shift;
uniform float lens, seconds, energy, attack, shot, heart_peak, sample_length;
const float PI=3.14159265359;
float ramp(float a,float b,float v) { return smoothstep(a,b,v); }
vec2 sphere(vec3 o,vec3 d,float r) {
    float b=dot(o,d), q=b*b-dot(o,o)+r*r;
    return q<0.0 ? vec2(-1.0) : vec2(-b-sqrt(q),-b+sqrt(q));
}
vec2 coords(vec3 n,float spin){
    return vec2(atan(n.y,n.x)/(2.0*PI)+0.5+spin,acos(clamp(n.z,-1.0,1.0))/PI);
}
vec3 viewRay(vec2 uv){
    vec2 v=uv-shift;
    return normalize(forward+lens*(right*v.x*res.x/res.y+up*v.y));
}
float hash(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float hash3(vec3 p){ p=fract(p*.1031); p+=dot(p,p.yzx+33.33); return fract((p.x+p.y)*p.z); }
float noise(vec3 p){
    vec3 i=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    float a=mix(hash3(i),hash3(i+vec3(1,0,0)),f.x);
    float b=mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x);
    float c=mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x);
    float d=mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x);
    return mix(mix(a,b,f.y),mix(c,d,f.y),f.z);
}
float embrace(float t) { return ramp(heart_peak-4.06,heart_peak,t); }
vec3 heart(float u,float lane){
    float a=2.0*PI*u, w=sin(a);
    float x=1.63*w*w*w;
    float y=(13.0*cos(a)-5.0*cos(a*2.0)-2.0*cos(a*3.0)-cos(a*4.0))*0.101+0.43;
    float z=0.02+0.14*sin(a*2.0+lane)+0.20*cos(a);
    return right*x+up*y+normalize(eye)*z;
}
vec3 palette(float i){
    if(i<0.5)return vec3(.83,.102,.114);
    if(i<1.5)return vec3(.88,.47,.11);
    if(i<2.5)return vec3(.93,.64,.061);
    if(i<3.5)return vec3(.102,.49,.102);
    if(i<4.5)return vec3(.12,.45,.97);
    if(i<5.5)return vec3(.13,.19,.92);
    if(i<6.5)return vec3(.35,.14,.92);
    if(i<7.5)return vec3(.86,.12,.39);
    if(i<8.5)return vec3(.071,.19,.57);
    return vec3(1.0,.69,.21);
}

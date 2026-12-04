uniform vec2 resolution;
uniform vec3 eye, forward, right, up, center;
uniform float time, radius, finale, peak, piano;
const float PI = 3.14159265359;
const float TAU = 6.28318530718;
const float LENS = .79;

vec3 srgb(vec3 v) {return pow(max(v,0.),vec3(2.2));}
float hash(vec2 p) {return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
vec4 project(vec3 p) {
    vec3 delta = p-eye;
    float depth = dot(delta,forward);
    vec2 film = vec2(dot(delta,right)*resolution.y/resolution.x,dot(delta,up));
    return vec4(2.*film/LENS,depth*1.006-.18,depth);
}
vec3 facing(vec3 p) {return right*p.x+up*p.y-forward*p.z;}
vec3 campaign(int i) {
    const vec3 hues[9] = vec3[9](
        vec3(1.,.294,.353), vec3(1.,.686,.298), vec3(1.,.804,.004),
        vec3(.157,.733,.290), vec3(.239,.706,1.), vec3(.388,.478,1.),
        vec3(.655,.408,1.), vec3(1.,.337,.667), vec3(.188,.302,.608));
    return srgb(hues[i]);
}

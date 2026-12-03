in vec2 corner;
uniform float word_index;
out vec2 uv;
out vec3 at;
out float facing;
void main(){
    float a=word_index*1.43+seconds*.145;
    vec3 origin=vec3(1.31*sin(a),-1.07*cos(a),.11+.53*sin(a*.84+word_index*.4));
    origin*=1.19;
    if(shot>1.5){
        vec3 outer=right*(1.84*cos(a))+up*(1.49*sin(a)+.29)+normalize(eye)*.03;
        origin=mix(origin,outer,embrace(seconds)*.91);
    }
    float scale=shot<1.5?.116:.268;
    at=origin+right*corner.x*scale+up*corner.y*scale*.33;
    vec3 v=at-eye;
    float d=dot(v,forward);
    facing=smoothstep(.19,.52,d);
    if(sample_length>30.0){
        vec3 center=origin-eye;
        float z=max(dot(center,forward),.05);
        vec2 span=vec2(lens*res.x/res.y,lens)*z;
        vec2 box=vec2(scale,scale*.33)/span;
        vec2 screen=vec2(dot(center,right),dot(center,up))/span+shift;
        vec2 inside=min(screen,1.0-screen)-box;
        facing*=smoothstep(.018,.073,min(inside.x,inside.y));
    }
    vec2 xy=vec2(dot(v,right)/(lens*res.x/res.y),dot(v,up)/lens);
    gl_Position=vec4(2.0*xy+(2.0*shift-1.0)*d,d-.012,d);
    uv=corner*.5+.5;
}

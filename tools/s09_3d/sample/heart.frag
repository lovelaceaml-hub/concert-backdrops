in vec3 at, material;
out vec4 rgba;
void main(){
    vec3 delta=at-eye;
    float d=length(delta);
    vec2 planet=sphere(eye,delta/d,1.002);
    if(planet.x>0.0 && planet.x<d) discard;
    float u=material.x,v=material.y,lane=material.z;
    float grow=ramp(18.1+lane*.34,21.5+lane*.58,seconds);
    float center=.44+.10*sin(u*49.0-seconds*1.80+lane);
    float silk=exp(-pow((v-center)/.29,2.0))*ramp(.01,.14,v)*(1.0-ramp(.86,.99,v));
    float thread=exp(-pow((v-center)/.046,2.0));
    float streak=.59+.41*sin(u*109.0+lane*2.7-seconds*3.6);
    vec3 shade=lane<.5?vec3(1.43,.40,.094):lane<1.5?vec3(1.21,.18,.36):vec3(1.28,.66,.26);
    float impact=exp(-pow((seconds-heart_peak)/.74,2.0));
    float proximity=shot>2.5?.63:1.0;
    rgba=vec4(shade*grow*proximity*(silk*.74+thread*.78)*(.51+.33*streak+.26*energy+.21*attack+.21*impact),1.0);
}

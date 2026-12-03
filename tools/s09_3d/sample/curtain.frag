in vec3 at;
in vec3 material;
out vec4 rgba;
void main(){
    vec3 dir=at-eye;
    float distance=length(dir);
    vec2 earth=sphere(eye,dir/distance,1.001);
    if(earth.x>0.0 && earth.x<distance) discard;
    float u=clamp(material.x,0.0,1.0), v=clamp(material.y,0.0,1.0), band=material.z;
    float t=seconds;
    float entrance=ramp(5.70+band*0.54,10.5+band*0.92,t);
    float travel=ramp(-.11,.16,ramp(6.7+band,12.4+band,t)*1.24-u);
    if(band>=3.0) entrance*=ramp(20.4,25.4,t);
    float scaffold=pow(1.0-v,2.08)*ramp(0.0,0.095,v);
    float hem=exp(-pow((v-.082)/.043,2.0));
    float drape=0.36+.4*noise(vec3(u*54.0,t*.44,band*8.0))+0.25*sin(u*211.0+t*2.5+band);
    float silk=.53+.31*sin(u*763.0+12.0*sin(u*21.0+band)+t*2.5)+.16*sin(u*1280.0-t*1.75);
    float glow=(scaffold*.67+hem*.21)*drape*silk;
    float sweep=.54+.46*sin(9.0*u-.89*t+band*.84);
    float depthFalloff=1.0/(1.0+max(0.0,distance-.32)*.24);
    float curveFade=ramp(0.0,.17,u)*(1.0-ramp(.83,1.0,u));
    vec3 core=band>=3.0?vec3(.70,.42,.10):mix(vec3(.024,.70,.43),vec3(.60,.96,.29),hem*.80);
    vec3 top=mix(vec3(.13,.24,.90),vec3(.49,.055,.62),.42+.19*sin(band));
    if(sample_length>30.0){
        float noon=ramp(33.0,54.0,t)*(1.0-ramp(68.0,78.0,t));
        core=mix(core,vec3(.22,.68,.98)+vec3(.41,.25,.03)*hem,noon*.80);
        top=mix(top,vec3(.71,.24,.50),noon*.83);
        entrance*=1.0-ramp(65.05,67.06,t)*.72;
        entrance*=1.0+ramp(68.60,71.04,t)*1.94;
    }
    vec3 color=mix(core,top,ramp(.13,.77,v));
    color+=vec3(.18,.11,.02)*sweep*hem;
    float score=.78+.56*energy+.34*attack*sweep;
    float wide=shot>1.5?1.08:0.98;
    rgba=vec4(color*glow*curveFade*travel*entrance*score*depthFalloff*wide*1.88,1.0);
}

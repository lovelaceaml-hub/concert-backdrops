uniform sampler2D landmap;
in vec3 surface, norm, location;
in vec2 material;
flat in int hue;
in float seated;
out vec4 outColor;
void main() {
    vec3 n=normalize(norm), eyeLine=normalize(eye-location);
    vec3 key=normalize(vec3(-.44,.68,.65));
    vec3 bounce=normalize(vec3(.79,-.24,-.30));
    float diffuse=max(dot(n,key),0.);
    float edge=pow(1.-max(dot(n,eyeLine),0.),3.);
    float spec=pow(max(dot(n,normalize(key+eyeLine)),0.),59.);
    float latitude=asin(clamp(surface.y,-1.,1.));
    float longitude=atan(surface.x,surface.z);
    vec2 map=vec2(fract(longitude/TAU+.61),.5-latitude/PI);
    float land=smoothstep(.16,.86,texture(landmap,map).r);
    float grain=sin(surface.y*143.+surface.x*18.+sin(surface.z*69.));
    float silk=sin(surface.x*127.+cos(surface.z*23.)*4.);
    vec3 water=srgb(mix(vec3(.12,.29,.55),vec3(.23,.59,.73),.52+.14*grain+.10*silk));
    vec3 terrain=srgb(mix(vec3(.35,.61,.51),vec3(.76,.77,.51),.47+.15*grain+.15*silk));
    vec3 tint=campaign(hue);
    vec3 paint=mix(mix(water,terrain,land),tint,.18+.48*(1.-seated));
    float bevel=material.x;
    vec3 glaze=vec3(.95,.50,.25);
    vec3 c=paint*(.29+diffuse*(.81+.35*peak)+max(dot(n,bounce),0.)*.33);
    c+=vec3(.98,.74,.54)*spec*(.42+.32*peak);
    float meeting=max(max(exp(-pow((time-17.5)/.39,2.)),exp(-pow((time-23.8)/.39,2.))),
                      max(exp(-pow((time-29.1)/.39,2.)),exp(-pow((time-36.8)/.51,2.))));
    c+=mix(tint,glaze,.47)*bevel*(.10+.64*diffuse+.78*peak+.22*piano+.83*meeting);
    c+=mix(tint,vec3(.14,.36,.88),.61)*edge*.24;
    c*=mix(.77,1.,material.y);
    outColor=vec4(mix(c,vec3(.85,.38,.31),smoothstep(.45,.93,finale)),1.);
}

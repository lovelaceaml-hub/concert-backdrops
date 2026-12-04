uniform sampler2D landmap;
uniform bool mirror;
uniform float warmth;
in vec3 surface, norm, location;
in vec2 material;
flat in int hue;
in float seated;
out vec4 outColor;
float h(vec3 p) {p=fract(p*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
float mineral(vec3 p){
    vec3 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+1.),f.x),f.y),f.z);
}
void main() {
    vec3 n=normalize(norm);
    vec3 view=normalize(eye-location);
    vec3 warm=normalize(vec3(2.8,2.4,2.)-location);
    vec3 rim=normalize(vec3(-2.8,.58,-1.6)-location);
    vec3 rim2=normalize(vec3(-1.1,2.,3.9)-location);
    float nl=max(dot(n,warm),0.);
    float nr=max(dot(n,rim),0.);
    float grazing=pow(1.-max(dot(n,view),0.),3.3);
    float gloss=pow(max(dot(n,normalize(warm+view)),0.),69.);
    float soft=pow(max(dot(n,normalize(warm+view)),0.),13.);
    float blueSpec=pow(max(dot(n,normalize(rim2+view)),0.),44.);
    vec2 uv=vec2(fract(atan(surface.x,surface.z)/TAU+.49),
                 .5-asin(clamp(surface.y,-1.,1.))/PI);
    float raw=texture(landmap,uv).r;
    float land=smoothstep(.19,.81,raw);
    float coast=pow(1.-abs(raw*2.-1.),4.5);
    vec2 meridians=abs(fract(uv*vec2(24.,12.)+.5)-.5);
    vec2 foot=max(fwidth(uv)*vec2(24.,12.),vec2(.0001));
    vec2 line=1.-smoothstep(vec2(.01),vec2(.01)+foot,meridians);
    float engraving=max(line.x,line.y)*(.24+.22*land);
    float cloud=mineral(surface*8.5+mineral(surface*19.)*.72);
    float stone=mineral(surface*62.);
    float pores=mineral(surface*210.);
    vec3 tint=campaign(hue);
    vec3 ocean=mix(vec3(.009,.034,.068),vec3(.027,.13,.19),cloud);
    vec3 terrain=mix(vec3(.10,.17,.14),vec3(.46,.43,.25),cloud*.81+stone*.19);
    vec3 enamel=mix(ocean,terrain,land);
    enamel=mix(enamel,tint,.05+(1.-seated)*.23);
    vec3 c=enamel*(vec3(.14,.21,.37)+nl*vec3(1.32,.92,.58)+nr*vec3(.23,.29,.63));
    c*=.69+.32*stone+.15*pores;
    c+=coast*vec3(.29,.19,.078)*(.26+nl*.59);
    c=mix(c,c*.69+vec3(.11,.067,.033)*nl,engraving);
    c+=vec3(1.,.69,.42)*(gloss*.58+soft*.12)*(.82+.55*warmth);
    c+=vec3(.30,.51,.93)*blueSpec*.18+vec3(.16,.33,.70)*nr*grazing*.23;
    float contact=exp(-pow((time-11.58)/.71,2.));
    float arc=exp(-abs(surface.x+.50-.75*smoothstep(10.8,15.6,time))*8.);
    vec3 metal=mix(vec3(.26,.103,.04),vec3(.94,.52,.185),nl);
    metal*=.52+.58*stone;
    metal+=vec3(1.10,.68,.27)*(gloss*.89+soft*.24+contact*arc*.44);
    metal+=tint*(.072+.26*arc*warmth);
    c=mix(c,metal,material.x*.95);
    c=mix(c,c*.46+vec3(.052,.025,.017),1.-material.y);
    // The two streams light the same surface they have just joined.
    float arrived=smoothstep(18.6,23.4,time);
    float lift=exp(-pow((time-24.)/1.22,2.));
    vec3 gold=normalize(center-right*1.34+up*.58-location);
    vec3 rose=normalize(center+right*1.40+up*.54-location);
    vec3 rimColor=vec3(.36,.171,.063)*max(dot(n,gold),0.)
                 +vec3(.29,.065,.124)*max(dot(n,rose),0.);
    c+=rimColor*arrived*(.20+.21*grazing+.21*lift);
    if(mirror) {
        float fade=exp(-max(location.y+1.50,0.)*1.19);
        outColor=vec4(c*.74,fade*.62*(1.-world));
    } else outColor=vec4(c,1.);
}

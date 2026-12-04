in vec2 uv;
out vec4 outColor;
float noise(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float stars(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    vec2 origin=vec2(hash(i+17.),hash(i-11.))*.64+.18;
    vec2 d=f-origin;
    return exp(-dot(d,d)*220.)*pow(hash(i+8.),12.);
}
void main() {
    vec2 p=uv;
    p.x+=time*.0014;
    p.y+=.065*sin(p.x*3.2);
    float cloud=noise(p*vec2(7.,14.))*.50+noise(p*vec2(22.,39.))*.32+
                noise(p*vec2(58.,106.))*.18;
    float broad=exp(-abs(p.y-.39-(p.x-.47)*.22)*6.);
    float warm=exp(-length((uv-vec2(.91,.40))*vec2(1.13,1.62))*2.8);
    vec3 night = mix(srgb(vec3(.033,.047,.115)),srgb(vec3(.22,.15,.31)),broad*cloud);
    night+=vec3(.22,.072,.042)*warm*(.25+.55*peak);
    night+=vec3(.19,.31,.63)*stars((p+vec2(0.,.015))*vec2(181.,112.));
    night+=vec3(.10,.045,.03)*stars((p-vec2(.11,.02))*vec2(281.,162.));
    vec3 day=mix(srgb(vec3(.98,.74,.67)),srgb(vec3(.54,.80,1.)),smoothstep(.30,.92,uv.y));
    day=mix(day,srgb(vec3(.73,.70,.94)),1.-smoothstep(-.10,.30,uv.y));
    day=mix(day,srgb(vec3(1.,.96,.88)),smoothstep(.34,.74,cloud)*.44+.19*warm);
    outColor=vec4(mix(night,day,finale),1.);
}

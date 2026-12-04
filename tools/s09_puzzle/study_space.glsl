float grain(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float starNoise(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    vec2 offset=vec2(hash(i+14.),hash(i-9.))*.82+.08;
    vec2 d=f-offset;
    return exp(-dot(d,d)*207.)*pow(hash(i+1.),16.);
}
vec3 orbitSky(vec3 ray){
    vec2 coord=vec2(atan(ray.x,ray.z),asin(ray.y));
    vec2 q=coord*vec2(3.0,6.2);
    float band=exp(-pow((ray.y+.08+ray.x*.26)*5.3,2.));
    float variation=grain(q*.57)*.49+grain(q*1.94)*.30+grain(q*6.72)*.21;
    vec3 base=vec3(.003,.0055,.015)+vec3(.054,.029,.080)*band*pow(variation,2.3);
    float stars1=starNoise(coord*vec2(178.,134.));
    float stars2=starNoise(coord*vec2(286.,298.)+14.3);
    base+=vec3(.33,.45,.83)*stars1+vec3(.68,.40,.30)*stars2*.60;
    float light=dot(ray,normalize(sunrise));
    float corona=pow(max(light,0.),22.);
    float core=pow(max(light,0.),1220.);
    float halo=pow(max(light,0.),210.);
    float flare=dawn*(.65+.35*smoothstep(23.9,26.5,time));
    vec2 delta=vec2(dot(ray-sunrise,right),dot(ray-sunrise,up));
    float streak=exp(-abs(delta.y+delta.x*.031)*176.0)
                 *exp(-abs(delta.x)*16.0)*pow(max(light,0.),9.);
    vec3 sun=vec3(.63,.19,.041)*corona*.31+
             vec3(.91,.35,.065)*halo*.83+vec3(1.,.67,.31)*core*3.4;
    sun+=vec3(.76,.31,.071)*streak*.30;
    return base+sun*flare;
}

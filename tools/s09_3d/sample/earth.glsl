uniform sampler2D landmap, cloudmap;
out vec4 rgba;
float cloudDensity(vec3 at, float t) {
    float h=length(at)-1.0;
    vec3 n=normalize(at);
    float warp=noise(at*29.0+vec3(0.0,t*0.11,0.0));
    vec3 q=at*81.0+warp*2.35;
    float detail=noise(q)*0.72+noise(q*2.42)*0.28;
    float face=texture(cloudmap,coords(n,0.065+t*0.00023)).r;
    float storm=(1.0-ramp(7.4,13.2,t))*0.24;
    float shape=ramp(0.001,0.005,h)*(1.0-ramp(0.010,0.027,h));
    return shape*ramp(0.42,0.84,detail*0.72+face*0.58+storm);
}
vec3 starfield(vec3 ray){
    vec2 c=coords(ray,0.0)*vec2(715.0,390.0);
    vec2 f=fract(c), g=floor(c);
    float n=hash(g+vec2(11.0,4.0));
    vec2 pos=vec2(hash(g+0.5),hash(g+18.0))*0.8+0.10;
    vec2 d=f-pos;
    float star=exp(-dot(d,d)*195.0)*pow(n,21.0);
    return mix(vec3(0.2,0.38,0.78),vec3(0.94,0.73,0.49),hash(g+9.0))*star*0.44;
}
void main() {
    vec2 uv=gl_FragCoord.xy/res;
    vec3 rd=viewRay(uv);
    float t=seconds;
    vec3 sun=normalize(mix(vec3(-0.86,-0.09,0.42),vec3(-0.67,-0.51,0.58),ramp(8.0,22.0,t)));
    // Follow the daylit side in the extended orbit. The sun turns gradually
    // with the camera through the middle passage and steadies for the climax.
    if(sample_length>30.0){
        vec3 lightFrom=normalize(eye);
        vec3 morning=normalize(lightFrom*.78-right*.51+up*.44);
        sun=normalize(mix(sun,morning,ramp(28.4,43.5,t)*(1.0-ramp(70.0,79.2,t))*.86));
    }
    float facing=dot(rd,sun);
    float dust=noise(rd*9.5)*0.67+noise(rd*24.0)*0.33;
    float nebula=exp(-pow(dot(rd,normalize(vec3(0.52,0.16,0.83)))*2.7,2.0))*dust;
    vec3 light=vec3(0.0015,0.0025,0.0068)+vec3(0.0072,0.0098,0.028)*nebula;
    light+=starfield(rd);
    float solar=pow(max(0.0,facing),335.0);
    float mist=pow(max(0.0,facing),13.0);
    float daybreak=ramp(8.1,14.8,t);
    light+=(vec3(1.0,0.47,0.18)*solar*2.3+vec3(0.15,0.072,0.021)*mist)*(0.24+0.82*daybreak);
    vec2 hit=sphere(eye,rd,1.0);
    vec2 atmos=sphere(eye,rd,1.082);
    if(hit.x>0.0){
        vec3 n=normalize(eye+rd*hit.x);
        vec2 map=coords(n,0.08);
        vec3 albedo=pow(texture(landmap,map).rgb,vec3(2.25));
        float land=ramp(-0.07,0.14,albedo.r-albedo.b);
        float day=dot(n,sun);
        float morning=ramp(-0.20,0.64,day);
        albedo=mix(albedo*vec3(0.34,0.53,0.76),albedo,land);
        light=albedo*mix(vec3(0.12,0.19,0.31),vec3(1.36,1.19,0.95),morning)*(0.26+0.74*morning);
        float gloss=pow(max(0.0,dot(reflect(-sun,n),-rd)),45.0)*(1.0-land);
        light+=vec3(0.18,0.29,0.42)*gloss*morning*0.53;
        float spread=ramp(12.3,25.2,t);
        float field=noise(n*19.0+vec3(3.0,9.0,16.0));
        float petal=noise(n*405.0+field*4.9)*.64+noise(n*191.0)*.36;
        float bloom=ramp(.395,.635,field)*ramp(.22,.79,petal)*pow(land,.57)*spread;
        vec3 flowers=mix(vec3(1.16,.24,.31),vec3(1.0,.69,.16),ramp(.40,.80,noise(n*61.0)));
        flowers=mix(flowers,vec3(.29,.65,.18),ramp(.56,.91,field));
        light=mix(light,flowers*(.65+.32*morning),bloom*.88);
        float coastal=exp(-abs(albedo.r-albedo.b+.018)*23.0);
        float glint=ramp(.81,.99,noise(n*290.0+vec3(t*.58)));
        light+=coastal*glint*vec3(.25,.53,.42)*morning*(.23+.77*spread);
        float edge=pow(1.0-max(dot(-rd,n),0.0),3.5);
        light+=edge*mix(vec3(0.021,0.11,0.34),vec3(0.84,0.40,0.16),ramp(-0.01,0.58,day))*0.46;
    }
    vec2 deck=sphere(eye,rd,1.026);
    if(deck.x>=0.0){
        float far=hit.x>0.0?hit.x:deck.y;
        float end=min(far,deck.y);
        float step=(end-deck.x)/5.0;
        if(shot<1.5){
            for(int i=4;i>=0;i--){
                vec3 at=eye+rd*(deck.x+(float(i)+0.5)*step);
                float den=cloudDensity(at,t);
                float shadow=cloudDensity(at+sun*0.008,t);
                float day=dot(normalize(at),sun);
                float bounce=den*0.49-shadow*0.43;
                float silver=ramp(-0.18,0.49,day);
                vec3 cold=vec3(0.034,0.048,0.108);
                vec3 warm=mix(vec3(.25,.30,.52),vec3(.90,.63,.36),daybreak);
                vec3 fill=mix(cold,warm,silver)*(0.55+max(0.0,bounce)*1.4);
                light=mix(light,fill,1.0-exp(-step*120.0*den));
            }
        } else {
            vec3 n=normalize(eye+rd*deck.x);
            vec2 cloud=coords(n,0.083+t*.00028);
            float c=texture(cloudmap,cloud).r;
            float shade=texture(cloudmap,cloud+vec2(.0019,-.0013)).r;
            float day=dot(n,sun);
            vec3 fill=mix(vec3(.024,.046,.10),vec3(.86,.76,.62),ramp(-.13,.74,day));
            light=mix(light,fill*clamp(.68+(c-shade),.3,1.0),ramp(.044,.95,c)*.91);
        }
    }
    if(atmos.y>0.0){
        float near=max(0.0,atmos.x), far=hit.x>0.0?hit.x:atmos.y;
        float step=max(0.0,far-near)/7.0;
        for(int i=0;i<7;i++){
            vec3 at=eye+rd*(near+(float(i)+0.5)*step);
            float altitude=max(0.0,length(at)-1.0);
            float day=dot(normalize(at),sun);
            vec3 col=mix(vec3(.06,.19,.65),mix(vec3(.25,.33,.66),vec3(.84,.43,.15),daybreak),ramp(.02,.71,day));
            light+=exp(-altitude*71.0)*step*2.2*col*(.29+.71*ramp(-.29,.65,day));
        }
    }
    if(hit.x<0.0){
        vec2 q=uv-vec2(0.77,0.57);
        float width=atan(q.y,q.x);
        float rays=.73+.15*cos(width*7.0+.6)+.12*cos(width*13.0+.07*t);
        light+=vec3(.018,.009,.038)*exp(-length(q*vec2(.82,1.26))*7.6)*rays;
    }
    rgba=vec4(light,1);
}

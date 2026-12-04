in vec2 uv;
out vec4 outColor;
uniform float floorLevel, warmth;
float grain(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
vec3 chamber(vec3 ray) {
    float warm=exp(-pow(length((ray.xy-vec2(.49,.24))*vec2(2.8,3.2)),2.));
    float blue=exp(-pow(length((ray.xy+vec2(.36,.18))*vec2(2.,3.2)),2.));
    vec3 colored=vec3(.006,.008,.021)+vec3(.018,.029,.080)*blue+
                 vec3(.066,.025,.012)*warm*(.83+warmth);
    float curtain=pow(.55+.45*cos(ray.x*26.+sin(ray.y*5.)),8.);
    vec2 q=ray.xy-vec2(.46,.20);
    float aura=exp(-dot(q*vec2(4.2,6.5),q*vec2(4.2,6.5)));
    colored+=vec3(.28,.105,.036)*aura*(.45+warmth*.47);
    colored+=vec3(.17,.073,.026)*exp(-length(q*vec2(14.,6.))*3.);
    colored+=vec3(.032,.019,.053)*exp(-pow((ray.y+.12-ray.x*.21)*15.,2.));
    colored+=vec3(.010,.028,.056)*exp(-pow((ray.y+.08+ray.x*.50)*7.,2.));
    return colored+vec3(.021,.012,.032)*curtain*max(ray.y+.22,0.);
}
void main(){
    vec2 film=(uv-.5)*vec2(resolution.x/resolution.y,1.)*LENS;
    vec3 ray=normalize(forward+right*film.x+up*film.y);
    vec3 light=chamber(ray);
    float distance=(floorLevel-eye.y)/min(ray.y,-.0001);
    vec3 at=eye+distance*ray;
    if(ray.y<-.008 && distance<95.){
        vec2 p=at.xz;
        float fall=exp(-dot(p,p)*.21);
        float pool=exp(-dot(p-vec2(1.3,-1.2),p-vec2(1.3,-1.2))*.43);
        float shimmer=grain(p*27.)*.32+grain(p*96.)*.16+
                       grain(p*vec2(1.8,3.7)+grain(p*1.2))*.52;
        vec3 reflected=chamber(reflect(ray,vec3(0.,1.,0.)));
        float edge=pow(1.-abs(ray.y),4.);
        vec3 stone=vec3(.009,.014,.024)*(1.+shimmer*.67)*(.37+.63*fall)
              + vec3(.21,.091,.034)*pool*(.74+warmth)
              + reflected*(.43+edge*.57);
        float veins=pow(.5+.5*cos(p.x*8.+p.y*4.+shimmer*8.),16.);
        stone+=vec3(.024,.016,.012)*veins*fall;
        light=mix(light,stone,1.-smoothstep(17.,75.,distance));
        float thin=exp(-abs(length(p)-2.54)*970.);
        float thin2=exp(-abs(length(p)-2.60)*940.);
        float outer=exp(-abs(length(p)-2.68)*690.);
        float theta=atan(p.x,p.y);
        float tick=pow(.5+.5*cos(theta*126.),14.)*step(2.60,length(p))*step(length(p),2.68);
        float etched=(thin+thin2*.6+outer*.32+tick*.65)*fall;
        light+=vec3(.27,.15,.075)*etched*(.32+.30*pool);
    }
    outColor=vec4(light,1.);
}

in vec3 surface, place;
out vec4 light;
uniform sampler2D atlas, clouds, landmap, elevation;
uniform float shell;
uniform float atmosphereOpacity;
void main(){
    vec3 n=normalize(surface);
    vec3 view=normalize(eye-place);
    float facing=dot(n,view);
    if(facing<=0.) discard;
    vec3 source=normalize(sunrise);
    float s=dot(n,source);
    float day=smoothstep(-.20,.62,s);
    float azimuth=atan(n.x,n.z);
    float start=smoothstep(12.7,22.7,time);
    float front=-1.18+2.6*start;
    float spread=smoothstep(front+.28,front-.26,azimuth+.19*n.y);
    float appearance=max(spread*smoothstep(14.,18.,time),smoothstep(17.9,22.7,time));
    vec2 coords=mapEarth(n,(time-13.)*.0043);
    if(shell>1.03){
        float edge=pow(1.-facing,3.4);
        float sunlight=smoothstep(-.43,.82,s);
        vec3 cold=vec3(.063,.20,.65);
        vec3 warm=mix(vec3(.29,.31,.62),vec3(1.16,.47,.16),dawn);
        float ray=pow(max(dot(view,-source),0.),6.);
        float halo=pow(max(dot(view,-source),0.),21.)*dawn;
        vec3 air=mix(cold,warm,sunlight)*edge*(.51+.30*ray+.61*halo);
        float fade=appearance*smoothstep(16.3,22.,time);
        light=vec4(air*fade*atmosphereOpacity,0.);
        return;
    }

    vec3 base=srgb(texture(atlas,coords).rgb);
    float land=smoothstep(.1,.9,texture(landmap,coords).r);
    vec3 fillSource=normalize(-right*.41+up*.76-forward*.57);
    float bounce=max(dot(n,fillSource),0.);
    float oceanEnergy=dot(base,vec3(.218,.646,.136));
    vec3 ocean=mix(vec3(.003,.016,.043),vec3(.017,.076,.135),sqrt(oceanEnergy));
    vec3 relief=vec3(texture(elevation,coords+vec2(.0018,0.)).r,
                     texture(elevation,coords+vec2(0.,.0018)).r,
                     texture(elevation,coords).r);
    float incline=clamp((relief.x-relief.z)*.64+(relief.y-relief.z)*.48,-.20,.25);
    vec3 terrain=base*vec3(1.08,1.03,.90)*(1.+land*incline*.72);
    vec3 earthfill=vec3(.11,.20,.40)+bounce*vec3(.39,.42,.47);
    vec3 col=mix(ocean,terrain,land)*(earthfill+day*vec3(1.13,.97,.75));
    float gloss=pow(max(dot(n,normalize(view+source)),0.),49.)*(1.-land);
    float scattered=pow(max(dot(n,normalize(view+source)),0.),8.)*(1.-land);
    col+=vec3(.86,.57,.33)*(gloss*.43+scattered*.028)*smoothstep(-.03,.64,s);

    vec2 moving=coords+vec2(-time*.00092,.007*sin(time*.041));
    float cloudTexture=texture(clouds,moving).r;
    float second=texture(clouds,moving*vec2(1.,1.07)+vec2(.11,.015)).r;
    float height=smoothstep(.073,.80,cloudTexture*.87+second*.13);
    float shadow=texture(clouds,moving+vec2(-.004,.0037)).r;
    col*=1.-smoothstep(.23,.90,shadow)*.29*(.35+.65*day);
    vec3 cloudLight=mix(vec3(.082,.154,.265),vec3(.94,.84,.73),smoothstep(-.2,.79,s));
    cloudLight*=.56+.82*height;
    cloudLight+=vec3(.38,.37,.34)*bounce*.22;
    cloudLight+=vec3(.39,.17,.055)*max(cloudTexture-shadow,0.)*(.20+.80*day);
    col=mix(col,cloudLight,height*.91);
    float rim=pow(1.-facing,4.6);
    vec3 line=mix(vec3(.032,.135,.31),vec3(.99,.42,.125),smoothstep(.05,.71,s)*dawn);
    col+=line*rim*(.66+day*.41);
    light=vec4(col,appearance);
}

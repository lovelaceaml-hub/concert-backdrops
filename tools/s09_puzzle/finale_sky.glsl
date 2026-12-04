in vec2 uv;
out vec4 outColor;
uniform float pastel;
void main(){
    vec2 film=(uv-.5)*vec2(resolution.x/resolution.y,1.)*LENS;
    vec3 ray=normalize(forward+right*film.x+up*film.y);
    vec3 orbital=vec3(0.);
    if(pastel<.999) orbital=orbitSky(ray);
    if(pastel<.001){
        outColor=vec4(orbital,1.);
        return;
    }

    // The same rising sightline clears the glowing air and reaches soft day.
    float band=dot(ray,up);
    float cloudHorizon=-.25-.09*pastel;
    vec3 blue=srgb(vec3(.705,.857,.971));
    vec3 peach=srgb(vec3(.995,.857,.775));
    vec3 lilac=srgb(vec3(.803,.798,.949));
    vec3 sky=mix(peach,blue,smoothstep(-.22,.41,band));
    sky=mix(sky,lilac,1.-smoothstep(-.46,-.115,band));
    float gleam=exp(-length((uv-vec2(.13,.37))*vec2(1.8,1.2))*2.2);
    sky=mix(sky,srgb(vec3(1.,.95,.83)),gleam*.68);
    if(band<.11){
        float plane=1./max(band*-1.+.16,.10);
        vec2 coords=ray.xz*plane*2.9+vec2(.023*time,-.016*time);
        float vapor=.58*grain(coords)+.29*grain(coords*2.4+2.)+.13*grain(coords*6.8-1.);
        float density=smoothstep(.29,.73,vapor)*
                      (1.-smoothstep(cloudHorizon,cloudHorizon+.31,band));
        vec3 fog=mix(srgb(vec3(.94,.835,.909)),srgb(vec3(.99,.971,.926)),gleam);
                vec3 shadow=srgb(vec3(.79,.81,.937));
        fog=mix(shadow,fog,smoothstep(.28,.71,vapor));
        sky=mix(sky,fog,density*.88);
    }
    float wash=exp(-pow((uv.y-.50)*2.6,2.)-pow((uv.x-.5)*2.8,2.))*.23;
    sky=mix(sky,srgb(vec3(.98,.939,.925)),wash);
    float wave=exp(-distance(uv,vec2(.28,.67))*2.3);
    float day=clamp(pastel+sin(3.14159265*pastel)*(.20*wave+.21*gleam-.10),0.,1.);
    outColor=vec4(mix(orbital,sky,day),1.);
}

in vec4 grain;
out vec3 radiance;
out vec2 appearance;
const vec3 seam = vec3(-.24,.13,.97);

void main(){
    float halfIndex=step(.5,grain.y);
    float side=2.*halfIndex-1.;
    float t=time;
    float speed=.47+.24*halfIndex;
    float launch=12.12+halfIndex*.61+grain.x*1.67+grain.w*.30;
    float age=max(t-launch,0.);
    float a=age*speed*side+grain.x*1.92;
    vec3 path=vec3(sin(a)*1.22,
                   .36*cos(a*.76+halfIndex*.42)+.25*sin(a*.47)+.10,
                   cos(a)*1.12);
    float opening=smoothstep(0.,3.6,age);
    vec3 root=mix(seam,vec3(.30,.09,.96),halfIndex);
    float heartTime=smoothstep(20.4,27.2,t);
    float theta=grain.x*TAU+side*(t-23.)*.058;
    vec3 ending=heartPath(theta,halfIndex);
    float cloud=(grain.z-.5)*.19;
    ending+=vec3(cloud*.83,cloud,cloud*1.75);
    vec3 p=mix(mix(root,path,opening),ending,heartTime);
    p+=vec3(
        sin(grain.x*42.+grain.w*18.+t*.72),
        sin(grain.z*15.+grain.w*30.-t*.83),
        cos(grain.x*35.+t*.53)
    )*(.019+.072*pow(grain.z,4.))*opening;
    p=center+p;
    float show=smoothstep(launch,launch+.81,t);
    float sparkle=.42+.58*pow(.5+.5*cos(t*(.83+2.*grain.z)+grain.w*37.),3.);
    float rare=pow(grain.w,11.);
    float frontPeak=exp(-pow((t-26.2)/1.12,2.));
    float wave=pow(.5+.5*cos(theta+.66*t*side),13.);
    vec3 warm=goldRose(halfIndex);
    vec3 tint=mix(warm,campaign(int(grain.z*9.)),pow(grain.w,5.)*.67);
    float launchGlint=exp(-pow((t-14.4-halfIndex*1.5)/.68,2.))*pow(grain.w,8.)*1.38;
    float settle=1.-.51*smoothstep(28.,35.3,t);
    float brightness=settle*show*sparkle*(.30+.69*heartTime+.63*frontPeak+.52*wave+launchGlint);
    radiance=tint*brightness*(.43+.87*rare)*(mirror?.35:1.);
    appearance=vec2(rare,pow(grain.z,19.));
    if(mirror) {
        p.y=2.*floorLevel-p.y;
        p.x+=.034*sin(p.z*9.+grain.y*6.+t*.63);
    }
    gl_Position=project(p);
    gl_PointSize=clamp((1.65+9.6*rare+10.*appearance.y)*resolution.y/1080.*4.6/gl_Position.w,1.,38.);
}

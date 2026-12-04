in vec4 seed;
in vec2 exact;
out vec3 radiance;
out float scale;
uniform float convergence, sealed, pastel;
void main(){
    float side=seed.z;
    float direction=side<.5?1.:-1.;
    float a=TAU*seed.x+direction*(time*.35+.68);
    float tilt=mix(.29,-.30,side);
    float r=1.0+(.5-seed.y)*.13;
    vec3 orbit=vec3(cos(a)*1.64,tilt*cos(a)+.57*sin(a),sin(a)*1.38)*r;
    vec3 ending=vec3(exact,-.32);
    vec3 trail=mix(orbit,ending,convergence);
    float flow=.035*sin(time*.79+seed.w*TAU);
    trail+=(seed.y-.5)*vec3(.12,.30,.25)+vec3(0.,flow,0.);
    vec3 point=center+facing(trail*radius);
    gl_Position=project(point);
    float jewel=pow(seed.y,11.);
    gl_PointSize=clamp((1.9+9.1*jewel)*resolution.y/1080.*4.55/gl_Position.w,1.,25.);
    float moving=pow(.5+.5*cos(3.*a-time*.76),6.);
    float pulse=.43*exp(-pow((time-1.54)/.48,2.))+.61*exp(-pow((time-3.79)/.55,2.));
    vec3 goldRose=mix(vec3(1.15,.58,.14),vec3(1.02,.21,.34),side);
    vec3 tint=mix(goldRose,campaign(int(seed.w*9.)),pow(seed.w,5.)*.69);
    float lamp=(.29+moving*.71+pulse)*(.42+.58*pow(.5+.5*sin(a*23.+seed.w*TAU),3.));
    radiance=tint*lamp*(1.-sealed)*(1.-pastel);
    scale=.49+jewel*.38;
}

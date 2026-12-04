in vec4 seed;
in vec2 extra;
out vec3 shade;
out vec2 style;
void main() {
    float direction=extra.x<.48?-1.:1.;
    float phi=(seed.x+direction*time*(.009+.005*seed.w))*TAU;
    float band=.26+1.65*seed.y;
    float slope=(seed.z-.5)*2.5;
    vec3 orbit=vec3(band*cos(phi),slope+sin(phi*2.+extra.y*TAU)*.17,band*sin(phi));
    vec3 fixedPoint=orbit*vec3(3.7,2.05,1.9);
    vec3 around=center+radius*orbit*(1.2+.32*peak);
    vec3 phase=mix(around,fixedPoint,smoothstep(.53,.82,extra.x));
    gl_Position=project(phase);
    float sparkle=.44+.56*pow(.5+.5*sin(time*(.47+2.2*seed.z)+TAU*extra.y),4.);
    float soft=step(.96,extra.x);
    float size=mix(2.+6.*pow(seed.w,3.),16.+22.*seed.z,soft);
    gl_PointSize=clamp(size*resolution.y/1080.*4.4/gl_Position.w,1.,54.);
    vec3 tint=campaign(int(seed.x*9.));
    shade=mix(tint,vec3(1.,.68,.43),.38+.24*seed.y)*
          sparkle*(.30+.58*peak+.16*piano)*(1.-finale*.72);
    style=vec2(soft,step(.91,seed.w));
}

in vec3 glyph;
in vec2 event;
out vec3 radiance;
out float scale;
uniform float sealed, pastel;
void main(){
    float idx=glyph.z;
    float phase=idx*TAU/9.+.28*time;
    float stride=1.41+.09*sin(time*.51+idx*1.31);
    float y=.41*sin(phase+.39)+.20*cos(idx*2.04+time*.27);
    vec3 place=vec3(cos(phase)*stride,y,sin(phase)*(1.33+.11*cos(idx)));
    float drift=.17*sin(idx*1.72+time*.61);
    vec2 xy=glyph.xy;
    mat2 rot=mat2(cos(drift),sin(drift),-sin(drift),cos(drift));
    xy=rot*xy*(.30+.034*sin(phase));
    place+=(vec3(xy,.024*sin(event.x*18.+idx)));
    vec3 d=center+facing(place*radius);
    gl_Position=project(d);
    gl_PointSize=clamp(3.65*resolution.y/1080.*4.4/gl_Position.w,1.5,6.8);
    float present=smoothstep(.65+idx*.19,2.9+idx*.19,time)*
                 (1.-smoothstep(7.1+idx*.25,10.5+idx*.25,time));
    vec3 clean=campaign(int(idx));
    radiance=mix(clean,vec3(.94,.76,.57),.43)*1.7*present*(.63+.45*sin(event.x*8.-time*1.5))*
             (1.-sealed)*(1.-pastel);
    scale=.44+.38*event.y;
}

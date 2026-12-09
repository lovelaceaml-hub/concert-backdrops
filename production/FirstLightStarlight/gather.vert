#version 330
in vec3 goal,tint;
in vec4 randoms;
uniform mat4 vp,model;
uniform float phase,seconds,pixels,beat,intensity;
out vec3 rgb;out float flare,tilt,soft;
void main(){
 float id=randoms.x,v=randoms.y,j=randoms.z,w=randoms.w;
 float tail=float(gl_VertexID%6)/5.;
 float level=clamp(goal.y/4.5,0.,1.);
 float arrival=.27+.36*level+.27*id+.075*sin(goal.x*2.+level*3.);
 float q=smoothstep(arrival-.56,arrival,phase-tail*.034);
 float loose=1.-q;
 float arm=floor(w*5.)*1.256637+.28*(j-.5);
 float a=arm+loose*3.28+.32*v+sin(j*21.)*.12;
 float radius=(3.7+2.1*v)*loose;
 vec3 p=goal+vec3(cos(a)*radius, sin(a)*radius*.60+(v-.38)*loose*2.5,
                   loose*(sin(a)*1.35+4.8*j-1.2))+loose*.50*vec3(sin(7.*seconds*.21+j*75.),cos(seconds*.91+id*60.),0);
 vec4 clip=vp*model*vec4(p,1);gl_Position=clip;
 float flick=.5+.5*sin(seconds*(2.6+v*2.)+id*123.);
 float landing=exp(-pow((phase-arrival)*12.,2.));
 float bright=.54+1.0*pow(j,5.)+.70*landing+.5*pow(flick,9.);
 vec3 hot=mix(vec3(1.,.59,.23),vec3(.76,.91,1.25),step(.65,w));
 vec3 colored=clamp(tint*1.3,vec3(.13,.11,.15),vec3(1.55));
 rgb=mix(hot,colored,q*.60)*bright*intensity*(1.-.91*tail)*(1.+beat*.17);
 float hero=pow(j,14.);
 gl_PointSize=clamp(pixels*(.055+.045*v+.18*hero+.052*landing)*(1.-.66*tail)/max(clip.w,.35),1.0,52.*pixels/1080.);
 flare=.22+1.10*hero;tilt=.12+w*.36;soft=.44;
 if(clip.w<.18 || (tail>.01 && loose<.005) || intensity<.001)gl_Position=vec4(4,4,4,1);
}

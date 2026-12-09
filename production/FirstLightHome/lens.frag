#version 330
in vec2 uv;out vec4 color;
uniform float glory;uniform float exposureControl;uniform sampler2D hdr;uniform vec2 spark;uniform float macro,visibility,t,light;
uniform vec2 beacon;uniform float distanceToBeacon,atCity,beaconPower;
void main(){
 vec3 base=textureLod(hdr,uv,0.).rgb;
 vec3 bloom=.24*textureLod(hdr,uv,2.7).rgb+.26*textureLod(hdr,uv,4.5).rgb+.24*textureLod(hdr,uv,6.7).rgb;
 vec2 d=(uv-spark)*vec2(1.77778,1.);float r=length(d);float pin=exp(-r*r*210000.);
 vec2 a=mat2(.986,-.165,.165,.986)*d;
 float ray=exp(-abs(a.x)*1850.-abs(a.y)*56.)+exp(-abs(a.y)*1680.-abs(a.x)*36.);
 float halo=.36*exp(-r*108.)+.074*exp(-r*16.);
 pin+=macro*1.7*exp(-r*r*32000.);halo+=macro*(.26*exp(-r*23.)+.84*exp(-r*70.));ray+=macro*(exp(-abs(a.x)*680.-abs(a.y)*26.)+exp(-abs(a.y)*800.-abs(a.x)*18.));
 vec3 v=base+bloom*(.7+.40*light)+visibility*((pin*3.5+ray*.69)*vec3(2.3,1.46,.64)+halo*vec3(1.2,.49,.065));
 vec2 bd=(uv-beacon)*vec2(1.77778,1.);float br=length(bd);
 float aperture=clamp(35./max(distanceToBeacon,1.),.76,mix(8.,3.45,exposureControl));
 float d0=br/aperture;
 float source=exp(-d0*d0*1900.);
 float coreLight=source*1.25+exp(-d0*38.)*.60+exp(-d0*10.)*.085;
 v+=beaconPower*coreLight*mix(vec3(1.65,.81,.27),vec3(1.18,.95,.65),source*.6)*mix(1.,.16,atCity);
 float angle=atan(bd.y,bd.x);
 float shafts=pow(.5+.5*cos(31.*angle+.32*sin(11.*angle)),8.)+.54*pow(.5+.5*cos(47.*angle-.2),12.);
 v+=glory*(vec3(.25,.14,.042)*exp(-1.5*br)+vec3(.60,.29,.085)*shafts*br*exp(-2.6*br));
 v*=1.-.13*dot(uv-.5,uv-.5);
 vec3 tone=v*(2.03*v+.045)/(v*(1.96*v+.61)+.13);
 color=vec4(pow(clamp(tone,0.,1.),vec3(.51)),1.);
}

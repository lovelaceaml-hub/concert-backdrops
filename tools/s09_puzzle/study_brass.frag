in vec3 location, norm;
in float kind;
out vec4 outColor;
uniform float warmth;
void main(){
    vec3 n=normalize(norm), view=normalize(eye-location);
    vec3 warm=normalize(vec3(2.8,2.4,2.)-location);
    float nl=max(dot(n,warm),0.);
    float spec=pow(max(dot(n,normalize(warm+view)),0.),39.);
    float glint=pow(max(dot(n,normalize(warm+view)),0.),178.);
    float angle=atan(location.x,location.z);
    float tool=.84+.16*sin(location.y*675.+angle*18.);
    float radial=length(location.xz);
    float stamp=pow(.5+.5*cos(angle*104.),24.)*smoothstep(1.16,1.26,radial);
    vec3 bronze=(vec3(.079,.023,.008)+vec3(.50,.25,.092)*(nl*.75+spec*.67))*tool;
    bronze+=vec3(.70,.39,.12)*glint*(.75+warmth);
    bronze=mix(bronze,bronze*.31,stamp*.71*step(.5,kind));
    vec3 porcelain=vec3(.014,.021,.039)*(1.+nl*.70)+vec3(.102,.08,.075)*(spec*.66);
    outColor=vec4(mix(porcelain,bronze,step(.5,kind)),1.);
}

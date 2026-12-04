uniform float world, dawn;
uniform vec3 sunrise;

vec2 mapEarth(vec3 n, float offset){
    return vec2(fract(atan(n.x,n.z)/TAU+.49+offset),
                .5-asin(clamp(n.y,-1.,1.))/PI);
}
float sunRiseTime(float t){
    return smoothstep(19.4,26.5,t);
}

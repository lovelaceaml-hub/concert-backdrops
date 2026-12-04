uniform float floorLevel;
uniform bool mirror;

vec3 heartPath(float angle, float halfIndex){
    float sine=sin(angle);
    float height=(13.*cos(angle)-5.*cos(angle*2.)-2.*cos(angle*3.)-cos(angle*4.))*.084;
    float side=2.*halfIndex-1.;
    vec3 pair=vec3(1.03*sine*sine*sine+side*.82, height+.36,
                   .42+.43*cos(angle+.47*side));
    // Keep the marks legible during the arc, with depth and both hearts
    // sharing the globe's center rather than hovering in front of the lens.
    vec3 across=normalize(vec3(right.x,0.,right.z));
    vec3 normal=normalize(vec3(eye.x,0.,eye.z));
    return across*pair.x+vec3(0.,pair.y,0.)+normal*pair.z;
}

vec3 goldRose(float halfIndex){
    return mix(vec3(1.25,.63,.19),vec3(1.11,.23,.42),halfIndex);
}

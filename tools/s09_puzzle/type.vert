in vec2 corner;
out vec2 uv;
uniform vec4 box;
uniform float curved, layer;
void main() {
    uv=corner+vec2(.5);
    vec2 where=box.xy+corner*box.zw;
    float depth=layer+curved*corner.x*corner.x;
    vec2 film=(where-.5)*vec2(resolution.x/resolution.y,1.)*LENS*layer;
    vec3 world=eye+forward*depth + right*film.x + up*film.y;
    gl_Position=project(world);
}

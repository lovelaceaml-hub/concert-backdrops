in vec2 point;
out vec2 uv;
uniform vec4 mark;
uniform float distanceToMark, relief;
void main(){
    uv=point+.5;
    vec2 screen=mark.xy+point*mark.zw;
    float depth=distanceToMark+relief*(dot(point,point));
    vec2 plane=(screen-.5)*vec2(resolution.x/resolution.y,1.)*LENS*depth;
    gl_Position=project(eye+forward*depth+right*plane.x+up*plane.y);
}

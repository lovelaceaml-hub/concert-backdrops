in vec3 normal;
out vec3 surface;
out vec3 place;
uniform float shell;
void main(){
    surface=normal;
    place=center+normal*shell*radius;
    gl_Position=project(place);
}

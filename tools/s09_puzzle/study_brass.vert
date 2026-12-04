in vec3 position, normal;
in float surfaceType;
out vec3 location, norm;
out float kind;
void main(){
    location=position;
    norm=normal;
    kind=surfaceType;
    gl_Position=project(location);
}

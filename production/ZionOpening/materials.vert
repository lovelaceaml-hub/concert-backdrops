#version 330
in vec3 p,n;
in vec4 row0,row1,row2,paint;
uniform mat4 vp;
uniform vec3 eye;
uniform float t, beat, openDoors, workBeat;
out vec3 world,normal,col;
out float material;
void main(){
 vec4 a=vec4(p,1.);
 world=vec3(dot(row0,a),dot(row1,a),dot(row2,a));
 mat3 m=transpose(mat3(row0.xyz,row1.xyz,row2.xyz));
 normal=normalize(transpose(inverse(m))*n);
 material=paint.w;col=paint.rgb;
 if(material>8.5 && material<11.5){world.x+=(material<9.5?-1.:1.)*openDoors*7.;}
 if(material>11.5 && material<12.5){float k=mod(row0.w+9.+workBeat,3.);world.x+=k-1.5;world.y+=.09*sin(k*2.094);}
 if(material>12.5){float phase=row0.w*2.094-workBeat*2.094;world.x+=.18*sin(phase)*smoothstep(.53,1.25,world.y);world.y+=.045*cos(phase);}
 gl_Position=vp*vec4(world,1.);
}

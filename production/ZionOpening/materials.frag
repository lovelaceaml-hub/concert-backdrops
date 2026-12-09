#version 330
in vec3 world,normal,col;
in float material;
uniform vec3 eye;
uniform float t,beat,bright;
out vec4 color;
void main(){
 vec3 n=normalize(normal),v=normalize(eye-world);
 vec3 l=normalize(vec3(-.38,.73,.55)), l2=normalize(vec3(.7,.24,-.41));
 float lit=max(dot(l,n),0.), rim=pow(1.-abs(dot(n,v)),2.9);
 float spec=pow(max(0.,dot(normalize(v+l),n)),42.);
 float gold=float(material>.5&&material<2.5);
 vec3 c=col*(.25+lit*.85+max(dot(l2,n),0.)*.36);
 c+=gold*(vec3(1.5,.85,.34)*spec*3.+vec3(.63,.32,.12)*rim);
 c+=.18*col*rim+vec3(.16,.27,.41)*pow(max(dot(n,normalize(v+l2)),0.),18.);
 if(material>1.5&&material<2.5)c+=col*(.7+.3*beat);
 if(material>2.5&&material<3.5){float k=sin(world.x*36.+.35*sin(world.y*1.7));c*=.79+.19*k;c+=vec3(.21,.047,.035)*exp(-abs(world.x)*.24);}
 if(material>3.5&&material<4.5){float pane=floor(world.x*4.3)+floor(world.y*1.74)*63.;float h=fract(sin(pane*3.17)*1441.13);c+=vec3(.65,.38,.14)*pow(h,5.)*(.4+.95*bright);c+=.16*vec3(.3,.65,1.)*(.5+.5*sin(world.x*.59+world.y*.44+t*.16));}
 color=vec4(c*(.82+.34*bright),1.);
}

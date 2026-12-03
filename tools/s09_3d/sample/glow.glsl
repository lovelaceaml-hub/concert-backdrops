uniform sampler2D image;
uniform vec2 stepSize;
uniform bool thresholded;
in vec2 uv;
out vec4 rgba;
vec3 readLight(vec2 p) {
    vec3 x=texture(image,p).rgb;
    return thresholded?x*min(1.0,max(0.0,max(x.r,max(x.g,x.b))-.13)*1.13):x;
}
void main(){
    vec3 col=.2270*readLight(uv);
    col+=.3162*(readLight(uv+stepSize*1.385)+readLight(uv-stepSize*1.385));
    col+=.0703*(readLight(uv+stepSize*3.231)+readLight(uv-stepSize*3.231));
    rgba=vec4(col,1.0);
}

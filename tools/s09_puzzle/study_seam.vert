in vec3 position, progress;
out vec3 radiance;
out float crossLight;
void main(){
    float lane=progress.y;
    float along=lane<5.?1.-progress.x:progress.x;
    float passAt=11.09+along*.67+abs(lane-3.5)*.22;
    float light=exp(-pow((time-passAt)/.30,2.));
    float pulse=exp(-pow((time-passAt-2.0-along*.52)/.42,2.))*.42;
    float open=smoothstep(passAt,passAt+.18,time);
    float after=.26*open*exp(-max(time-passAt,0.)*.11);
    float seed=.5+.5*progress.z;
    float lift=pow(seed,7.)*(.025+.19*smoothstep(11.7,14.4,time));
    float flutter=sin(seed*32.+time*.74)*.027;
    vec3 p=center+position*(1.006+lift)+vec3(flutter,lift*.41,0.);
    gl_Position=project(p);
    float star=pow(seed,14.);
    gl_PointSize=clamp((1.7+7.*star)*resolution.y/1080.*2.55/gl_Position.w,1.,26.);
    vec3 gold=vec3(1.68,.83,.36);
    vec3 color=campaign(int(lane));
    radiance=mix(gold,color,.32+.44*pow(seed,3.))*(light*1.2+pulse+after)*(.33+.69*seed);
    radiance*=.63+.37*pow(.5+.5*sin(seed*46.+time*2.7),3.);
    crossLight=star*(light+pulse);
}

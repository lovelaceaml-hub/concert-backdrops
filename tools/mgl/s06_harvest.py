"""Two harvesters, one sheaf. Profiles are in metres; each limb follows a pair of joints."""
import math

import numpy as np

import kit


VERT = """#version 330
in vec3 pos, nrm; in vec2 st; in float part, bone;
uniform mat4 joints[32], vp; uniform vec3 eye;
out vec3 normal, view, attached, modelNormal; out vec2 uv; flat out int material, jointId;
void main(){
 mat4 joint=joints[int(bone+.5)];
 vec3 world=(joint*vec4(pos,1.)).xyz;
 normal=normalize(mat3(joint)*vec3(nrm.x,nrm.y/max(dot(joint[1].xyz,joint[1].xyz),.0001),nrm.z));
 attached=vec3(pos.x,pos.y*.38,pos.z); modelNormal=nrm; jointId=int(bone+.5);
 view=eye-world; uv=st; material=int(part+.5);
 gl_Position=vp*vec4(world,1.);
}
"""

FRAG = """#version 330
in vec3 normal, view, attached, modelNormal; in vec2 uv; flat in int material, jointId;
uniform vec3 dye; uniform float presence,t; uniform bool solidSheaf; out vec4 color;
float hash(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*4375.5453);}
// Curved rows of fine stars are fixed to the performer in model space.
// Use the strongest projection to keep foreshortened faces from stretching the pattern.
float hashedCell(vec2 c) {
    vec3 h = fract(vec3(c.xyx) * vec3(.1031,.11369,.13787));
    h += dot(h, h.yzx + 19.19);
    return fract((h.x+h.y)*h.z);
}
vec2 costumeStars(vec2 st, float t) {
    vec2 c=floor(st), f=fract(st);
    float k=hashedCell(c);
    vec2 delta=f-(.20+.60*vec2(k,hashedCell(c+13.17)));
    float dist=length(delta), aa=clamp(length(fwidth(st))*.42,.04,.43);
    float core=(1.-smoothstep(.035,.08+aa,dist))/(1.+2.4*aa);
    float shoulder=exp(-34.*dist*dist)*.23;
    float glint=.63+.37*pow(.5+.5*cos(t*1.25+k*51.),5.);
    return vec2((core+shoulder)*glint, k);
}
vec2 stellarField(vec3 local,vec3 normal,float t) {
    // Three costume-space projections crossfade across a cheek or wrist.
    // Their origins never depend on the camera or the angle of a moving bone.
    vec3 w=pow(abs(normalize(normal)),vec3(4.)); w/=max(.001,w.x+w.y+w.z);
    float scale=jointId==1 || jointId==7 || jointId==15 ? 138. : 103.;
    vec3 p=local*scale;
    return costumeStars(p.zy,t)*w.x + costumeStars(p.xz+13.3,t)*w.y + costumeStars(p.xy+37.7,t)*w.z;
}
void main(){
 vec3 n=normalize(normal), v=normalize(view), key=normalize(vec3(-.3,.65,.58));
 float rim=pow(1.-abs(dot(n,v)),1.8), lit=max(0.,dot(n,key));
 float rib=uv.x*(material==2?23.:13.)+.18*sin(uv.y*5.+uv.x*5.);
 float dist=abs(fract(rib+.5)-.5);
 float fibre=1.-smoothstep(.018,.035+fwidth(rib)*.6,dist);
 vec2 cell=uv*vec2(63.,42.); float seed=hash(floor(cell));
 float spark=smoothstep(.88,1.,seed)*exp(-11.*dot(fract(cell)-.5,fract(cell)-.5));
 spark*=.72+.28*cos(t*1.1+seed*41.);
 vec3 warm=vec3(1.,.72,.40);
 vec3 silk=dye*(.016+.115*lit+.41*rim)+warm*(.024*lit+.012);
 float seam=1.-smoothstep(.02,.06+fwidth(uv.y)*10.,abs(fract(uv.y*9.+.11*sin(uv.x*12.57)+.5)-.5));
 vec3 col=silk+dye*fibre*(.49+.8*rim)+warm*spark*(1.1+1.8*rim)+dye*seam*.11;
 if(material==1){
  col=mix(warm,dye,.23)*(.095+.37*lit+.74*rim)+warm*(.035*fibre+.12*spark);
  float cheek=abs(fract(uv.x+.5)-.5);
  float eyelid=exp(-pow((cheek-.097)/.047,2.)-pow((uv.y-.59)/.022,2.));
  col*=1.-.69*eyelid;
 }
 if(material==2) col=dye*.08+warm*(.10+.34*lit+.74*rim+.19*fibre);
 if(material==3) col=mix(vec3(.36,.17,.043),warm,lit)*(.13+.38*lit+.48*rim)+vec3(.21,.116,.033)*fibre;
 // Let the first and last glimmers resolve outward along the embroidery.
 if(presence<1. && presence<.15+.8*(1.-rim)*(.65+.35*seed)) discard;
 // Broken rims and bone-attached points describe the hand and moving hem against the field.
 if(material==5){
  float trim=jointId==0?-.38:.89;
  float hem=1.-smoothstep(.010,.022,abs(uv.y-trim));
  vec3 cloth=mix(dye,vec3(.65,.45,.38),.48);
  float weave=.5+.5*cos(uv.x*140.*6.283)*cos(uv.y*104.*6.283);
  float edge=jointId==0?(1.-smoothstep(-.20,.30,uv.y))*(.5+.5*cos(uv.x*56.55)):0.;
  col=cloth*(.30+.64*lit+.15*rim)*(.90+.065*weave+.11*edge)
      +vec3(.96,.66,.35)*(.04*lit+.15*hem);
 } else if(!solidSheaf){
 vec2 pearl=stellarField(attached,modelNormal,t);
 float edge=1.-smoothstep(.045,.41,abs(dot(n,v)));
 bool accent=jointId==1 || jointId==4 || jointId==7 || jointId==15 || jointId==11 || jointId==19;
 float filament=fibre*.108*smoothstep(.28,.88,pearl.y);
 float pin=pearl.x*(.74+1.81*edge+(accent?.71:0.));
 float strength=.14*edge*edge+pin+filament;
 if(material==4) strength+=.36+.55*pearl.x;
 if(strength<.115) discard;
 vec3 amber=mix(vec3(1.46,.82,.37),vec3(1.18,.76,.47),clamp(dye.b,0.,1.));
 col=mix(amber,vec3(1.26,1.23,1.16),clamp(.19+.81*pearl.x+(accent?.11:0.),0.,1.))*strength;

 }
 color=vec4(col*presence,length(view));
}
"""


def frame(a, b, facing):
    """Local y runs from a to b. Local z faces forward, even as the joint bends."""
    a, b = np.asarray(a), np.asarray(b)
    span = b - a
    axis = kit.unit(span)
    across = np.cross(axis, facing)
    if np.linalg.norm(across) < .06:
        across = np.cross(axis, [0., 1., 0.])
    across = kit.unit(across)
    return np.column_stack([np.r_[across, 0.], np.r_[span, 0.],
                            np.r_[np.cross(across, axis), 0.], np.r_[a, 1.]])


class Harvesters:
    def __init__(self, ctx):
        self.program = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        rng = np.random.default_rng(823)
        parts = []

        def profile(bone, surface, rows, count=32, x_offset=0.):
            # Interpolate each sculpted contour with slope-limited cubic sections.
            # This rounds the chin and knuckles without introducing dents at a pinched joint.
            rows=np.asarray(rows,float)
            y=rows[:,0]
            secant=np.diff(rows[:,1:],axis=0)/np.diff(y)[:,None]
            tangent=np.zeros((len(y),3))
            tangent[0],tangent[-1]=secant[0],secant[-1]
            a,b=secant[:-1],secant[1:]
            np.divide(2*a*b,a+b,out=tangent[1:-1],where=a*b>0)
            smooth=[]
            for k in range(len(y)-1):
                length=y[k+1]-y[k]
                for u in (0.,.25,.50,.75):
                    v=(2*u**3-3*u*u+1)*rows[k,1:]+(u**3-2*u*u+u)*length*tangent[k]
                    v+=(-2*u**3+3*u*u)*rows[k+1,1:]+(u**3-u*u)*length*tangent[k+1]
                    smooth.append([y[k]+length*u,*v])
            rows=[*smooth,rows[-1]]
            rings = []
            arc = np.linspace(0., math.tau, count+1)
            for y, width, depth, forward in rows:
                folds = 1. + (.018 if surface == 5 and y < 0. else .008 if surface != 5 else 0.)*np.cos(arc*8.+y*1.7)
                rings.append(np.stack([x_offset+width*folds*np.sin(arc), np.full_like(arc,y),
                                       forward+depth*folds*np.cos(arc)], 1))
            V,T = kit.sheet(np.array(rings), surface)
            # Across the surface first, joint height second. Duplicate the seam.
            V[:,6] = np.tile(np.linspace(0.,1.,count+1),len(rows))
            V[:,7] = np.repeat([row[0] for row in rows],count+1)
            parts.append((np.column_stack([V, np.full(len(V),bone)]).astype("f4"),T))

        # The only surface on the body joint is a smooth, opaque field coat.
        profile(0,5,[(-.43,.23,.15,0),(-.38,.23,.15,0),(.08,.211,.142,0),
                      (.56,.207,.142,0),(.84,.206,.142,0),(.94,.176,.114,0),
                      (1.01,.073,.056,0)],64)
        # Chin, mouth, cheek, nose bridge, forehead and crown, read in profile.
        profile(1,1,[(0,.041,.053,.009),(.09,.071,.074,.014),(.26,.096,.097,.013),(.40,.103,.107,.014),(.55,.107,.108,.003),(.74,.106,.100,-.006),(.91,.078,.075,-.01),(1,.008,.009,-.013)],52)
        profile(2,2,[(0,.078,.056,-.063),(.23,.107,.075,-.054),(.61,.117,.105,-.026),(.85,.102,.097,-.024),(1,.012,.012,-.023)])
        profile(3,1,[(0,.035,.037,0),(.72,.049,.045,0),(1,.044,.039,0)])
        profile(4,1,[(0,.020,.016,.003),(.25,.022,.030,.009),(.72,.013,.018,0),(1,.006,.007,0)],12)
        # Short paired lids catch starlight on the edge of the eye socket.
        for sign in (-1.,1.):
            lid=np.array([[sign*.045,.57,.107],[sign*.063,.583,.101],[sign*.080,.572,.087],[sign*.094,.551,.063]])
            V,T=kit.tube(lid,[.001,.003,.0026,.0008],7,4)
            parts.append((np.column_stack([V,np.ones(len(V))]).astype("f4"),T))
        for side in range(2):
            j=5+side*8
            profile(j,5,[(-.07,.046,.045,0),(.01,.083,.083,0),(.13,.090,.090,0),
                          (.48,.084,.085,0),(.77,.077,.075,0),(.96,.066,.063,0),(1.03,.041,.043,0)],48)
            profile(j+1,0,[(-.07,.037,.040,0),(.02,.064,.060,0),(.40,.066,.062,0),(.82,.045,.043,0),(.96,.052,.048,0),(1,.034,.032,0)])
            profile(j+2,1,[(0,.032,.029,0),(.29,.044,.029,0),(.53,.042,.021,.002),(.68,.030,.013,.005)])
            for finger,reach in enumerate((.94,1.03,1.,.87)):
                offset=(finger-1.5)*.018
                profile(j+2,1,[(.54,.0095,.014,.005),(.71,.0092,.013,.008),
                               (reach-.055,.0075,.009,.014),(reach,.005,.006,.018)],14,offset)
            profile(j+3,0,[(-.08,.047,.052,0),(.04,.095,.096,0),(.23,.10,.10,0),(.70,.079,.077,0),(.96,.063,.068,0),(1.05,.046,.049,0)])
            profile(j+4,0,[(-.07,.041,.045,0),(.03,.063,.062,0),(.29,.072,.068,0),(.83,.049,.054,0),(1,.043,.049,0)])
            profile(j+5,2,[(0,.065,.087,.060),(.26,.070,.114,.057),(.66,.058,.087,.020),(1,.041,.047,0)])
            profile(j+6,1,[(0,.014,.015,0),(.40,.018,.016,0),(1,.008,.01,0)],12)
        self.figure = self.vao(ctx, kit.join(parts))
        # A hand-bound sheaf, built from individual straws with paired kernels and bent awns.
        sheaf=[]
        for i in range(46):
            length=rng.uniform(.66,.95)
            theta=rng.uniform(0,math.tau)
            spread=rng.uniform(.025,.19)
            side=np.array([math.cos(theta),0.,math.sin(theta)])*spread
            foot=side*.48+np.array([0.,rng.uniform(-.08,.07),0.])
            waist=side*.23+np.array([0.,length*.38,0.])
            head=side+np.array([0.,length,0.])
            sheaf.append(kit.tube([foot,waist,head],[.0045,.004,.0028],5,3))
            axis=kit.unit(head-waist)
            for k in range(8):
                split=(-1 if k%2 else 1)*.016*np.array([math.cos(theta),.16,math.sin(theta)])
                root=head+axis*(k*.011)
                tip=root+split+axis*.036
                sheaf.append(kit.tube([root,(root+tip)/2,tip],[.002,.007,.001],5,3))
                if k%2==0:
                    sheaf.append(kit.tube([tip,tip+(tip-root)*1.1],[.0017,.0004],3,3))
        for h in (.29,.31,.33):
            a=np.linspace(0,math.tau,38)
            loop=np.stack([.061*np.cos(a),h+.009*np.sin(a),.058*np.sin(a)],1)
            sheaf.append(kit.tube(loop,.005,5,2))
        V,T=kit.join(sheaf)
        self.sheaf=self.vao(ctx,(np.column_stack([V,np.zeros(len(V))]).astype("f4"),T))

    def vao(self,ctx,mesh):
        V,T=mesh
        return ctx.vertex_array(self.program,[(ctx.buffer(V.tobytes()),"3f 3f 2f 1f 1f","pos","nrm","st","part","bone")],
                                index_buffer=ctx.buffer(T.astype("i4").tobytes()))

    def draw(self,lens,t,times):
        start,grasp,rise,hold,bow,finish=times
        if t<=start or t>=finish: return
        fade=kit.smooth(start,start+1.6,t)*(1.-kit.smooth(finish-1.6,finish,t))
        grab=kit.smooth(grasp-2.0,grasp,t)
        up=kit.smooth(grasp,rise,t)
        nod=kit.smooth(hold,bow,t)*(1.-kit.smooth(bow+.4,finish-1.2,t))
        # The bundle stays in the first worker's arms; the second hand raises its low end.
        beamA=np.array([-.26,.76+.35*up,-2.36])
        beamB=np.array([.48,.50+.65*up,-2.43])
        kit.put(self.program,vp=lens.vp,eye=tuple(lens.pos),t=t,presence=fade,solidSheaf=False)
        for i in range(2):
            sign=1.-2.*i
            forward=kit.unit([sign*.98,0.,.19])
            side=kit.unit(np.cross([0.,1.,0.],forward))
            base=np.array([-.57 if i==0 else .83,0.,-2.49 if i==0 else -2.57])
            bend=((.49 if i==0 else .13+.27*grab)*(1.-up)+.085*up+.32*nod)
            hip=base+np.array([0.,.81-.15*bend,0.])-forward*bend*.10
            collar=hip+np.array([0.,.54-.20*bend,0.])+forward*.68*bend
            chin=collar+np.array([0.,.057,0.])+forward*(.015+.06*bend)
            crown=chin+np.array([0.,.256-.044*bend,0.])+forward*.074*bend
            bones=np.repeat(np.eye(4)[None,:,:],32,axis=0)
            bones[0]=frame(hip,collar,forward)
            bones[1]=frame(chin,crown,forward)
            bones[2]=frame(chin+(crown-chin)*.48,crown+[0.,.014,0.],forward)
            bones[3]=frame(collar,chin+[0.,.02,0.],forward)
            bones[4]=frame(chin+(crown-chin)*.29+forward*.098,chin+(crown-chin)*.61+forward*.103,forward)
            for arm in range(2):
                s=arm*2-1
                j=5+arm*8
                shoulder=collar-np.array([0.,.048,0.])+side*s*.184
                handT=(.15+.21*arm) if i==0 else (.67+.23*arm)
                palm=beamA+(beamB-beamA)*handT+side*s*.041-np.array([0.,.048,0.])
                if i:
                    rest=hip+forward*.19+side*s*.21
                    palm=rest+(palm-rest)*grab
                # Analytic two-link arm. The elbow lowers under the weight.
                delta=palm-shoulder
                d=max(np.linalg.norm(delta),.01)
                ax=delta/d
                p=np.array([0.,-1.,0.])+side*s*.55
                perp=kit.unit(p-ax*np.dot(p,ax))
                elbow=shoulder+delta*.50+perp*math.sqrt(max(.012,.319**2-(d*.5)**2))
                wrist=palm-forward*.06
                tip=palm+forward*.10+np.array([0.,.025,0.])
                knee=hip+side*s*.110+forward*(.12+.26*bend)-[0.,.35,0.]
                foot=base+side*s*.13+forward*s*.125
                ankle=foot+[0.,.089,0.]
                bones[j]=frame(shoulder,elbow,forward); bones[j+1]=frame(elbow,wrist,forward)
                bones[j+2]=frame(wrist,tip,forward)
                bones[j+3]=frame(hip+side*s*.093,knee,forward); bones[j+4]=frame(knee,ankle,forward)
                bones[j+5]=frame(foot,ankle+[0.,.05,0.],forward)
                bones[j+6]=frame(palm+side*s*.031,palm+forward*.037+[0.,.065,0.],forward)
            self.program["joints"].write(np.ascontiguousarray(bones.transpose(0,2,1),dtype="f4").tobytes())
            kit.put(self.program,dye=(.94,.41,.18) if i==0 else (.94,.20,.43))
            self.figure.render()
        bones[0]=frame(beamA,beamB,np.array([0.,1.,0.]))
        self.program["joints"].write(np.ascontiguousarray(bones.transpose(0,2,1),dtype="f4").tobytes())
        kit.put(self.program,dye=(.98,.61,.16),solidSheaf=True)
        self.sheaf.render()

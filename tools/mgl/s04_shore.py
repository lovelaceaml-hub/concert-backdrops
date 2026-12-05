"""Two articulated figures on a low ledge. Their reconciliation starts the first warm ring."""
import math
from functools import lru_cache

import moderngl as gl
import numpy as np
import kit

VERT = """#version 330
in vec3 pos, nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[20]; uniform float mirror;
out vec3 wp, wn; out vec2 uv; flat out int material,jointIndex;
void main(){
 int code=int(mat+.5); mat4 joint=bones[code/10]; material=code%10; jointIndex=code/10;
 vec4 p=joint*vec4(pos,1.); wp=p.xyz; wn=normalize(mat3(joint)*nrm); uv=st;
 gl_Position=vp*vec4(wp.x,wp.y*mirror,wp.z,1.);
}
"""
FRAG = """#version 330
in vec3 wp, wn; in vec2 uv; flat in int material,jointIndex; out vec4 o;
uniform vec3 realEye,silk;
uniform float light,depthPass;
float filament(float s,float width){
 float aa=clamp(fwidth(s),.002,.5);
 return (1.-smoothstep(width,width+aa,min(fract(s),1.-fract(s))))*(1.-smoothstep(.20,.48,aa));
}
void main(){
 vec3 V=normalize(realEye-wp),N=normalize(wn);
 float rim=pow(1.-abs(dot(N,V)),2.);
 vec3 key=normalize(vec3(-.60,.82,-.12));
 float wrapped=clamp(.32+.68*dot(N,key),0.,1.);
 float gloss=pow(max(dot(N,normalize(V+key)),0.),24.);
 float fil=filament(uv.y*9.+.39*sin(uv.x*5.+uv.y*6.28),.034);
 float cross=filament(uv.x*2.2+.40*sin(uv.y*7.+uv.x*2.8),.026);
 // A transparent ground lets the night show through the body. Narrow
 // lines at the grazing angle connect the physical surface pearls.
 float face=float(material==1), trim=float(material==3);
 float edge=pow(rim,1.8);
 float accent=trim*(.24+.48*gloss);
 float contour=.25*pow(edge,2.)+.018*face*wrapped+.005*fil+.004*cross+accent;
 vec3 champagne=mix(vec3(.99,.75,.45),vec3(1.45,1.30,1.09),edge);
 vec3 colour=silk*(.025+.045*wrapped)+champagne*light*contour;
 float opacity=.26+.32*edge+.08*face+.15*trim;
 if(jointIndex==1){
   colour=mix(vec3(.13,.092,.11),vec3(.26,.18,.12),.25+.58*wrapped)+silk*.22+champagne*.09*edge;
   opacity=1.;
 }
 o=vec4(colour,mix(opacity,length(wp-realEye),depthPass));
}
"""
SPARK_VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat,seed;
uniform mat4 vp,bones[20]; uniform vec3 realEye,castHue; uniform float t,mirror,pxScale,light;
out vec3 radiance; out float flare;
void main(){
 int code=int(mat+.5), joint=code/10,kind=code%10;
 mat4 m=bones[joint];
 vec3 w=(m*vec4(pos,1.)).xyz,N=normalize(mat3(m)*nrm),V=normalize(realEye-w);
 float view=abs(dot(N,V));
 float edge=pow(clamp(1.-view,0.,1.),2.7);
 float face=float(kind==1 && joint==2),hand=float(joint==5 || joint==8);
 float hem=float(joint==1 && kind==0)*(1.-smoothstep(.012,.058,st.x));
 float tailoring=float(kind==3);
 float head=float(joint==2), shoulder=float(joint==0 || joint==3 || joint==6);
 float pin=fract(seed*16473.57),phase=fract(seed*3478.81);
 float lace=.5+.5*cos(st.y*92.5+sin(st.x*11.)*2.);
 float anchor=.18*head+.15*shoulder+.31*hand+.08*face;
 float seam=hem*(.06+.19*pow(lace,3.))+.17*tailoring;
 float trace=pow(.5+.5*cos(st.y*37.+6.*sin(7.*st.x)),9.);
 float aperture=smoothstep(.12,.58,.69*phase+.31*trace);
 float power=(.115+.62*edge+anchor+seam+.15*trace)*aperture;
 w+=N*(.002+.011*pin)+vec3(0.,.006*sin(t*.68+phase*6.283),0.);
 float pulse=.76+.24*sin(t*(.69+.25*phase)+6.283*phase);
 flare=smoothstep(.965,.999,pin)*smoothstep(.1,.77,power)*pulse;
 float radius=(.0024+.0052*pin+.007*flare)*(1.+.15*hand);
 vec4 clip=vp*vec4(w.x,w.y*mirror,w.z,1.);
 float size=radius*2.*pxScale/max(.12,clip.w);
 gl_PointSize=clamp(size,1.05,18.);
 float coverage=min(1.,size*size);
 radiance=mix(castHue,vec3(1.84,1.68,1.64),.24+.58*pin)
          *light*power*coverage*(.65+1.13*pin)*pulse;
 gl_Position=clip;
}
"""
SPARK_FRAG = """#version 330
in vec3 radiance; in float flare; out vec4 o;
void main(){
 vec2 p=abs(gl_PointCoord-.5)*2.;
 float r=length(p);
 if(r>=1.) discard;
 float bead=exp(-5.8*r*r);
 float rays=exp(-15.*min(p.x,p.y))*pow(max(1.-max(p.x,p.y),0.),2.);
 o=vec4(radiance*(bead+flare*.75*rays),0.);
}
"""

def seed_pearls(stage,program,vertices,indices,elder):
    """Attach individual beads to the actual cloth, profile, fingers and hems."""
    rng=np.random.default_rng(8827+elder)
    faces=vertices[indices.reshape(-1,3)]
    p=faces[:,:,:3]
    area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    codes=faces[:,0,8].astype(int)
    # The lips and fingers are tiny relative to the robe. Give their surface
    # more samples so the two hands remain legible during the close approach.
    weights=area*(codes//10!=1)*(1.+1.5*(codes%10==1)+2.6*(codes%10==3))
    triangles=faces[rng.choice(len(faces),15600,p=weights/weights.sum())]
    u=np.sqrt(rng.uniform(size=(len(triangles),1)))
    v=rng.uniform(size=u.shape)
    weights=np.stack((1.-u,u*(1.-v),u*v),axis=1)
    samples=(triangles*weights).sum(axis=1)
    samples[:,8]=triangles[:,0,8]
    packed=np.column_stack((samples,rng.uniform(size=len(samples)))).astype("f4")
    return stage.ctx.vertex_array(program,[(stage.ctx.buffer(packed.tobytes()),
                                           "3f 3f 2f 1f 1f","pos","nrm","st","mat","seed")])

def translation(x=0., y=0., z=0.):
    m = np.eye(4)
    m[:3, 3] = x,y,z
    return m

def turn(angle, axis):
    c,s=math.cos(angle),math.sin(angle)
    m=np.eye(4)
    if axis=='y':
        m[0,0],m[0,2],m[2,0],m[2,2]=c,s,-s,c
    else:
        m[1,1],m[1,2],m[2,1],m[2,2]=c,-s,s,c
    return m

def point(m, xyz):
    return m[:3,:3]@xyz+m[:3,3]

def segment(a,b):
    up=kit.unit(b-a)
    side=kit.unit(np.cross(up,[0.,0.,1.]) if abs(up[2])<.94 else np.cross(up,[1.,0.,0.]))
    front=np.cross(side,up)
    m=np.eye(4)
    m[:3,:3]=np.stack([side,up,front],axis=1)
    m[:3,3]=a
    return m

class Sculpture:
    """Local surface of each joint, all joints drawn in one indexed mesh."""
    def __init__(self, stage, prog, pearl_prog, elder):
        pieces=[]
        def loft(bone,mat,profile, centre=(0.,0.,0.),detail=32):
            a=np.linspace(0,2*np.pi,detail+1)
            rows=[]
            for h,rx,rz,bias in profile:
                rows.append(np.stack([rx*np.cos(a),np.full_like(a,h),rz*np.sin(a)+bias],axis=-1)+centre)
            xyz=np.array(rows)
            mesh=kit.sheet(xyz,mat=bone*10+mat)
            pieces.append(mesh)
        def ovoid(bone,mat,centre,rx,ry,rz,detail=26):
            curve=np.linspace(-np.pi/2+.003,np.pi/2-.003,15)
            loft(bone,mat,[(ry*np.sin(th),rx*np.cos(th),rz*np.cos(th),0) for th in curve],centre,detail)
        # The drapery is cut in the same silhouettes as the campaign's Apology
        # poses: a long folded robe and a shawl falling from the shoulders.
        def cloth(bone, profile, folds, phase, amplitude, mat=0):
            angle=np.linspace(0,2*np.pi,73)
            rows=[]
            for u in np.linspace(0,1,35):
                axis=np.linspace(0,1,len(profile))
                h,rx,rz,bias=[np.interp(u,axis,values) for values in zip(*profile)]
                wave=np.cos(folds*angle+phase+.58*np.sin(3.7*u+angle))+.26*np.cos((folds+2)*angle-u*2.)
                pleat=amplitude*wave*(.39+.61*(1.-u)**1.5)
                rows.append(np.stack([(rx+pleat)*np.cos(angle),
                                      np.full_like(angle,h)+.014*np.cos(angle*2+phase)*(1.-u)**3,
                                      (rz+pleat)*np.sin(angle)+bias],-1))
            pieces.append(kit.sheet(np.array(rows),mat=bone*10+mat))
        # One draped shell covers the whole torso, from hem to the high neckline.
        # The front has no attached lapels, ornaments, surface contours or point samples.
        width=1.05 if elder else 1.
        loft(1,0,[(-.437,.307,.251,-.031),(-.420,.309,.248,-.030),
                  (-.28,.287,.219,-.026),(-.08,.264,.182,-.024),
                  (.14,.247,.165,-.012),(.33,.233,.157,-.005),
                  (.46,.232*width,.153,0.),(.51,.196,.133,.006),(.56,.069,.072,.012)],
             detail=96)
        loft(1,3,[(-.442,.307,.251,-.031),(-.434,.314,.255,-.031),
                  (-.416,.313,.252,-.030),(-.409,.307,.248,-.030)],detail=96)
        loft(2,1,[(-.079,.060,.061,0),(.025,.065,.069,.005),(.075,.060,.063,0)])
        loft(2,1,[(.011,.04,.068,.02),(.043,.083,.092,.021),(.098,.109,.112,.004),
                  (.156,.119,.116,0),(.215,.111,.116,-.008),(.254,.095,.099,-.012),(.276,.045,.07,-.016)])
        ovoid(2,1,(0,.127,.111),.022,.041,.032)
        for sign in (-1,1):
            ovoid(2,1,(sign*.111,.132,-.002),.022,.036,.017)
            ovoid(2,2,(sign*.048,.153,.103),.024,.006,.009,16)
        for side in (-1,1):
            brow=kit.curve([[side*.018,.166,.119],[side*.042,.172,.117],
                            [side*.074,.166,.101]],12)
            pieces.append(kit.tube(brow,.0020,6,mat=23))
        mouth=kit.curve([[-.029,.074,.11],[-.010,.075,.121],[.005,.075,.122],[.029,.074,.11]],14)
        pieces.append(kit.tube(mouth,.0020,6,mat=23))
        loft(2,2,[(.185,.117,.118,-.01),(.224,.114,.118,-.013),(.263,.086,.091,-.018),(.279,.039,.056,-.021)])
        ovoid(2,2,(0,.125,-.075),.107,.114,.067)
        if elder:
            ovoid(2,2,(0,.125,-.133),.070,.066,.062)
        for i in range(2):
            n=3+i*3
            loft(n,0,[(0,.093,.083,0),(.074,.10,.095,0),(.21,.081,.078,0),(.29,.068,.067,0)])
            cloth(n+1,[(0,.084,.077,0),(.074,.089,.085,.004),(.17,.078,.077,.007),
                       (.24,.063,.060,.008),(.255,.061,.057,.008)],7,.5*i,.006)
            loft(n+1,3,[(.231,.066,.062,.006),(.238,.065,.061,.007),(.241,.064,.060,.007)])
            ovoid(n+2,1,(0,.042,.001),.046,.069,.025)
            for j in range(4):
                x=-.032+j*.020
                ovoid(n+2,1,(x,.107-.011*abs(j-1),.003),.0095,.049-.006*abs(j-1),.009)
            ovoid(n+2,1,(-.041,.054,.012),.020,.036,.012)
            leg=9+i*3
            loft(leg,0,[(0,.103,.113,0),(.11,.103,.105,0),(.28,.081,.078,0),(.393,.066,.069,0)])
            loft(leg+1,0,[(0,.066,.065,0),(.12,.083,.073,0),(.32,.048,.054,0),(.362,.045,.049,0)])
            ovoid(leg+2,2,(0,-.012,.045),.066,.052,.141)
        vs,ts=[],[]
        count=0
        for v,tris in pieces:
            vs.append(v);ts.append(tris+count);count+=len(v)
        vertices,indices=np.concatenate(vs),np.concatenate(ts)
        self.mesh=stage.mesh(prog,(vertices,indices))
        self.pearls=seed_pearls(stage,pearl_prog,vertices,indices,elder)

@lru_cache(maxsize=8)
def pose(t,elder):
    s=kit.smooth
    # The left person bows, waits, then reaches. The right turns to listen a beat
    # later and reaches back when the first pair of rings meets.
    bow=s(30.4,35.6,t)*(1.-s(42.2,48.2,t))
    listen=s(38.8,43.3,t)*(1.-s(51.,57.2,t))
    gather=s(30.9,35.7,t)*(1.-s(40.2,43.7,t))
    offer=s(39.9,46.8,t)*(1.-s(59.,70.4,t))
    answer=s(44.0,49.8,t)*(1.-s(60.,71.1,t))
    breath=.006*math.sin(t*1.46+int(elder))
    x=(-15.66-.13*s(42.,48.,t) if elder else -16.87+.10*s(34.,42.,t))
    root=translation(x,.052,-59.25+(.12-.096*s(42.,48.,t) if elder else .018*s(34.,42.,t)))
    yaw=(.42-1.57*s(38.,45.,t)) if elder else 1.13
    base=root@turn(yaw,'y')
    lean=.04+.105*listen+.12*answer if elder else .06+.365*bow+.16*offer
    spine=base@translation(0,.755+breath,0)@turn(lean,'x')
    nod=.055+.20*listen if elder else .05+.31*bow-.06*offer
    head=spine@translation(0,.562,.012)@turn(nod,'x')
    transforms=[np.eye(4) for _ in range(20)]
    transforms[:3]=[base,spine,head]
    for i,sign in enumerate((-1,1)):
        shoulder=point(spine,[sign*.204,.463,0])
        active=(i==1 if elder else i==0)
        reach=(answer if elder else offer) if active else 0.
        elbow_local=[sign*(.235-.07*reach),.204+.075*reach,.024+.20*reach]
        wrist_local=[sign*(.233-.077*reach),-.045+(.21 if elder else .32)*reach,.043+.399*reach]
        if not elder and active:
            wrist_local[0]-=sign*.155*gather
            wrist_local[1]+=.42*gather
            wrist_local[2]+=.11*gather
            elbow_local[0]+=sign*.039*gather
            elbow_local[2]+=.064*gather
        if not elder and not active:
            heart=s(29.3,33.8,t)*(1.-s(51.7,58.6,t))
            wrist_local[0]-=sign*.199*heart
            wrist_local[1]+=.43*heart
            wrist_local[2]+=.102*heart
            elbow_local[0]+=sign*.045*heart
            elbow_local[2]+=.052*heart
        if elder and not active:
            # The second hand comes round the joined palms after the first contact.
            cup=.84*s(48.45,53.,t)*(1.-s(58.4,67.,t))
            wrist_local[0]-=sign*.31*cup
            wrist_local[1]+=.255*cup
            wrist_local[2]+=.485*cup
            elbow_local[1]+=.067*cup
            elbow_local[2]+=.225*cup
        elbow=point(spine,elbow_local);wrist=point(spine,wrist_local)
        n=3+i*3
        if elder:
            hold=s(46.75,50.05,t)*(1.-s(58.4,65.8,t)) if active else s(49.8,54.8,t)*(1.-s(58.4,64.4,t))
            giver_palm=pose(t,False)[5].T
            target=point(giver_palm,[.006 if active else -.012,.094,-.005 if active else .013])
            forearm=kit.unit(wrist-elbow)
            wrist=wrist*(1.-hold)+(target-forearm*.088)*hold
        transforms[n]=segment(shoulder,elbow)
        transforms[n+1]=segment(elbow,wrist)
        transforms[n][:3,1]*=np.linalg.norm(elbow-shoulder)/.29
        transforms[n+1][:3,1]*=np.linalg.norm(wrist-elbow)/.253
        transforms[n+2]=segment(wrist,wrist+(wrist-elbow)*.6+np.array([0,.035*reach,0]))
        hip=point(base,[sign*.102,.805,0])
        knee=point(base,[sign*.116,.415,.022+sign*.041])
        ankle=point(base,[sign*.121,.060,-.016+sign*.056])
        n=9+i*3
        transforms[n]=segment(hip,knee);transforms[n+1]=segment(knee,ankle)
        transforms[n+2]=base@translation(sign*.121,.056,-.016+sign*.056)
    transforms[15]=translation(-16.27,-.012,-59.15)
    return np.array(transforms).transpose(0,2,1).astype('f4')

class Shore:
    def __init__(self,stage):
        self.ctx=stage.ctx
        self.prog=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        self.spark=stage.ctx.program(vertex_shader=SPARK_VERT,fragment_shader=SPARK_FRAG)
        self.people=[Sculpture(stage,self.prog,self.spark,elder) for elder in (False,True)]

    def draw(self,t,values,lens_values):
        c=self.ctx
        # Both characters occupy less than a few pixels once the camera moves
        # to the opposite end of the lake. Keep the shell at that distance.
        distance=np.linalg.norm(np.array(lens_values['realEye'])-[-16.2,.85,-59.2])
        light=.77+.48*kit.smooth(34.,48.,t)+.18*kit.smooth(66.,81.,t)
        def shell(depth_pass):
            for i,person in enumerate(self.people):
                kit.put(self.prog,**values,**lens_values,bones=pose(t,bool(i)),light=float(light),depthPass=float(depth_pass),
                        silk=(.05,.094,.13) if i else (.12,.075,.052))
                person.mesh.render()
        target=c.fbo
        # The first pass keeps surfaces on opposite sides of a hand or sleeve
        # from doubling the light. The dark field remains visible in the RGB.
        target.color_mask=(False,False,False,True)
        target.use()
        shell(True)
        target.color_mask=(True,True,True,True)
        target.depth_mask=False
        target.use()
        c.depth_func='<='
        c.enable(gl.BLEND)
        c.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        shell(False)
        if distance<40.:
            c.enable(gl.PROGRAM_POINT_SIZE)
            c.blend_func=(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
            for i,person in enumerate(self.people):
                kit.put(self.spark,**values,**lens_values,bones=pose(t,bool(i)),light=float(light),
                        pxScale=target.height/(2.*lens_values['tanfov']),
                        castHue=(.83,.58,1.37) if i else (1.38,.67,.65))
                person.pearls.render(gl.POINTS)
        target.depth_mask=True
        target.use()
        c.depth_func='<'
        c.disable(gl.BLEND)

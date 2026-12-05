"""Filigree figures from a desk seal exchange a letter, which opens into the lead bird."""
import math

import numpy as np

import kit


VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[33]; uniform float letterFold;
out vec3 p,N; out vec2 uv; out float depth; flat out int part;
void main(){
    part=int(mat+.5); mat4 bone=bones[part];
    vec3 local=pos; if(part==32) local*=1.-letterFold;
    p=(bone*vec4(local,1.)).xyz; N=mat3(bone)*nrm; uv=st;
    vec3 q=p;
    gl_Position=vp*vec4(q,1.); depth=gl_Position.w;
}
"""
FRAG = """#version 330
in vec3 p,N; in vec2 uv; in float depth; flat in int part;
uniform vec3 eye; uniform float t,level,visibility; uniform vec3 lamp;
out vec4 o;
float ridge(float v){
    float width=max(.065,fwidth(v)*.60);
    return (1.-smoothstep(.018,.018+width,abs(fract(v+.5)-.5))) / (1.+width);
}
void main(){

    vec3 normal=N*inversesqrt(max(dot(N,N),.0001));
    vec3 view=normalize(eye-p);
    float facing=abs(dot(view,normal)), rim=pow(1.-min(facing,1.),2.6);
    float flute=uv.x*14.+1.5*sin(uv.y*4.1+.21*float(part));
    float threads=ridge(flute)+.24*ridge(uv.y*14.+2.4*sin(uv.x*8.+uv.y));
    vec2 cell=vec2(flute,uv.y*33.);
    vec2 d=abs(fract(cell)-.5);
    float seed=fract(sin(dot(floor(cell),vec2(23.17,97.23)))*1834.473);
    float pearl=(1.-smoothstep(.06,.24+min(.12,length(fwidth(cell))*.25),length(d)))
                *smoothstep(.66,.96,seed)*(.65+.35*cos(t*1.4+seed*16.));
    vec3 dye=part<16?vec3(.68,.24,.095):vec3(.24,.36,.54);
    if(part==32) dye=vec3(.93,.63,.39);
    if(part==32 && uv.y>.72) dye=vec3(.8,.092,.080);
    vec3 col=dye*(.12+.28*max(dot(normal,normalize(lamp-p)),0.));
    col+=mix(dye,vec3(1.,.80,.52),.35)*(.56*threads+.63*rim);
    col+=vec3(1.15,.86,.53)*pearl*(1.1+.78*level);
    o=vec4(clamp(col*visibility,0.,24.),max(depth,.031));
}
"""


def body_mesh(offset):
    # Profile radii are in metres; y is fractional along the moving bone.
    torso = [(.135,0),(.16,.14),(.128,.37),(.184,.70),(.224,.79),(.21,.87),(.158,.94),(.085,1)]
    neck = [(.078,0),(.067,.45),(.075,1)]
    skull = [(.045,0),(.083,.09),(.115,.29),(.136,.49),(.14,.70),(.11,.87),(.005,1)]
    leg = [(.072,0),(.087,.19),(.070,.63),(.056,1)]
    shin = [(.034,-.055),(.061,.045),(.070,.28),(.058,.49),(.035,1)]
    arm = [(.042,-.075),(.069,.015),(.076,.13),(.067,.24),(.048,.53),(.038,1)]
    forearm = [(.02,-.045),(.041,.016),(.050,.18),(.035,.75),(.027,1)]
    hand = [(.033,0),(.040,.33),(.030,.73),(.008,1)]
    foot = [(.048,0),(.075,.32),(.066,.72),(.023,1)]
    nose = [(.026,0),(.023,.49),(.011,1)]
    profiles = [torso,neck,skull,nose,arm,forearm,hand,arm,forearm,hand,leg,shin,foot,leg,shin,foot]
    pieces = []
    for i,profile in enumerate(profiles):
        mesh=kit.lathe([profile], around=24, mat=offset+i)
        if i==0:
            mesh[0][:,2]*=.66
        pieces.append(mesh)
    # An accordion-folded coat gathers at the waist and frames the hands.
    hem = -.78 if offset==0 else -.41
    coat=[(.206,hem),(.202,hem+.06),(.169,-.17),(.138,.24),(.15,.30)]
    pleat=lambda a,y,r:r*(1.+.047*np.cos(a*15)*(1.-np.clip(y,0.,1.)))
    dressed=kit.lathe([coat],around=90,mat=offset,bump=pleat)
    dressed[0][:,2]*=.77
    pieces.append(dressed)
    collar=[(-.135,.86,.080),(-.075,.70,.130),(0,.56,.145),(.072,.73,.13),(.12,.89,.085)]
    pieces.append(kit.tube(collar,.009,7,offset))
    # Draw the face in the same material as the animated head. Local y here
    # is fractional head height while x and z are measured in metres.
    for side in (-1,1):
        for height,reach in [(.55,.117),(.50,.127)]:
            brow=[(side*.026,height,reach),(side*.055,height+.022,reach-.004),
                  (side*.087,height-.012,reach-.024)]
            pieces.append(kit.tube(brow,.006,5,offset+2))
        ear=[(side*.124,.31,.006),(side*.138,.40,.004),(side*.138,.53,.002),
             (side*.126,.57,.003)]
        pieces.append(kit.tube(ear,.012,6,offset+2))
    # A crown of fine strands follows the vault and frames the face. The line
    # stays broken in front so the head turn reads against the other carrier.
    hair=[(.89,.082),(.78,.118),(.70,.137),(.61,.14),(.50,.135)]
    for angle in np.linspace(.59,2*math.pi-.59,18):
        strand=[(r*math.sin(angle+.14*(1-h)),h,r*math.cos(angle+.14*(1-h)))
                for h,r in hair]
        pieces.append(kit.tube(strand,.006,5,offset+2))
    for hand in (6,9):
        for finger in range(4):
            x=(finger-1.5)*.015
            pieces.append(kit.tube([(x,.49,.009),(x,.81,.018),
                                    (x*.86,1.08-.065*abs(finger-1.5),.03)],
                                   .008,5,offset+hand))
    return kit.join(pieces)


def transform(start, end, facing):
    start, end = np.asarray(start), np.asarray(end)
    axis = end-start
    side = np.cross(kit.unit(axis), facing)
    if np.linalg.norm(side)<.05:
        side = np.cross(kit.unit(axis), [0,1,0])
    side=kit.unit(side)
    front=np.cross(side,kit.unit(axis))
    matrix=np.eye(4)
    matrix[:3,:]=np.column_stack((side,axis,front,start))
    return matrix.T



def pose(t, anchor, metre):
    """The offer, acceptance and delayed grateful nod share one continuous pose."""
    lift=kit.smooth(44.,50.,t)
    take=kit.smooth(51.5,56.5,t)
    nod=kit.smooth(55.5,57.4,t)*(1.-kit.smooth(58.3,61.8,t))
    set_down=kit.smooth(69.2,73.5,t)
    letter=np.array([-.52+.41*lift+.41*take,1.09+.18*lift-.12*take,.14])
    matrices=[]
    for actor in range(2):
        sign=1.-2.*actor
        x=-.73 if actor==0 else .77
        lean=.12*(lift*(1.-take) if actor==0 else take*(1.-set_down))
        facing=kit.unit([sign*(.61+.34*take),.0,.72])
        hip=np.array([x,.83,.0])
        shoulder=hip+[sign*lean,.60+.008*math.sin(.8*t+actor)-.05*nod*actor,.0]
        root=shoulder+[sign*.045,.09,.0]
        head=root+[sign*(.025+.11*nod*actor),.29,-.018]
        nose=root+(head-root)*.46+facing*.105
        bones=[(hip,shoulder),(shoulder,root),(root,head),(nose,nose+facing*.066)]
        for side in (-1,1):
            start=shoulder+[side*.179,-.059,.0]
            rest=hip+[side*.20,.19,.19]
            support=1.-take if actor==0 else lift
            contact=letter+[-sign*.13,side*.065,.015]
            hand=rest+(contact-rest)*support
            elbow=(start+hand)*.5+[side*.047,-.14,.045]
            bones.extend([(start,elbow),(elbow,hand),(hand,hand+[sign*.055,-.012,.025])])
        for side in (-1,1):
            thigh=hip+[side*.083,0,0]
            ankle=np.array([x+side*.16,.072,side*.08])
            knee=(thigh+ankle)*.5+[side*.02,0,.055]
            bones.extend([(thigh,knee),(knee,ankle),(ankle,ankle+facing*.17+[0,-.046,0])])
        matrices.extend(transform(a,b,facing) for a,b in bones)
    frame=np.eye(4)
    angle=.20-.38*lift+.16*take
    frame[0,:3]=[math.cos(angle),math.sin(angle),0.]
    frame[1,:3]=[-math.sin(angle),math.cos(angle),0.]
    frame[3,:3]=letter
    matrices.append(frame)
    world=np.eye(4)
    world[:3,:3]*=metre
    world[3,:3]=anchor
    return np.array(matrices,'f4')@world

class Correspondents:
    def __init__(self,stage,settings):
        self.settings=settings
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        envelope=kit.box((0,0,0),(.46,.26,.018),32)
        flap=kit.tube([(-.21,.108,.012),(0,-.014,.020),(.21,.108,.012)],.007,6,32)
        petals=[]
        for a in np.arange(8)*math.pi/4:
            b=np.linspace(0.,math.pi*2,18)
            radius=.029+.014*np.cos(b)
            x=radius*np.cos(a)+.011*np.sin(b)*np.sin(a)
            y=radius*np.sin(a)-.011*np.sin(b)*np.cos(a)
            petals.append(kit.tube(np.column_stack([x,y,.027+.003*np.cos(b)]),.0065,6,32))
        self.mesh=stage.mesh(self.program,kit.join([body_mesh(0),body_mesh(16),envelope,flap,*petals]))
    def draw(self, lens, t, light, lamp):
        first,last=self.settings['present']
        if t<=first or t>=last:
            return
        emergence=kit.smooth(first,first+4.,t)*(1.-kit.smooth(last-5.,last,t))
        scale=self.settings['scale']*emergence
        if scale<.0001:
            return
        kit.put(self.program,vp=lens.vp,eye=tuple(lens.pos),lamp=tuple(lamp),
                bones=pose(t,np.asarray(self.settings['anchor']),scale).astype('f4'),
                t=t,level=light,letterFold=kit.smooth(72.78,73.5,t),visibility=.65+.35*emergence)
        self.mesh.render()

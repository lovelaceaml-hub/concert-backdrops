"""Two luminous people share a heavy vessel beside the garden's receiving basin."""
import math

import numpy as np

import kit


VERT = """#version 330
in vec3 pos,nrm; in vec2 st; in float mat;
uniform mat4 vp, bones[33]; uniform float plane, reflecting;
out vec3 p,N; out vec2 uv; out float depth; flat out int part;
void main(){
    part=int(mat+.5); mat4 bone=bones[part];
    p=(bone*vec4(pos,1.)).xyz; N=mat3(bone)*nrm; uv=st;
    vec3 q=p; if(reflecting>.5) q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.); depth=gl_Position.w;
}
"""
FRAG = """#version 330
in vec3 p,N; in vec2 uv; in float depth; flat in int part;
uniform vec3 eye; uniform float t,level,visibility,plane,reflecting;
out vec4 o;
float ridge(float v){
    float width=max(.065,fwidth(v)*.60);
    return (1.-smoothstep(.018,.018+width,abs(fract(v+.5)-.5))) / (1.+width);
}
void main(){
    if(reflecting>.5 && p.y<plane+.018) discard;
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
    vec3 dye=part<16?vec3(.74,.23,.12):vec3(.16,.40,.74);
    if(part==32) dye=vec3(.71,.43,.12);
    vec3 col=dye*(.12+.28*max(dot(normal,normalize(vec3(-.4,.6,.7))),0.));
    col+=mix(dye,vec3(1.,.80,.52),.35)*(.56*threads+.63*rim);
    col+=vec3(1.15,.86,.53)*pearl*(1.1+.78*level);
    o=vec4(clamp(col*visibility,0.,24.),max(depth,.05));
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


def pose(t, anchor):
    sag = kit.smooth(51,55,t)*(1-kit.smooth(58,62.6,t))
    reach = kit.smooth(54.2,58.1,t)
    transfer = kit.smooth(57,62.2,t)
    acknowledge = kit.smooth(61.5,66.6,t)
    vessel=np.array([-.28+.58*transfer,.95-.19*sag+.08*transfer,.22])
    matrices=[]
    for actor in (0,1):
        x = -.71 if actor==0 else .94-.14*reach
        breath=.009*math.sin(t*1.43+actor*2.3)
        slump=.28*sag if actor==0 else .105*reach
        hip=np.array([x,.86-slump*.48+breath,0])
        shoulder=hip+[.19*sag if actor==0 else -.10*reach,.59-slump*.55,.11*slump]
        yaw=(.22+.96*acknowledge) if actor==0 else -.86
        facing=np.array([math.sin(yaw),0.,math.cos(yaw)])
        head_root=shoulder+[0,.088,.012]
        head_tip=head_root+[.068*sag if actor==0 else -.024,.309,-.048*acknowledge]
        nose=head_root+(head_tip-head_root)*.40+facing*.101
        segments=[(hip,shoulder),(shoulder,head_root),(head_root,head_tip),(nose,nose+facing*.061)]
        for side in (-1,1):
            root=shoulder+[side*.157,-.081,0]
            grip=vessel+[side*.123, -.010,.045+side*.076]
            rest=hip+[side*.27,-.11,.09]
            holding=1.-transfer*.86 if actor==0 else reach
            wrist=rest+(grip-rest)*holding
            elbow=(root+wrist)*.5+[side*.075,-.158,.069]
            segments.extend([(root,elbow),(elbow,wrist),(wrist,wrist+[side*-.012,-.079,.061])])
        for side in (-1,1):
            thigh=hip+[side*.083,0,0]
            ankle=np.array([x+side*(.17 if actor==0 else .21),.085,side*.117])
            knee=(ankle+thigh)*.5+[side*.019,-.007,.075+.18*slump]
            segments.extend([(thigh,knee),(knee,ankle),(ankle,ankle+facing*.194+[0,-.057,0])])
        matrices.extend(transform(a+anchor,b+anchor,facing) for a,b in segments)
    matrices.append(transform(vessel+anchor-[0,.16,0],vessel+anchor+[0,.13,0],[0,0,1]))
    return np.asarray(matrices,'f4')


class Carriers:
    def __init__(self,stage,settings):
        self.settings=settings
        self.anchor=np.array(settings["anchor"])
        self.program=stage.ctx.program(vertex_shader=VERT,fragment_shader=FRAG)
        vase=kit.lathe([[ (.085,0),(.141,.11),(.201,.35),(.235,.83),(.22,.94),
                          (.222,1),(.197,1),(.176,.84),(.076,.27),(.002,.24)]],around=48,mat=32)
        handles=[]
        for side in (-1,1):
            a=np.linspace(-math.pi/2,math.pi/2,19)
            pts=np.column_stack([side*(.18+.14*np.cos(a)),.58+.25*np.sin(a),0*a])
            handles.append(kit.tube(pts,.021,7,32))
        self.mesh=stage.mesh(self.program,kit.join([body_mesh(0),body_mesh(16),vase,*handles]))

    def draw(self,t,view,level,reflecting=0.,plane=0.):
        start,end=self.settings["present"]
        if start<=t<=end:
            kit.put(self.program, **view, t=t, level=level, visibility=1.,
                    bones=pose(t,self.anchor), reflecting=reflecting, plane=plane)
            self.mesh.render()

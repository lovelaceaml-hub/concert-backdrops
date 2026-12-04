"""Song 5 full film. Real 3D geometry rendered by Mesa/ModernGL on Codex Cloud."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p3d.brand import logo_rgba

ROOT = Path(__file__).resolve().parents[2]
FPS, W, H = 60, 1920, 1080
MUSIC = 153.108
TOTAL = 168.108
COLORS = ["FF4B5A","FFAF4C","FFCD01","28BB4A","3DB4FF","637AFF","A768FF","FF56AA","304D9B"]
PLAN = json.loads((ROOT/"project-docs/concert-bible/songs/s05-plan.json").read_text())

def color(h):
    return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))

def ease(a,b,t):
    u=np.clip((t-a)/(b-a),0,1)
    return float(u*u*(3-2*u))

def unit(v):
    return v/np.linalg.norm(v)

def view(eye, target):
    f=unit(target-eye)
    r=unit(np.cross(f,[0,1,0]))
    u=np.cross(r,f)
    m=np.eye(4)
    m[:3,:3]=[r,u,-f]
    m[:3,3]=-m[:3,:3]@eye
    return m,r,u,f

def perspective():
    a=1/math.tan(math.radians(43)/2)
    return np.array([[a*H/W,0,0,0],[0,a,0,0],[0,0,-1.001,-.16],[0,0,-1,0]])

def terrain(x,z):
    return .08*math.sin(z*.25)+.16*math.sin(x*.65+z*.17)+.26*min(4,abs(x))**.6

def sphere(rows,cols):
    v=[]
    for j in range(rows+1):
        phi=math.pi*j/rows
        for i in range(cols+1):
            t=math.tau*i/cols
            v.append((math.sin(phi)*math.cos(t), math.cos(phi), math.sin(phi)*math.sin(t)))
    indices=[]
    for j in range(rows):
        for i in range(cols):
            k=j*(cols+1)+i
            indices.extend((k,k+1,k+cols+1,k+1,k+cols+2,k+cols+1))
    return np.array(v,dtype='f4')[indices]

def beds():
    rng=np.random.default_rng(502)
    rows=[]
    for i in range(2700):
        z=rng.uniform(-3,126)
        x=rng.choice([-1,1])*rng.uniform(1.25,10)
        y=terrain(x,z)
        h=rng.uniform(.28,.92)*(1.24 if abs(x)<3.6 else 1)
        hue=np.array(color(COLORS[i%9]))
        size=rng.uniform(.06,.15)
        phase=rng.uniform(0,6.28)
        rows.append((x,y+h*.48,z,.025,h*.50,.025,.27,.48,.26,phase,1))
        for side in (-1,1):
            rows.append((x+side*.10,y+h*.43,z+.03,.15,.046,.058,.31,.59,.29,phase,1))
        for j in range(5):
            ang=j*math.tau/5+phase
            rows.append((x+math.cos(ang)*size*.83,y+h+.018,z+math.sin(ang)*size*.83,
                         size*.65,size*.44,size*.70,*(.46+.54*hue),phase,1))
        rows.append((x,y+h+.048,z,size*.57,size*.40,size*.57,1,.74,.25,phase,1))
    return np.array(rows,'f4')

SKY_VERT='''#version 330
out vec2 p; void main(){p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(p*2.-1.,0.,1.);}
'''
SKY_FRAG='''#version 330
in vec2 p; out vec4 c; uniform float day; uniform float endmix; uniform float time;
void main(){
 vec3 top=mix(vec3(.25,.46,.65),vec3(.49,.73,.88),endmix);
 vec3 lower=mix(vec3(.99,.84,.64),vec3(1.,.83,.85),endmix);
 vec3 sky=mix(lower,top,smoothstep(.22,.99,p.y));
 float light=exp(-4.8*length((p-vec2(.73-.04*sin(time*.02),.71))*vec2(1.4,1.)));
 c=vec4(sky+vec3(.25,.16,.07)*light*day,1.);
}'''
MESH_VERT='''#version 330
uniform mat4 vp; uniform float time; uniform float finale; uniform float daylight;
in vec3 vertex; in vec3 center; in vec3 scale; in vec3 tint; in float phase; in float kind;
out vec3 rgb; out float z; out float mode;
void main(){
 vec3 q=center+vertex*scale;
 float wind=(sin(time*.78+phase)+.30*sin(1.57*time+phase))*.042;
 if(kind==1.) q.xz+=vec2(wind,wind*.38);
 vec3 n=normalize(vertex/max(scale,vec3(.065)));
 float lambert=.56+.44*max(0.,dot(n,normalize(vec3(-.55,.85,-.30))));
 float glint=pow(max(0.,dot(n,vec3(.34,.86,.38))),10.);
 rgb=tint*(lambert+.19*daylight)+vec3(.24,.16,.07)*glint;
 if(kind>1.5) rgb=tint*(.91+.22*sin(time*2.+phase));
 if(kind<1.5)rgb=mix(rgb,vec3(.77,.68,.79)*(lambert+.2),finale*.74);
 vec4 clip=vp*vec4(q,1.);
 z=clip.w; mode=kind; gl_Position=clip;
}'''
MESH_FRAG='''#version 330
in vec3 rgb; in float z; in float mode; out vec4 c;
uniform float finale;
void main(){vec3 aerial=mix(vec3(.88,.78,.67),vec3(1.,.84,.88),finale);
 float fog=1.-exp(-max(0.,z-3.)*.023);
 c=vec4(mix(rgb,aerial,min(.96,fog)),1.);}
'''
GROUND_VERT='''#version 330
in vec3 vertex; uniform mat4 vp; out vec3 p; out float depth;
void main(){p=vertex;gl_Position=vp*vec4(vertex,1.);depth=gl_Position.w;}
'''
GROUND_FRAG='''#version 330
in vec3 p; in float depth; out vec4 c; uniform float finale; uniform float daylight;
void main(){
 float edge=abs(p.x+.24*sin(p.z*.27));
 vec3 green=mix(vec3(.30,.39,.28),vec3(.58,.64,.44),daylight);
 float seed=fract(sin(dot(floor(p.xz*27.),vec2(12.9898,78.233)))*43758.5453);
 vec3 color=mix(vec3(.85,.71,.57),green,smoothstep(.80,1.45,edge))*(.92+.14*seed);
 color=mix(color,vec3(.72,.66,.78),finale*.85);
 float d=1.-exp(-max(0.,depth-2.)*.027);
 c=vec4(mix(color,mix(vec3(.90,.80,.67),vec3(.94,.78,.85),finale),d),1.);
}'''
CARD_VERT='''#version 330
uniform mat4 vp; uniform vec3 center; uniform vec3 right; uniform vec3 up; uniform vec2 size;
in vec2 pos; out vec2 uv;
void main(){uv=pos+.5;vec3 q=center+right*pos.x*size.x+up*pos.y*size.y;
gl_Position=vp*vec4(q,1.);}
'''
CARD_FRAG='''#version 330
uniform sampler2D tex; uniform float opacity; in vec2 uv; out vec4 c;
void main(){c=texture(tex,vec2(uv.x,1.-uv.y));c.a*=opacity;if(c.a<.003)discard;}
'''
POINT_VERT='''#version 330
in vec3 vertex; in vec3 tint; uniform mat4 vp; uniform float emphasis; out vec3 rgb;
void main(){gl_Position=vp*vec4(vertex,1.);gl_PointSize=clamp(57./max(1.,gl_Position.w),2.,12.)*(1.+.72*emphasis);rgb=tint;}
'''
POINT_FRAG='''#version 330
in vec3 rgb; uniform float emphasis; out vec4 c;
void main(){
 float r=length(gl_PointCoord-.5)*2.;
 if(r>1.)discard;
 float glow=exp(-3.*r*r)*(1.-smoothstep(.56,1.,r));
 vec3 edge=mix(rgb,rgb*.45,smoothstep(.2,.65,r)*emphasis);
 c=vec4(edge,mix(glow,1.-smoothstep(.35,1.,r),emphasis));
}
'''

def font(name,size,korean):
    path=korean if name=='ko' else ROOT/'fonts'/name
    return ImageFont.truetype(str(path),size)

SERIF='cormorant-garamond-latin-600-normal.ttf'
ITAL='cormorant-garamond-latin-600-italic.ttf'
SANS='jost-latin-500-normal.ttf'
BOLD='outfit-latin-700-normal.ttf'

CUES=[
 (15,25,'Greeting','How are you?','A first step toward peace',0),
 (26,36,'Encouragement','Everything will go well.','Let someone know they are supported',6),
 (39,49,'Consideration','Can I give you a hand with anything?','Notice who might need help',7),
 (52,61,'Kind words','고마워요','Thank you',1),
 (65,74,'Gratitude','You’ve worked hard.','Notice the small things someone does',1),
 (77,86,'Kind words','Gracias','Thank you',1),
 (90,99,'Encouragement','Everything will go well.','Make room for hope',6),
 (103,113,'Compliment','You’re doing great!','Praise effort and growth',8),
 (117,128,'Consideration','Can I give you a hand with anything?','Offer help before it is asked for',7),
 (131,139,'Kind words','Merci','Thank you',1),
]

def artwork(korean, kind, data=None):
    im=Image.new('RGBA',(1152,512))
    d=ImageDraw.Draw(im)
    def line(text,y,size,face,fill):
        f=font(face,size,korean)
        while d.textlength(text,font=f)>1030:
            f=font(face,f.size-2,korean)
        d.text((576,y),text,font=f,fill=fill,anchor='mm')
    if kind=='word':
        name,phrase,meaning,index=data
        accent='#'+COLORS[index]
        d.rounded_rectangle((29,75,1122,435),radius=120,fill='#fff3e8ef',outline=accent,width=8)
        d.polygon([(167,432),(104,482),(263,425)],fill=accent)
        d.arc((49,96,1101,413),185,342,fill='#ffffff',width=4)
        line(name,144,46,SANS,'#49385c')
        line(phrase,244,81,'ko' if any(ord(x)>0xac00 and ord(x)<0xd7a4 for x in phrase) else SERIF,'#352344')
        line(meaning,352,43,SANS,'#593d56')
    elif kind=='opening':
        logo=Image.fromarray(logo_rgba(96));im.alpha_composite(logo,((1152-logo.width)//2,13))
        line('H E A L I N G   C O N C E R T',162,36,SANS,'#8e4256')
        line('The Words of Mother’s Love',254,80,SERIF,'#3d3251')
        line('That Bring Peace',348,79,ITAL,'#583749')
        line('L A S   V E G A S',441,27,SANS,'#664055')
    elif kind=='title':
        line('God Bless You!',231,157,SERIF,'#412844')
        d.rounded_rectangle((444,350,708,353),radius=2,fill='#a76156')
    else:
        line('H E A L I N G   C O N C E R T',105,38,BOLD,'#b84c60')
        line('The Words of',183,64,BOLD,'#333e68')
        line('Mother’s Love',275,108,BOLD,'#ba425a')
        line('That Bring Peace',390,104,BOLD,'#3d5790')
    return im

class Film:
    def __init__(self,korean):
        if not all(ord(c) in TTFont(korean).getBestCmap() for c in '고마워요'):
            raise ValueError('Korean font is missing the required Hangul glyphs')
        self.ctx=gl.create_standalone_context(backend='egl')
        ctx=self.ctx
        self.image=ctx.texture((W,H),4)
        self.depth=ctx.depth_renderbuffer((W,H))
        self.fbo=ctx.framebuffer([self.image],self.depth)
        self.sky=ctx.program(vertex_shader=SKY_VERT,fragment_shader=SKY_FRAG)
        self.skyvao=ctx.vertex_array(self.sky,[])
        self.mesh=ctx.program(vertex_shader=MESH_VERT,fragment_shader=MESH_FRAG)
        near=ctx.buffer(sphere(7,10).tobytes())
        far=ctx.buffer(sphere(4,6).tobytes())
        population=beds()
        self.banks=[]
        for start in range(-4,128,4):
            bank=population[(population[:,2]>=start)&(population[:,2]<start+4)]
            if not len(bank):
                continue
            buf=ctx.buffer(bank.tobytes())
            self.banks.append((start,len(bank),[
                ctx.vertex_array(self.mesh,[(base,'3f','vertex'),
                    (buf,'3f 3f 3f 1f 1f /i','center','scale','tint','phase','kind')])
                for base in (near,far)]))
        self.live=ctx.buffer(reserve=4096*44)
        fmt=('3f 3f 3f 1f 1f /i','center','scale','tint','phase','kind')
        self.livevao=ctx.vertex_array(self.mesh,[(near,'3f','vertex'),(self.live,*fmt)])
        self.ground=ctx.program(vertex_shader=GROUND_VERT,fragment_shader=GROUND_FRAG)
        v=[]
        for y in range(-6,145):
            for x in range(-24,24):
                for a,b in ((x,y),(x+1,y),(x,y+1),(x+1,y),(x+1,y+1),(x,y+1)):
                    v.append((a,terrain(a,b),b))
        self.groundvao=ctx.vertex_array(self.ground,[(ctx.buffer(np.array(v,'f4').tobytes()),'3f','vertex')])
        self.card=ctx.program(vertex_shader=CARD_VERT,fragment_shader=CARD_FRAG)
        self.cardvao=ctx.vertex_array(self.card,[(ctx.buffer(np.array([[-.5,-.5],[.5,-.5],[-.5,.5],[.5,.5]],'f4').tobytes()),'2f','pos')])
        self.cards={k:self.texture(artwork(korean,k)) for k in ('opening','title','end')}
        self.words=[self.texture(artwork(korean,'word',cue[2:])) for cue in CUES]
        self.logo=self.texture(Image.fromarray(logo_rgba(512,palette='poster')))
        self.point=ctx.program(vertex_shader=POINT_VERT,fragment_shader=POINT_FRAG)
        self.pointbuf=ctx.buffer(reserve=3000*24)
        self.pointvao=ctx.vertex_array(self.point,[(self.pointbuf,'3f 3f','vertex','tint')])
        rng=np.random.default_rng(497)
        self.origin=rng.uniform([-9,.25,-4],[9,4,133],(2300,3))
        self.velocity=rng.uniform([-.08,-.008,.025],[.085,.014,.16],(2300,3))
        self.phase=rng.uniform(0,6.28,2300)
        self.tints=np.array([color(COLORS[i%9]) for i in range(2300)])
        a=np.linspace(0,math.tau,520)
        self.heart=np.column_stack((np.sin(a)**3,(13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a))/17,.12*np.sin(a*3)))

    def texture(self,im):
        tex=self.ctx.texture(im.size,4,im.tobytes())
        tex.filter=(gl.LINEAR,gl.LINEAR)
        return tex

    def plaque(self,tex,point,r,u,size,alpha):
        if alpha < .004:
            return
        for key,value in (('center',point),('right',r),('up',u),('size',size)):
            self.card[key].value=tuple(value)
        self.card['opacity'].value=alpha
        tex.use()
        self.cardvao.render(gl.TRIANGLE_STRIP)

    def draw(self,t):
        ctx=self.ctx
        self.fbo.use()
        self.fbo.clear(0,0,0,1)
        finale=ease(140.5,151.8,t)
        level=float(np.interp(t,*np.asarray(PLAN['loudness']).T))
        rise=ease(132,147,t)
        day=.5+.29*level+.16*rise
        close=ease(29,35,t)*(1-ease(37,44,t))
        eye=np.array([.36*math.sin(t*.19)+.76*close,1.44+.16*math.sin(t*.15)-.33*close+4.10*rise,2.1+.65*t])
        target=eye+np.array([.30*math.sin(t*.14),.26-.9*rise,8.4])
        m,r,u,f=view(eye,target)
        vp=(perspective()@m).T.astype('f4').tobytes()
        ctx.disable(gl.BLEND|gl.DEPTH_TEST)
        self.sky['day'].value=day
        self.sky['endmix'].value=finale
        self.sky['time'].value=t
        self.skyvao.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        for program in (self.ground,self.mesh):
            program['vp'].write(vp)
            program['finale'].value=finale
            program['daylight'].value=day
        self.mesh['time'].value=t
        self.groundvao.render()
        for z,count,lod in self.banks:
            depth=z-eye[2]
            if -5<depth<85:
                lod[int(depth>12)].render(instances=count)
        ctx.enable(gl.BLEND|gl.PROGRAM_POINT_SIZE)
        ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
        motes=self.origin+self.velocity*t
        motes[:,0]+=.21*np.sin(self.phase+t*.43)
        motes[:,1]+=.19*np.sin(self.phase+t*.61)
        motes[:,2]=(motes[:,2]+4)%138-4
        color_array=self.tints.copy()
        focus=eye+f*8.1+u*.60
        morph=ease(135.2,141.7,t)
        if morph:
            heart=self.heart
            heart_pos=focus+heart[:,0,None]*r*2.05+heart[:,1,None]*u*2.0+heart[:,2,None]*f
            settle=ease(144.0,149.2,t)
            motes[:520]=(1-morph)*motes[:520]+morph*(heart_pos*(1-settle)+(focus+(.8*heart[:,0,None]*r+.72*heart[:,1,None]*u))*settle)
            color_array[:520]=np.where((heart[:,0]>0)[:,None], [.94,.25,.43],[.98,.57,.12])
        self.point['vp'].write(vp)
        self.pointbuf.write(np.column_stack((motes,color_array)).astype('f4').tobytes())
        self.point['emphasis'].value=0
        if morph:
            self.pointvao.render(gl.POINTS,vertices=len(motes)-520,first=520)
            self.point['emphasis'].value=morph*(1-ease(145.2,149.5,t))
            self.pointvao.render(gl.POINTS,vertices=520)
        else:
            self.pointvao.render(gl.POINTS,vertices=len(motes))
        ctx.disable(gl.DEPTH_TEST)
        self.card['vp'].write(vp)
        def local(x,y,depth):
            return eye+r*x+u*y+f*depth
        for name,a,b,c,d in [('opening',0,.8,5.75,6.6),('title',6.6,7.5,12.9,14.2)]:
            alpha=ease(a,b,t)*(1-ease(c,d,t))
            self.plaque(self.cards[name],local(0,.68+(.1*(1-alpha)),6.5),r,u,(7.3,3.24),alpha)
        for i,(a,b,*_) in enumerate(CUES):
            alpha=ease(a,a+1.1,t)*(1-ease(b-1.1,b,t))
            if alpha>.004:
                side=(-1)**i
                loc=local(side*(.27+.33*(1-alpha)) ,.60+.12*math.sin(.8*t+i),6.1+.32*(1-alpha))
                # Subtle dimensional turn as the bubble approaches its reading position.
                tilted=unit(r+f*.15*side*(1-alpha))
                self.plaque(self.words[i],loc,tilted,u,(6.55,2.91),alpha)
        if morph:
            globe=ease(136.8,140.1,t)*(1-ease(144.2,149.1,t))
            if globe>.01:
                rotation=t*.38
                theta=np.linspace(0,math.tau,36,endpoint=False)
                coords=[]
                for k in range(16):
                    a=math.tau*k/16+rotation
                    coords.extend(zip(.68*np.sin(theta)*np.cos(a),.68*np.cos(theta),.68*np.sin(theta)*np.sin(a)))
                points=np.array(coords)*globe
                globe_pos=focus+points[:,0,None]*r+points[:,1,None]*u+points[:,2,None]*f
                self.pointbuf.write(np.column_stack((globe_pos,np.tile([.24,.47,.73],(len(points),1)))).astype('f4').tobytes())
                self.pointvao.render(gl.POINTS,vertices=len(points))
            self.plaque(self.logo,focus+u*(.95*ease(146,149.3,t)),r,u,(2.15,1.39),ease(146,149.5,t))
            self.plaque(self.cards['end'],local(0,-.65,8.1),r,u,(7.02,3.12),ease(146.9,149.0,t))
        return self.fbo.read(components=3,alignment=1)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--font',type=Path,required=True)
    p.add_argument('--start',type=int,default=0)
    p.add_argument('--end',type=int,default=round(TOTAL*FPS))
    p.add_argument('--check',type=float,nargs='+')
    a=p.parse_args()
    film=Film(a.font)
    if a.check:
        a.out.mkdir(parents=True,exist_ok=True)
        for t in a.check:
            im=Image.frombytes('RGB',(W,H),film.draw(t)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.save(a.out/f'{t:06.2f}.jpg',quality=92)
        return
    if not 0<=a.start<a.end<=round(TOTAL*FPS):
        p.error('Invalid render range')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pixel_format','rgb24',
                           '-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-vf','vflip',
                           '-an','-c:v','libx264','-threads','2','-preset','ultrafast','-crf','18',
                           '-pix_fmt','yuv420p',str(a.out)],stdin=subprocess.PIPE) as proc:
        for i in range(a.start,a.end):
            proc.stdin.write(film.draw(i/FPS))
            if (i-a.start+1)%120==0:
                print(f'{i+1}/{a.end}',flush=True)
        proc.stdin.close()
        if proc.wait():
            raise SystemExit('ffmpeg failed')

if __name__=='__main__':
    main()

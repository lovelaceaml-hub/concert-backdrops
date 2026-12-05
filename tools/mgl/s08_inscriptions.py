"""Lit lettering in the garden's upper air, shaped from the approved campaign copy."""
from dataclasses import dataclass
import math

import moderngl as gl
import numpy as np
import kit


VERT = """#version 330
uniform mat4 vp;
uniform vec3 centre,right,down;
uniform vec4 rect;
out vec2 uv;
out float cameraDepth;
void main(){
    const vec2 corners[6]=vec2[6](vec2(0,0),vec2(1,0),vec2(1,1),
                                  vec2(0,0),vec2(1,1),vec2(0,1));
    const int slices=36;
    int cell=gl_VertexID/6;
    uv=corners[gl_VertexID%6];
    uv.x=(float(cell)+uv.x)/float(slices);
    vec2 at=rect.xy+uv*rect.zw;
    vec3 back=normalize(cross(right,down));
    vec3 face=centre+at.x*right+at.y*down+back*(at.x*at.x*.00015)*length(right);
    gl_Position=vp*vec4(face,1.);
    cameraDepth=gl_Position.w;
}
"""

FRAG = """#version 330
uniform sampler2D glyph,setDepth;
uniform vec2 glyphRange;
uniform vec3 ink,accent;
uniform float progress,opacity,glint;
in vec2 uv;
in float cameraDepth;
out vec4 pixel;
void main(){
    float depth=texelFetch(setDepth,ivec2(gl_FragCoord.xy),0).a;
    float visible=smoothstep(-.015,.035,depth-cameraDepth);
    vec2 masks=texture(glyph,uv).rg;
    float letterX=(uv.x-glyphRange.x)/max(.001,glyphRange.y-glyphRange.x);
    float head=mix(-.09,1.10,progress);
    float reveal=1.-smoothstep(head-.07,head,letterX);
    float edge=exp(-100.*abs(head-.045-letterX))*glint*(1.-progress);
    float alpha=masks.r*opacity*reveal*visible;
    float shade=masks.g*.36*opacity*reveal*visible*(1.-alpha);
    pixel=vec4(alpha*mix(ink,accent,edge)+shade*vec3(.003,.006,.018),alpha+shade);
}
"""


@dataclass
class Beat:
    text: str
    kind: str
    start: float
    fade: float
    end: float
    texture: object = None


class Inscription:
    rise = .78
    exit = .48

    def __init__(self, spec, colour, campaign):
        self.spec = spec
        self.accent = tuple((int(colour[i:i+2],16)/255.)**2.2 for i in (1,3,5))
        self.bounce = self.accent
        name = spec["id"]
        cue = campaign["edit"][name]
        phrases = campaign["phrases"][name]
        self.beats = [Beat(line,"spoken",start,fade,fade+self.exit)
                      for line,(start,fade) in zip(phrases,cue["phrases"],strict=True)]
        start,fade = cue["meaning"]
        self.beats.append(Beat(" ".join(campaign["meanings"][name]),"meaning",start,fade,fade+self.exit))
        for beat in self.beats:
            if math.ceil(beat.fade*60)-math.ceil((beat.start+self.rise)*60)<240:
                raise ValueError(f"{name}: {beat.text} holds for under four full seconds")
        if self.beats[-1].start-self.beats[-2].end<2.:
            raise ValueError(f"{name} needs an unobstructed gesture between quote and meaning")
        self.start=self.beats[0].start
        self.end=self.beats[-1].end

    def prepare(self,letters,surface):
        self.surface=surface
        self.label=self.image(letters,self.spec["id"].upper(),"sans-medium",32.,820.,.20)
        for beat in self.beats:
            font="serif-italic" if beat.kind=="spoken" else "serif"
            beat.texture=self.image(letters,beat.text,font,110. if beat.kind=="spoken" else 69.,1500.)

    @staticmethod
    def image(letters,text,font,size,max_width,tracking=0.):
        face=letters.font(font,size)
        estimate=face.getlength(text)/letters.k+tracking*size*len(text)
        size*=min(1.,max_width/max(estimate,.01))
        piece,_=letters.word(text,font,size,track=tracking)
        ys,xs=np.where(piece["cover"]>.12)
        return (piece["tex"],piece["w"],piece["h"],(xs.min()+xs.max())/(2*letters.k),
                (ys.min()+ys.max())/(2*letters.k),(xs.min()/(piece["w"]*letters.k),xs.max()/(piece["w"]*letters.k)))

    def current(self,t):
        return next((beat for beat in self.beats if beat.start<=t<beat.end),None)

    def presence(self,t):
        beat=self.current(t)
        return (float(kit.smooth(beat.start,beat.start+self.rise,t)*(1-kit.smooth(beat.fade,beat.end,t)))
                if beat else 0.)

    def pose(self,lens,t):
        if not self.current(t):
            return None
        # The three etched glass instruments are bolted to their respective landings.
        return self.surface

    def draw(self,stage,lens,t,program,quad):
        beat=self.current(t)
        if not beat:
            return
        centre,right,down=self.pose(lens,t)
        enter=float(kit.smooth(beat.start,beat.start+self.rise,t))
        leave=float(kit.smooth(beat.fade,beat.end,t))
        # The crest gathers once on the first utterance; the finished word is quiet cream.
        sheen=float(self.spec["id"]=="gratitude" and beat is self.beats[0])
        ink=(1.21,1.005,.74) if beat.kind=="spoken" else (1.075,.95,.79)
        right=right*(.983+.017*enter)
        common=dict(vp=lens.vp,centre=tuple(centre),right=tuple(right),down=tuple(down),
                    glyph=0,setDepth=1,accent=self.accent,opacity=1.-leave)
        stage.hdr.use(1)
        def paint(image,y,colour,reveal,glint):
            tex,w,h,mx,my,bounds=image
            tex.use(0)
            kit.put(program,**common,rect=(-mx,y-my,w,h),glyphRange=bounds,ink=colour,
                    progress=reveal,glint=glint)
            quad.render(gl.TRIANGLES,vertices=6*36)
        if beat.kind=="spoken":
            paint(self.label,-94.,(1.03,.81,.56),min(1.,enter*1.65),0.)
        paint(beat.texture,11.*(1.-enter)-4.*leave,ink,enter,sheen)


def station(lens, garden, ground, bronze, lapis):
    """Permanent engraved glass harp, tensioned between two planted brass uprights."""
    depth=lens.focus*.86
    unit=2.*depth*lens.tan/1080.
    right=kit.unit(lens.r-.065*lens.f+.011*lens.u)*unit
    down=-kit.unit(np.cross(right,lens.f))*unit
    back=kit.unit(np.cross(right,down))
    centre=lens.pos+depth*lens.f+330.*unit*lens.u
    def face(x,y):
        return centre+x*right+y*down+back*(.00015*x*x)*unit
    parts=[]
    for side in (-1,1):
        top=face(side*890,-112)
        foot=top.copy()
        foot[1]=ground(top[2],garden["levels"],garden["boundaries"])
        foot+=.36*side*lens.r
        s=np.linspace(0.,1.,28)
        stem=foot+s[:,None]*(top-foot)+np.sin(np.pi*s)[:,None]*side*.14*lens.r
        parts.append(kit.tube(stem,.013,8,bronze))
        parts.append(kit.move(kit.lathe([[(.082,0),(.082,.055),(.048,.095),(.034,.140)]],around=18,mat=lapis),foot))
        for y in (-118.,49.):
            path=np.array([face(side*x,y+.00048*(x-695.)**2) for x in np.linspace(695.,891.,23)])
            parts.append(kit.tube(path,.004,7,bronze))
    # Polished upper/lower glass arrises catch light, with a clear open centre
    # for the etched lettering. Long side edges join the actual bronze sockets.
    for y in (-142.,67.):
        profile=np.array([face(x,y)+back*.006 for x in np.linspace(-895.,895.,47)])
        parts.append(kit.tube(profile,.0028,6,lapis))
    columns=np.linspace(-895.,895.,61)
    v=np.linspace(0.,1.,9)
    rows=[]
    for x in columns:
        # The optically clear casting tapers towards its forks. A scalloped
        # shoulder and thickened grazing edge distinguish it from a title card.
        narrows=kit.smooth(.81,1.,abs(x)/895.)
        top=-142.+narrows*81.+8.*math.sin(.003*x)
        base=67.-narrows*94.+4.*math.sin(.004*x+.4)
        rows.append([face(x,top+(base-top)*a)+.006*back for a in v])
    return (centre,right,down),kit.join(parts),kit.sheet(rows)

GLASS_VERT="""#version 330
in vec3 pos,nrm; in vec2 st;
uniform mat4 vp; uniform float reflecting,plane;
out vec3 world,normal; out vec2 uv;
void main(){
    world=pos;normal=nrm;uv=st;
    vec3 q=pos;if(reflecting>.5)q.y=2.*plane-q.y;
    gl_Position=vp*vec4(q,1.);
}
"""
GLASS_FRAG="""#version 330
in vec3 world,normal; in vec2 uv;
uniform vec3 eye; uniform float reflecting,plane;
out vec4 pixel;
void main(){
    if(reflecting>.5 && world.y<plane+.012)discard;
    vec3 v=normalize(eye-world),n=normalize(normal);
    float rim=pow(1.-abs(dot(n,v)),3.);
    float edge=(1.-smoothstep(.002,.009,min(uv.y,1.-uv.y)))*(.28+.72*rim);
    float key=pow(abs(dot(n,normalize(v+vec3(-.41,.66,.43)))),36.);
    float alpha=.006+.052*rim+.36*edge+.026*key;
    pixel=vec4(alpha*(vec3(.17,.22,.39)+edge*vec3(.56,.37,.17)+.35*key),alpha);
}
"""

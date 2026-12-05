"""Three dimensional lake inscriptions and water sculpted from the two campaign hearts."""
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import kit
from lettering import FONTS, TYPE

# With the same real geometry in the mirror pass, each inscription colours the water below it.
LETTER_VERT = """#version 330
in vec3 pos; in vec2 st;
uniform mat4 vp;
uniform vec3 origin, side, vertical, normal;
uniform float size, mirror;
out vec2 uv; out vec3 inscriptionWorld;
void main(){
 uv=st;
 float bow=.32*(1.-4.*pos.x*pos.x);
 vec3 w=origin+size*(side*pos.x+vertical*pos.y+.082*normal*bow);
 inscriptionWorld=w;
 gl_Position=vp*vec4(w.x,mirror*w.y,w.z,1.);
}
"""
LETTER_FRAG = """#version 330
in vec2 uv; in vec3 inscriptionWorld; out vec4 o;
uniform sampler2D lettering;
uniform vec3 tint;
uniform float enter, leave, mirror, elapsed;
void main(){
 vec4 ink=texture(lettering,uv);
 float limit=enter*1.18-.08;
 float mainFade=1.-smoothstep(0.,.65,leave);
 float smallFade=1.-smoothstep(.32,1.,leave);
 float written=1.-smoothstep(limit-.025,limit,uv.x);
 float a=max(ink.r*mainFade,ink.g*smallFade)*written;
 vec2 stepUV=1./vec2(textureSize(lettering,0));
 float bevel=max(ink.r-texture(lettering,uv-vec2(2.,2.4)*stepUV).r,0.);
 float carved=max(ink.r-texture(lettering,uv+vec2(1.7,2.1)*stepUV).r,0.);
 float ribbon=exp(-pow((uv.x-limit+.022)/.044,2.))*(1.-smoothstep(.90,1.,enter));
 float glint=pow(max(0.,1.-abs(uv.x-.03-mod(elapsed*.12,1.4))*16.),4.);
 vec3 base=mix(vec3(.96,.89,.76),tint,ink.b);
 base*=1.-.23*carved;
 vec3 radiance=base*(1.+ink.b*(.36+.35*glint)) + vec3(.38,.27,.15)*bevel+tint*ribbon*.95;
 // The stroke reflects two travelling water bands. Their movement follows
 // position in the lake while the engraving and its bright core stay put.
 float tide=sin(dot(inscriptionWorld.xz,vec2(.82,.53))-.92*elapsed);
 float caustic=pow(max(0.,tide),11.);
 radiance+=a*caustic*vec3(.080,.055,.085);
 float shade=ink.a*.72*written*smallFade;
 if(mirror<0.){ radiance*=.42; shade=0.; }
 if(a+shade<.001) discard;
 o=vec4(radiance*a,a+shade*(1.-a));
}
"""

def inscription_texture(stage, read, lines, label, meaning):
    scale = max(1.,min(2.,stage.W/1920.))
    width,height=round(1440*scale),round(470*scale)
    face,small,tint=[Image.new("L",(width,height)) for _ in range(3)]
    def line(mask,y,text,style,point_size,tracking=0.):
        point_size=round(point_size*scale)
        tracking*=scale
        file=str(TYPE / (FONTS[style] + ".ttf"))
        font=ImageFont.truetype(file,point_size)
        advance=font.getlength(text)+(len(text)-1)*tracking
        if advance>width-100*scale:
            point_size=int(point_size*(width-100*scale)/advance)
            font=ImageFont.truetype(file,point_size)
            advance=font.getlength(text)+(len(text)-1)*tracking
        pen=ImageDraw.Draw(mask)
        if tracking:
            x=(width-advance)*.5
            for char in text:
                pen.text((round(x),round(y*scale)),char,anchor="lt",font=font,fill=255)
                x+=font.getlength(char)+tracking
        else:
            pen.text((width/2,round(y*scale)),text,anchor="mt",font=font,fill=255)
    if label:
        for mask in (face,tint):
            line(mask,49,read["name"].upper(),"sans-medium",48,6.0)
            pen=ImageDraw.Draw(mask)
            for sign in (-1.,1.):
                points=[]
                for q in np.linspace(-1,1,93):
                    x=720+q*105
                    y=116+sign*4.5*np.cos(q*np.pi*1.32)*(1-q*q)
                    points.append((round(x*scale),round(y*scale)))
                pen.line(points,fill=190,width=max(1,round(2*scale)))
    y=149 if label or len(lines)>1 else 173
    for text in lines:
        line(small if meaning else face, y, text, "serif" if meaning else "serif-bold-italic",
             84 if meaning else 112)
        y+=93 if meaning else 112
    union = np.maximum(np.array(face), np.array(small))
    penumbra = Image.fromarray(union).filter(ImageFilter.GaussianBlur(7.5*scale))
    rgba = Image.merge("RGBA", (face, small, tint, penumbra))
    tex = stage.ctx.texture((width, height), 4, rgba.tobytes())
    tex.build_mipmaps()
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    tex.repeat_x = tex.repeat_y = False
    return tex

class Inscriptions:
    def __init__(self, stage, cfg, colours):
        self.program = stage.ctx.program(vertex_shader=LETTER_VERT, fragment_shader=LETTER_FRAG)
        u, v = np.meshgrid(np.linspace(0,1,33), np.linspace(0,1,3), indexing="ij")
        grid = np.stack([u-.5, (.5-v)*470/1440, 0*u], -1)
        self.mesh = stage.mesh(self.program, kit.sheet(grid, uv=np.stack([u,v],-1)))
        self.pages = []
        track=kit.Track(cfg["camera"])
        for read in cfg["readings"]:
            if read["name"]=="Apology":
                beats=[(30.1,37.0,[read["phrase"][0]],True,False),
                       (37.9,45.4,[read["phrase"][1]],False,False),
                       (53.8,64.5,read["meaning"],False,True)]
            else:
                beats=[(read["start"],read["change"]-1.5,read["phrase"],True,False),
                       (read["change"]+1.25,read["end"],read["meaning"],False,True)]
            for t0,t1,lines,label,meaning in beats:
                tx=inscription_texture(stage,read,lines,label,meaning)
                # Nail the letter surface to the lake. The survey at the middle of
                # this beat is performed only once; the moving camera can now
                # pass its fixed position and its reflection on the water.
                survey=kit.lens_at(track,(t0+t1)*.5,16./9.)
                pool=np.asarray(cfg["pools"][read["pool"]]["at"])
                bank=np.array([pool[0],.7,pool[1]])
                distance=np.clip(np.dot(bank-survey.pos,survey.f),5.5,34.)
                if read["name"]=="Apology":
                    distance=4.40 if meaning else 8.2
                edge=(2*read["x"]-1)*(.69 if meaning else .75)
                if read["name"]=="Inclusiveness" and meaning:
                    # The eastward departure must clear the leftmost letter
                    # before the pan carries the stationary surface behind us.
                    edge+=.20
                face=kit.unit(survey.f+survey.r*.048)
                side=kit.unit(np.cross(face,[0.,1.,0.]))
                # An upright, lightly swept veil of reflected light, leaning
                # towards the water; never attached to the lens during travel.
                vertical=kit.unit(np.cross(side,face)+face*.20)
                origin=survey.pos+distance*(survey.f+survey.tan*(survey.r*survey.aspect*edge+survey.u*.44))
                width=distance*2*survey.tan*survey.aspect*(.64 if meaning else .62)
                self.pages.append((t0,t1,tx,colours[read["pool"]],origin,side,vertical,face,width))

    def draw(self, stage, lens, t, mirror, pools):
        for t0,t1,tx,colour,origin,side,vertical,face,size in self.pages:
            if not t0 < t < t1:
                continue
            tx.use(6)
            ctx=stage.ctx
            ctx.enable(gl.BLEND)
            ctx.blend_func = (gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            ctx.fbo.depth_mask = False
            kit.put(self.program, vp=lens.vp, origin=tuple(origin), side=tuple(side),
                    vertical=tuple(vertical), normal=tuple(face), size=float(size), mirror=mirror,
                    lettering=6,tint=tuple(colour),enter=float(kit.smooth(t0,t0+1.25,t)),
                    leave=float(kit.smooth(t1-1.1,t1,t)),elapsed=t-t0)
            self.mesh.render()
            ctx.fbo.depth_mask = True
            ctx.disable(gl.BLEND)

# Rounded glass crests swell out of the lake. Their footprint comes from the official mark.
CREST_VERT = """#version 330
in vec3 pos; in vec2 st;
uniform mat4 vp; uniform vec4 heartRect;
uniform sampler2D heartTex; uniform float t, mirror, rise, lift, crestIndex;
out vec3 world; out vec2 uv;
float component(vec4 m){return mix(m.r,m.g,crestIndex);}
float relief(float m, float wide){
 return 2.5*pow(max(0.,sin(3.14159*m)),.85)+.55*wide+.20*m;
}
void main(){
 uv=st; vec4 sampleMask=textureLod(heartTex,st,0.);
 float m=component(sampleMask);
 vec2 footprint=(st-.5)*vec2(1.7,-1.2)*heartRect.z+heartRect.xy;
 float y=relief(m,sampleMask.b)*rise;
 float tilt=lift*.76;
 vec2 local=footprint-heartRect.xy;
 world=vec3(footprint.x, .025+y-local.y*sin(tilt)+lift*12., heartRect.y+local.y*cos(tilt));
 gl_Position=vp*vec4(world.x,world.y*mirror,world.z,1.);
}
"""
CREST_FRAG = """#version 330
in vec3 world; in vec2 uv; out vec4 o;
uniform sampler2D heartTex, rippleTex;
uniform float t, rise, lift, crestIndex, fade, mirror;
uniform vec3 heartColL,heartColR,realEye,SUN,MOON;
void main(){
 vec4 material=texture(heartTex,uv);
 float m=mix(material.r,material.g,crestIndex);
 float edge=pow(max(sin(3.14159*m),0.),.62);
 float a=smoothstep(.04,.21,edge)*rise*fade;
 if(a<.009) discard;
 vec3 n=normalize(cross(dFdx(world),dFdy(world)));
 vec3 v=normalize(realEye-world); if(dot(n,v)<0.) n=-n;
 float fres=pow(1.-max(0.,dot(n,v)),3.);
 float cap=pow(max(0.,dot(n,normalize(SUN+v))),26.);
 vec2 ripple=texture(rippleTex,world.xz*.34+vec2(t*.012,-t*.008)).rg-.5;
 vec3 micro=normalize(n+vec3(ripple.x,.0,ripple.y)*.13);
 vec3 reflected=reflect(-v,micro);
 vec3 dye=mix(heartColL,heartColR,crestIndex);
 float thickness=material.b;
 vec3 transmission=mix(vec3(.016,.052,.082),dye*.47,pow(edge,2.4))*(.75+.25*ripple.x);
 float sky=clamp(reflected.y*.9+.21,0.,1.);
 vec3 reflection=mix(vec3(.012,.028,.062),vec3(.54,.68,.76),sky);
 float sun=pow(max(0.,dot(reflected,SUN)),94.);
 float gleam=pow(max(0.,dot(micro,normalize(SUN+v))),58.);
 vec3 c=mix(transmission,reflection,.15+.72*fres)+dye*.27*edge*edge+
        vec3(1.,.80,.57)*(cap*.19+gleam*.73+sun*1.75)+.028*thickness;
 if(mirror<0.) c*=.69;
 o=vec4(c*a,a);
}
"""
CARD_FRAG = """#version 330
in vec2 uv; out vec4 o; uniform float opacity;
void main(){
 vec2 p=uv-.5;
 float pearl=exp(-3.*dot(p*vec2(.9,1.25),p*vec2(.9,1.25)));
 vec3 dusk=mix(vec3(.115,.245,.37),vec3(.58,.26,.15),smoothstep(.12,.92,uv.x));
 vec3 paper=mix(dusk,vec3(.92,.79,.58),pearl*.89);
 float bank=.07+.038*sin(uv.x*6.+1.)+.021*sin(uv.x*19.);
 float seam=exp(-abs(uv.y-bank)*310.);
 paper+=seam*vec3(.16,.078,.028);
 paper*=.84+.16*smoothstep(bank-.025,bank+.025,uv.y);
 o=vec4(paper*opacity,opacity);
}
"""

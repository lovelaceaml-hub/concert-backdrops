"""Project starlight lettering across a gently curved plane above the cloud deck."""
import numpy as np
import moderngl as gl

import kit


VERTEX = """#version 330
in vec2 coord;
uniform mat4 vp;
uniform vec3 station, rightAxis, upAxis, normalAxis;
uniform vec2 extent;
out vec2 uv;
out float fold;
void main(){
    uv=coord*.5+.5;
    fold=.18*coord.x*coord.x+.12*coord.y;
    vec3 pos=station+rightAxis*coord.x*extent.x+upAxis*coord.y*extent.y
             +normalAxis*fold;
    gl_Position=vp*vec4(pos,1.);
}
"""

FRAGMENT = """#version 330
in vec2 uv; in float fold;
uniform sampler2D ink; uniform vec2 stepUV; uniform float tilt;
out vec4 colour;
void main(){
    vec4 face=texture(ink,uv);
    // Light catches the top of the relief. The entire middle stroke stays cream.
    float above=texture(ink,uv+stepUV*vec2(-1.,1.)).a;
    float below=texture(ink,uv+stepUV*vec2(1.,-1.)).a;
    float lip=clamp(face.a-above,0.,1.);
    float side=clamp(face.a-below,0.,1.);
    vec3 c=face.rgb*(1.-.12*side) + vec3(.48,.33,.19)*lip*(1.+tilt*.2);
    colour=vec4(c*(1.-.09*fold),face.a);
}
"""

CARD = """#version 330
in vec2 uv; uniform float reveal; out vec4 colour;
void main(){
    vec2 p=uv-vec2(.5,.64);
    float glow=exp(-dot(p*vec2(1.8,2.5),p*vec2(1.8,2.5))*3.);
    vec3 c=mix(vec3(.009,.014,.047),vec3(.036,.064,.15),glow);
    c+=vec3(.022,.008,.012)*exp(-length(uv-vec2(.84,.33))*4.);
    colour=vec4(c*reveal,reveal);
}
"""


MIST = """#version 330
in vec2 uv; uniform float readLight, time; out vec4 colour;
void main(){
    // The shadowed side of a cloud bank fills the near, lower field. Its
    // irregular top catches a little blue from the sky as the camera advances.
    float ridge=.39+.022*sin(uv.x*8.+time*.08)+.013*sin(uv.x*17.-time*.05);
    float depth=1.-smoothstep(ridge-.17,ridge+.15,uv.y);
    float cover=readLight*depth*.85;
    float scatter=.5+.5*sin(uv.x*4.+uv.y*8.-time*.057);
    vec3 c=mix(vec3(.005,.009,.027),vec3(.023,.030,.067),scatter);
    colour=vec4(c*cover,cover);
}
"""


class CloudWriting:
    def __init__(self, stage):
        ctx = stage.ctx
        self.ink = ctx.texture((stage.W,stage.H),4,dtype='f2')
        self.ink.filter = (gl.LINEAR, gl.LINEAR)
        self.ink.repeat_x = self.ink.repeat_y = False
        self.fbo = ctx.framebuffer([self.ink])
        self.prog = ctx.program(vertex_shader=VERTEX,fragment_shader=FRAGMENT)
        x,y = np.meshgrid(np.linspace(-1,1,26),np.linspace(-1,1,9))
        uv = np.stack([x,y],-1).astype('f4')
        ids = np.arange(x.size,dtype='i4').reshape(x.shape)
        a,b,c,d = ids[:-1,:-1],ids[:-1,1:],ids[1:,:-1],ids[1:,1:]
        faces = np.stack([a,b,c,c,b,d],-1)
        self.sheet = ctx.vertex_array(self.prog, [(ctx.buffer(uv.tobytes()),'2f','coord')],ctx.buffer(faces.tobytes()))
        self.card = stage.screen(CARD)
        self.mist = stage.screen(MIST)

    def draw(self,scene,stage,t,blocks):
        ctx=stage.ctx
        self.fbo.use()
        self.fbo.clear(0,0,0,0)
        ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
        for block in blocks:
            block.draw(t,scene.blocks)
        ctx.blend_func=(gl.ONE,gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE)
        stage.sum_fbo.use()
        # Light projected into near mist tracks the camera by its earlier pose. Depth
        # produces real parallax as it rounds a close paper star, with no jitter.
        lens=scene.lens(t,stage.W/stage.H,(0,0))
        beam=scene.lens(max(0,t-.11),lens.aspect,(0,0))
        depth=15.
        station=beam.pos+depth*beam.f
        self.ink.use(0)
        kit.put(self.prog,ink=0,vp=lens.vp,station=tuple(station),rightAxis=tuple(beam.r),
                upAxis=tuple(beam.u),normalAxis=tuple(beam.f),
                extent=(depth*beam.tan*beam.aspect,depth*beam.tan),
                stepUV=(1./stage.W,1./stage.H),tilt=beam.r[1])
        self.sheet.render(gl.TRIANGLES)

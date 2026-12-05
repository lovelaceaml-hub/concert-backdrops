from pathlib import Path
import numpy as np

def load_probe(ctx, scene):
    path=Path(__file__).parent / "data" / scene / "lighting/sky.npz"
    with np.load(path) as sample:
        rgb=sample["radiance"]
        texture=ctx.texture((rgb.shape[1],rgb.shape[0]),3,rgb.tobytes(),dtype="f2")
        texture.repeat_y=False
        texture.build_mipmaps()
        return texture,float(sample["source_key"])

SKY_PROBE = """
uniform sampler2D skyProbe;
uniform float sourceKey;
vec3 measuredSky(vec3 ray, vec3 key, float roughness) {
    vec2 uv=vec2((atan(ray.x,-ray.z)-atan(key.x,-key.z))*.15915494+sourceKey,
                 acos(clamp(ray.y,-1.,1.))*.31830989);
    vec3 light=textureLod(skyProbe,uv,roughness).rgb;
    return light/(1.+.36*max(light.r,max(light.g,light.b)));
}
"""

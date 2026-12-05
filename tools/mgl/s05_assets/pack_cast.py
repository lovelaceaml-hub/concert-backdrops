"""Convert the two Song 5 GLBs to small, renderer-ready assets."""
from io import BytesIO
from pathlib import Path
import json
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

root = Path(sys.argv[-2]).resolve()
out = Path(sys.argv[-1])
for source in sorted((root / "cast").glob("*.glb")):
    glb = source.read_bytes()
    n = struct.unpack_from("<I", glb, 12)[0]
    doc, data = json.loads(glb[20:20+n]), memoryview(glb)[28+n:]
    def view(i):
        spec = doc["bufferViews"][i]
        start = spec.get("byteOffset", 0)
        return data[start:start+spec["byteLength"]]
    def accessor(i):
        a = doc["accessors"][i]
        dtype = np.dtype({5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]])
        width = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4, "MAT4":16}[a["type"]]
        stride = doc["bufferViews"][a["bufferView"]].get("byteStride",dtype.itemsize*width)
        return np.ndarray((a["count"],width),dtype,view(a["bufferView"]),
                          offset=a.get("byteOffset",0),strides=(stride,dtype.itemsize)).copy()
    def image(reference, *, alpha=False, normal=False, wardrobe=False):
        if reference is None:
            return np.array([], dtype=np.uint8)
        if reference == "eyes":
            im = Image.open(root/"pack/eyes/materials/brown_eye.png")
        else:
            image_id = doc["textures"][reference]["source"]
            im = Image.open(BytesIO(view(doc["images"][image_id]["bufferView"])))
        im = im.convert("RGBA" if alpha else "RGB")
        im.thumbnail((512,512) if normal else (1024,1024), Image.Resampling.LANCZOS)
        if wardrobe:
            # Borrow fabric from the unprinted torso panel. Keep the photographed weave and cut.
            cx, cy, donor_x, half_x, half_y = ((.790,.225,.241,.083,.079) if source.stem=="flora"
                                                  else (.559,.166,.180,.067,.066))
            ww, hh = im.size
            rect = lambda x: tuple(round(v) for v in ((x-half_x)*ww,(cy-half_y)*hh,
                                                       (x+half_x)*ww,(cy+half_y)*hh))
            sample = im.crop(rect(donor_x))
            mask = Image.new("L",sample.size)
            ImageDraw.Draw(mask).ellipse((0,0,sample.width-1,sample.height-1), fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(3.))
            im.paste(sample,rect(cx)[:2],mask)
            h, s, v = (np.array(channel) for channel in im.convert("HSV").split())
            # Preserve the photographed weave and seams while changing the blue fabric.
            yy = np.indices(h.shape)[0] / h.shape[0]
            trim = (h < 31) & (s > 105) & (yy < .39)
            cloth = ((h > 122) & (h < 192) & (s > 49)) | trim
            v[trim] = np.clip(v[trim].astype(float) * .56, 0, 255)
            h[cloth] = 14 if source.stem == "flora" else 111
            s[cloth] = np.minimum(s[cloth], 151 if source.stem == "flora" else 125)
            v[cloth] = np.clip(v[cloth].astype(float)*(1.28 if source.stem=="flora" else .93),0,255)
            im = Image.merge("HSV",tuple(Image.fromarray(a) for a in (h,s,v))).convert("RGB")
        dst = BytesIO()
        if alpha:
            im.save(dst,"PNG",optimize=True)
        else:
            im.save(dst,"JPEG",quality=91,subsampling=0,optimize=True)
        return np.frombuffer(dst.getvalue(), np.uint8)
    skin = doc["skins"][0]
    nodes = doc["nodes"]
    joints = skin["joints"]
    parents = {child:i for i,node in enumerate(nodes) for child in node.get("children",[])}
    arrays = dict(names=np.array([nodes[i]["name"] for i in joints]),
                  parents=np.array([joints.index(parents[i]) if parents.get(i) in joints else -1 for i in joints]),
                  translation=np.array([nodes[i].get("translation",[0,0,0]) for i in joints]),
                  rotation=np.array([nodes[i].get("rotation",[0,0,0,1]) for i in joints]),
                  inverse=accessor(skin["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1))
    mesh_id = 0
    for node in nodes:
        if "mesh" not in node:
            continue
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            attrs = primitive["attributes"]
            vertex = np.column_stack([accessor(attrs[a]) for a in ("POSITION","NORMAL","TEXCOORD_0","JOINTS_0","WEIGHTS_0")])
            assert np.max(np.abs(vertex[:,:3])) < 3
            arrays[f"vertices_{mesh_id}"] = vertex.astype("f4")
            arrays[f"elements_{mesh_id}"] = accessor(primitive["indices"]).astype("u4")
            material = doc["materials"][primitive["material"]] if "material" in primitive else {}
            base = material.get("pbrMetallicRoughness",{})
            eye = node["name"].startswith("Eyes")
            skin = node["name"].startswith("Skin")
            alpha = node["name"].startswith(("Hair","Eyebrows","Eyelashes"))
            tex = base.get("baseColorTexture",{}).get("index")
            normal = material.get("normalTexture",{}).get("index")
            arrays[f"tex_{mesh_id}"] = image("eyes" if eye else tex,alpha=alpha,wardrobe="casualsuit" in node["name"])
            arrays[f"normal_{mesh_id}"] = image(normal,normal=True)
            arrays[f"surface_{mesh_id}"] = np.array([float(alpha),float(skin),float(eye),base.get("roughnessFactor",.42 if eye else .8)],"f4")
            mesh_id += 1
    arrays["mesh_count"] = mesh_id
    np.savez_compressed(out / f"{source.stem}.npz", **arrays)

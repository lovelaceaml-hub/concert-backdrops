"""Prepare the film's compact mesh, colour/emission and packed PBR atlases from Lantern.glb."""
import hashlib
import io
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def convert(source, dest):
    raw = source.read_bytes()
    length = struct.unpack_from("<I", raw, 12)[0]
    model = json.loads(raw[20:20+length])
    binary = memoryview(raw)[28+length:]

    def view(index):
        part = model["bufferViews"][index]
        offset = part.get("byteOffset", 0)
        return binary[offset:offset+part["byteLength"]]

    def array(index):
        spec = model["accessors"][index]
        form = {5123: "<u2", 5126: "<f4"}[spec["componentType"]]
        return np.frombuffer(view(spec["bufferView"]), form).reshape(spec["count"], -1)

    meshes, faces = [], []
    offset = 0
    for node in (n for n in model["nodes"] if "mesh" in n):
        prim = model["meshes"][node["mesh"]]["primitives"][0]
        attr = prim["attributes"]
        xyz = (array(attr["POSITION"]) + node["translation"]) * [-1, 1, -1]
        nrm = array(attr["NORMAL"]) * [-1, 1, -1]
        meshes.append(np.column_stack([xyz, nrm, array(attr["TEXCOORD_0"]), np.full(len(xyz), 14)]))
        faces.append(array(prim["indices"]).reshape(-1, 3).astype("u4") + offset)
        offset += len(xyz)
    vertices = np.concatenate(meshes).astype("f4")
    vertices[:, 1] -= vertices[:, 1].min()
    vertices[:, :3] *= 2.85 / vertices[:, 1].max()
    np.savez_compressed(dest/"lantern.npz", vertices=vertices, faces=np.concatenate(faces))
    textures = [Image.open(io.BytesIO(view(im["bufferView"]))).convert("RGB").resize(
        (768, 768), Image.Resampling.LANCZOS) for im in model["images"]]
    albedo, metal_rough, normal, emit = textures
    albedo.putalpha(emit.getchannel("R"))
    albedo.save(dest/"lantern-rgbe.png", optimize=True)
    Image.merge("RGB", (normal.getchannel("R"), normal.getchannel("G"), metal_rough.getchannel("G"))).save(
        dest/"lantern-nnr.jpg", quality=93, subsampling=0)
    print("Source SHA-256", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    convert(Path(sys.argv[1]), Path(sys.argv[2]))

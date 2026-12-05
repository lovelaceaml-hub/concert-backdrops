"""Crop the CC0 hm08 base mesh to the head and the two eye spheres."""
import collections
import numpy as np
from pathlib import Path
import sys

positions = []
groups = collections.defaultdict(list)
for line in Path(sys.argv[1]).read_text().splitlines():
    if line.startswith("v "):
        positions.append(tuple(map(float,line.split()[1:4])))
    elif line.startswith("g "):
        group = line.split()[1]
    elif line.startswith("f "):
        groups[group].append(tuple(int(v.split("/")[0])-1 for v in line.split()[1:]))
positions = np.array(positions)
triangles = []
labels = []
for name, material in (("body",2),("helper-l-eye",5),("helper-r-eye",5)):
    for face in groups[name]:
        if np.min(positions[list(face),1]) < 5.99:
            continue
        p = positions[list(face)].mean(axis=0)
        mouth = name=="body" and abs(p[0])<.30 and 6.58<p[1]<6.76 and p[2]>1.44
        for i in range(1,len(face)-1):
            triangles.append((face[0],face[i],face[i+1]))
            labels.append(3 if mouth else material)
indices, inverses = np.unique(triangles, return_inverse=True)
faces = inverses.reshape(-1,3).astype('i4')
mesh = (positions[indices]-[0,7.27,.68]) * [.105,.104,.111]
normals = np.zeros_like(mesh)
tri_normals = np.cross(mesh[faces[:,1]]-mesh[faces[:,0]],mesh[faces[:,2]]-mesh[faces[:,0]])
for i in range(3):
    np.add.at(normals,faces[:,i],tri_normals)
normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
assert np.mean(normals[mesh[:,2]>.09,2]) > 0, "The face normals must point toward the camera."
# Preserve smooth normals across the narrow lip colour boundary while supplying a flat material index.
points = faces.reshape(-1)
verts = np.c_[mesh[points],normals[points],mesh[points,:2],np.repeat(labels,3)]
verts, indices = np.unique(verts,axis=0,return_inverse=True)
np.savez_compressed(sys.argv[2],vertices=verts.astype('f4'),faces=indices.reshape(-1,3).astype('i4'))

# Song 8 portrait geometry

`portrait.npz` contains the head and eye spheres cropped from the MakeHuman hm08 base mesh.
The mesh is dedicated to the public domain under CC0 1.0. Only geometry is included.
The costumes, hair, iris meshes, rig, animated poses and materials are authored for this film.

- [Pinned source mesh, including its CC0 notice](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj)
- [Upstream asset license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md)

To regenerate the asset, download the pinned `base.obj` and run
`python tools/mgl/assets/s08/crop_portrait.py base.obj tools/mgl/assets/s08/portrait.npz`
using the shot kit’s NumPy environment.

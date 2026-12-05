# Song 8 portrait geometry

`portrait.npz` contains the head and eye spheres cropped from the MakeHuman hm08 base mesh.
The mesh is dedicated to the public domain under CC0 1.0. Only geometry is included.
The costumes, hair, iris meshes, rig, animated poses and materials are authored for this film.

- [Pinned source mesh, including its CC0 notice](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj)
- [Upstream asset license](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md)

To regenerate the asset, download the pinned `base.obj` and run
`python tools/mgl/assets/s08/crop_portrait.py base.obj tools/mgl/assets/s08/portrait.npz`
using the shot kit’s NumPy environment.

## Carriage lights

Microsoft's *Lantern*, originally contributed by sbtron in 2017, supplies the wooden bracket, hanging chain, metal housing and emissive glass used along the terrace. The catalog credits the asset under CC0 1.0. The converter reads the uncompressed glTF binary, applies the authored node transforms, sets a 2.85 m height and packs the colour, emission, tangent-space normal and roughness channels into two reduced atlases.

- [Source, model credits and license](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Lantern/README.md)
- [Original Lantern.glb](https://github.com/KhronosGroup/glTF-Sample-Assets/raw/e124e8d8d7330a5372bc2b4d00d39a4a9d7997ea/Models/Lantern/glTF-Binary/Lantern.glb)
- [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

Source SHA-256 `a79458c4b02d695187a952f23a63b8bf278e7bc3d316a3c2a314f2d6974181f1`. Rebuild with `python tools/mgl/assets/s08/convert_lantern.py Lantern.glb tools/mgl/assets/s08`.

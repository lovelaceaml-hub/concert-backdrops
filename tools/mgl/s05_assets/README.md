# Song 5 cast

Flora and Rowan are original combinations of the MakeHuman community's CC0 human mesh, phenotype targets, game-engine weights, skin, eyes, clothing and hair. Their performance direction and animation live in [s05_people.py](../s05_people.py) and [s05_plan.py](../plans/s05_plan.py).

- [MPFB source at d9648f3](https://github.com/makehumancommunity/mpfb2/tree/d9648f3257a0b9712281d466245f30d656250154)
- [MPFB data asset license](https://github.com/makehumancommunity/mpfb2/blob/d9648f3257a0b9712281d466245f30d656250154/LICENSE.ASSETS.md)
- [MakeHuman CC0 system asset pack](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

The render bundles contain the skinned meshes, joint transforms and compact maps. Blender and MPFB are only needed to rebuild them. Put the MPFB clone in a scratch directory as `mpfb2/` and unpack the system CC0 asset pack there as `pack/`. Run `blender -b --offline-mode --python build_cast.py -- SCRATCH_DIRECTORY SCRATCH_DIRECTORY/cast`, then `python pack_cast.py SCRATCH_DIRECTORY OUTPUT_DIRECTORY` using NumPy and Pillow. The production renderer loads the bundles directly.

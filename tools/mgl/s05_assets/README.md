# Song 5 cast

Flora and Rowan are original combinations of the MakeHuman community's CC0 human mesh, phenotype targets, game-engine weights, skin, eyes, clothing and hair. Their performance direction and animation live in [s05_people.py](../s05_people.py) and [s05_plan.py](../plans/s05_plan.py).

- [MPFB source at d9648f3](https://github.com/makehumancommunity/mpfb2/tree/d9648f3257a0b9712281d466245f30d656250154)
- [MPFB data asset license](https://github.com/makehumancommunity/mpfb2/blob/d9648f3257a0b9712281d466245f30d656250154/LICENSE.ASSETS.md)
- [MakeHuman CC0 system asset pack](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

The render bundles contain the skinned meshes, joint transforms and compact maps. Blender and MPFB are only needed to rebuild them. Put the MPFB clone in a scratch directory as `mpfb2/` and unpack the system CC0 asset pack there as `pack/`. Run `blender -b --offline-mode --python build_cast.py -- SCRATCH_DIRECTORY SCRATCH_DIRECTORY/cast`, then `python pack_cast.py SCRATCH_DIRECTORY OUTPUT_DIRECTORY` using NumPy and Pillow. The production renderer loads the bundles directly.

## Cinematic UHD performance and artwork

Flora raises an open palm in Greeting and waits for Rowan to answer. For Encouragement she gathers both hands at her chest and opens them toward him. In Consideration a single daisy passes from one grip to the other. For Compliment she applauds, and he acknowledges her with a hand at his chest. These animations are evaluated on the existing 53-joint CC0 rigs at the absolute concert time. The fitted gold embroidery uses each performer's bind coordinates so it bends with the clothes. The strand of light between them follows their animated grips.

The fruit trees, blossom geometry, painted petal colour, star field, cloud lighting, embroidery and lettering ornaments are original procedural artwork for this scene. The score is the previously supplied Song 5 concert recording and is held in the project's private Drive. The Cormorant Garamond and Jost faces are distributed under the SIL Open Font License through the repository's Fontsource packages. The final emblem uses the project's existing campaign artwork.

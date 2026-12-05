# Song 5 cast

Flora and Rowan are original combinations of the MakeHuman community's CC0 human mesh, phenotype targets, game-engine weights, skin, eyes, clothing and hair. Their performance direction and animation live in [s05_people.py](../s05_people.py) and [s05_plan.py](../plans/s05_plan.py).

- [MPFB source at d9648f3](https://github.com/makehumancommunity/mpfb2/tree/d9648f3257a0b9712281d466245f30d656250154)
- [MPFB data asset license](https://github.com/makehumancommunity/mpfb2/blob/d9648f3257a0b9712281d466245f30d656250154/LICENSE.ASSETS.md)
- [MakeHuman CC0 system asset pack](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)

The render bundles contain the skinned meshes, joint transforms and compact maps. Blender and MPFB are only needed to rebuild them. Put the MPFB clone in a scratch directory as `mpfb2/` and unpack the system CC0 asset pack there as `pack/`. Run `blender -b --offline-mode --python build_cast.py -- SCRATCH_DIRECTORY SCRATCH_DIRECTORY/cast`, then `python pack_cast.py SCRATCH_DIRECTORY OUTPUT_DIRECTORY` using NumPy and Pillow. The production renderer loads the bundles directly.

## Cinematic UHD performance and artwork

Flora raises an open palm in Greeting and waits for Rowan to answer. For Encouragement she gathers both hands at her chest and opens them toward him. In Consideration a single daisy passes from one grip to the other. For Compliment she applauds, and he acknowledges her with a hand at his chest. These animations are evaluated on the existing 53-joint CC0 rigs at the absolute concert time. The meadow plate is sampled through the performers. Gold and ivory rim light is broken into small stars on their faces, palms and hems. Each star carries its parent mesh’s original joint weights, so the constellation bends around the face and fingers during a gesture. A second strand of light between the two performers follows their animated grips.

The fruit trees, blossom geometry, painted petal colour, star field, cloud lighting, embroidery and lettering ornaments are original procedural artwork for this scene. The score is the previously supplied Song 5 concert recording and is held in the project's private Drive. The Cormorant Garamond and Jost faces are distributed under the SIL Open Font License through the repository's Fontsource packages. The final emblem uses the project's existing campaign artwork.

The [effects and campaign study](../../../project-docs/research/EFFECTS-AND-CAMPAIGN-REPORT.md) guides the finished cut. A measured dolly settles above the performers while they speak, then opens back onto the field (C1 and C2). Remotion projects each inscription from the scene’s horizon pin. A fine outline draws around the small expression name. The cream italic saying turns toward the lens and a short band of coral follows Greeting’s writing (W1, W4 and W5). The label and saying then clear. The gesture has 0.95 to 1.19 seconds alone before the meaning rises into its own picture, word by word (W2 and W3). The complete reading holds span 245 to 270 native frames; each example has its own cue and at most two lines (W6). The final ascent has over five seconds without any expression text. The double-heart emblem retains its centre through the transition to the end card (C5).

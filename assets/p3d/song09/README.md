# Earth textures for the Song 9 stills

The Earth surface, elevation and fair-weather cloud maps are from Tom Patterson's Natural Earth III. The source files are the 4096 × 2048 versions from Bjørn Sandvik's WebGL Earth example. [Natural Earth III public domain terms](https://www.shadedrelief.com/natural3/pages/use.html) · [Mapping notes](https://blog.mastermaps.com/2013/09/creating-webgl-earth-with-threejs.html) · [Pinned source files](https://github.com/turban/webgl-earth/tree/7a97cb3f7ed917540d13959ad904e0116a7bffd8/images)

- `2_no_clouds_4k.jpg` supplies surface colour.
- `elev_bump_4k.jpg` supplies terrain relief.
- `fair_clouds_4k.jpg` is the alpha channel of the source `fair_clouds_4k.png`, saved as a grayscale map. It sets cloud opacity and relief on a separate shell.

The Blender scene also uses the project's [Natural Earth land mask](../brand/README.md) to keep the ocean reflective and the blossom colours on land.

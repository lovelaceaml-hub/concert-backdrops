# First Light · Spiral Homecoming

Song 10, *Our Mother Saves the World*. Delivery of December 7, 2026.

[1080p60 master](https://drive.google.com/file/d/1CGgGMq2g8u70mSvjI8NVVf-HQHezr-su/view?usp=drivesdk) · [720p viewing copy](https://drive.google.com/file/d/1JntTXh4I7dtJHocZkTQlfiLEKbUUTe0d/view?usp=drivesdk) · [Editable source archive](https://drive.google.com/file/d/1HvCy59drPzQ35K1e77v-11iwDq0MjgAO/view?usp=drivesdk) · [File checksums](../../project-docs/production-system/evidence/song10-spiral-homecoming-20261207.json)

The master runs 3:47. The first 717 frames are the original *Procession* title sequence. At 0:12 the camera enters the spiral. A 28-frame dissolve leads into the awards at 0:29. The camera reaches the starlight city at 2:31 and follows its river at 2:49. The *Procession* finale starts at 3:10. The closing card and original score come from that cut. *City of Light* supplies the intervening award and performance sequences, including Green Apple Gold, Green World Gold and the UNCCD Executive Secretary’s Award.

## Reopen this cut

Extract the source archive. Place its two source MP4s from `outputs/` in the repository’s `outputs/` directory. The archive also contains the four rendered inserts in `takes/` and a snapshot of the earlier Song 10 production sources in `original-source/`. Keep the parent cuts intact because the timeline uses their stored H.264 frame positions.

On macOS, use FFmpeg and FFprobe with VideoToolbox, plus Python 3. Set `FIRST_LIGHT_WORK` to the absolute path of the extracted `takes` directory. From the repository root, run the following command.

```sh
taskpolicy -b nice -n 19 python3 production/FirstLightHome/deliver_branch_flight.py
```

A restore from this archive reproduced the delivered master byte for byte. The conform validates all 13,620 displayed master frames against the expected timeline, compares the retained pictures to their source cuts, checks the audio and decodes both exports. One 58-frame portion at the start of the closing card was re-encoded to join the original H.264 sequence. The delivered copy measured 0.99893 SSIM against those source frames.

To render a new camera path, point `FIRST_LIGHT_WORK` at a fresh directory. Run `branch_flight.py` before the conform with NumPy, SciPy, Pillow, ModernGL, the project branding dependencies and Xcode command-line tools installed. The renderer builds the native encoder and creates the opening, arrival and river takes. The conform creates the dissolve. Use the archived takes to reconstruct this particular edit.

Use the conform option `--edit-output PATH` for a newly rendered camera path. It verifies the new pictures and music and writes the new edit into that directory. Running the conform without this option verifies the historical master checksum. For a new render, restore private award plates from the editable archive under `original-source/production/FirstLightHome/award_materials/`.

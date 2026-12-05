import {readFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {bundle} from "@remotion/bundler";
import {renderStill, selectComposition} from "@remotion/renderer";
import {browserPath} from "../../../apps/browser-path.mjs";

const atlas = path.resolve(process.argv[2]);
const inputProps = JSON.parse(await readFile(path.join(atlas, "atlas.json"), "utf8"));
const entryPoint = fileURLToPath(new URL("./UhdInk.tsx", import.meta.url));
const serveUrl = await bundle({entryPoint, publicDir: atlas});
const browserExecutable = browserPath();
const settings = {serveUrl, inputProps, browserExecutable, chromiumOptions: {gl: "swiftshader"}};
const composition = await selectComposition({...settings, id: "UhdInk"});
for (const [frame] of inputProps.pages.entries()) {
  await renderStill({...settings, composition, frame, imageFormat: "png", output: path.join(atlas, "page-" + frame + ".png")});
}

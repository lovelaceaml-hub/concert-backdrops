import { readFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import {
  selectComposition,
  renderMedia,
  renderStill,
} from "@remotion/renderer";
import { browserPath } from "../browser-path.mjs";

const app = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const flag = (name, fallback) =>
  args.includes(name) ? args[args.indexOf(name) + 1] : fallback;
const directory = path.resolve(
  flag("--assets", "work/moderngl/s05/remotion/assets"),
);
const output = path.resolve(
  flag("--output", "work/moderngl/s05/remotion/composite.mp4"),
);
const fps = Number(flag("--fps", "24"));
const width = Number(flag("--width", "768"));
const height = Number(flag("--height", "432"));
const seconds = Number(flag("--seconds", "168"));
const offset = Number(flag("--offset", "0"));
const still = flag("--still", null);
const type = JSON.parse(
  await readFile(path.join(directory, "type.json"), "utf8"),
);
if (
  type.fps !== fps ||
  offset + Math.round(seconds * fps) > type.frames.length
) {
  throw new Error(
    "Generate type.json at the plate's frame rate and select a range inside the film.",
  );
}
const inputProps = {
  width,
  height,
  fps,
  seconds,
  offset,
  plate: "plate.mp4",
  type,
};
const browserExecutable = browserPath();
const chromiumOptions = { gl: "swiftshader" };
const serveUrl = await bundle({
  entryPoint: path.join(app, "src/Song05.tsx"),
  publicDir: directory,
});
const composition = await selectComposition({
  serveUrl,
  id: "Song05Remotion",
  inputProps,
  browserExecutable,
  chromiumOptions,
});
await mkdir(path.dirname(output), { recursive: true });
const common = {
  serveUrl,
  composition,
  inputProps,
  browserExecutable,
  chromiumOptions,
  logLevel: "warn",
};
let last = -1;
if (still !== null) {
  await renderStill({
    ...common,
    output,
    frame: Number(still),
    imageFormat: "png",
  });
} else {
  await renderMedia({
    ...common,
    outputLocation: output,
    imageFormat: "jpeg",
    jpegQuality: 95,
    muted: true,
    concurrency: Number(flag("--concurrency", "2")),
    onProgress: ({ progress }) => {
      const n = Math.floor(progress * 100);
      if (n % 10 === 0 && n !== last) {
        console.log(n + "%");
        last = n;
      }
    },
    codec: "h264",
    pixelFormat: "yuv420p",
    colorSpace: "bt709",
    crf: 16,
  });
}

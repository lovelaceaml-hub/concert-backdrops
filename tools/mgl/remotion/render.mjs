import {execFileSync} from 'node:child_process';
import {copyFileSync, cpSync, existsSync, linkSync, mkdirSync, mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const [plate, output, reviewFile, frameArg, offsetArg] = process.argv.slice(2);
if (!plate || !output) {
  throw new Error('Usage: npm run render -- CLEAN_PLATE.mp4 OUTPUT.mp4 [REVIEW.json|-] [FRAME|FIRST:END|-] [PLATE_OFFSET_IN_FRAMES]');
}

const dir = dirname(fileURLToPath(import.meta.url));
const root = resolve(dir, '../../..');
const logoCommand = 'from p3d.brand import logo_rgba; from PIL import Image; import sys; Image.fromarray(logo_rgba(height=832)).save(sys.argv[1])';
const preferredPython = join(root, '.tools', 'mgl-venv', 'bin', 'python');
const python = process.env.MGL_PYTHON ?? (existsSync(preferredPython) ? preferredPython : 'python3');
const metadata = JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0',
  '-show_entries', 'stream=width,height,r_frame_rate,nb_frames', '-of', 'json', plate])).streams[0];
const [rate, base] = metadata.r_frame_rate.split('/').map(Number);
const fps = rate / base;
const frames = Number(metadata.nb_frames);
const proof = reviewFile && reviewFile !== '-' ? JSON.parse(readFileSync(reviewFile, 'utf8')) : null;
const review = proof?.review ?? proof;
const plateOffset = offsetArg == null ? null : Number(offsetArg);
const targetFrames = Math.round(fps * (review ? review.starts.length * review.duration : 224));
const validPart = !review && Number.isInteger(plateOffset) && plateOffset >= 0 &&
  plateOffset + frames <= targetFrames;
if (!Number.isInteger(fps) || !Number.isInteger(frames) ||
    (plateOffset === null ? frames !== targetFrames : !validPart)) {
  throw new Error('The clean plate must match the Song 8 runtime or the supplied review edit exactly.');
}

const stage = mkdtempSync(join(tmpdir(), 's08-remotion-'));
const assets = join(stage, 'assets');
try {
  mkdirSync(assets);
  try {
    linkSync(resolve(plate), join(assets, 'plate.mp4'));
  } catch (error) {
    if (error.code !== 'EXDEV') throw error;
    copyFileSync(resolve(plate), join(assets, 'plate.mp4'));
  }
  cpSync(resolve(dir, '../type'), join(assets, 'type'), {recursive: true});
  execFileSync(python, ['-c', logoCommand, join(assets, 'emblem.png')], {
    env: {...process.env, PYTHONPATH: join(root, 'engine')},
  });
  const serveUrl = await bundle({entryPoint: join(dir, 'film.jsx'), publicDir: assets, outDir: join(stage, 'bundle')});
  const inputProps = {plate: 'plate.mp4', width: metadata.width, height: metadata.height, fps, frames, review, plateOffset: plateOffset ?? 0};
  const browserExecutable = process.env.S08_BROWSER || [
    '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].find(existsSync);
  const composition = await selectComposition({id: 'Song8', serveUrl, inputProps, browserExecutable, logLevel: 'warn'});
  if (frameArg !== undefined && frameArg !== '-' && !frameArg.includes(':')) {
    await renderStill({composition, serveUrl, inputProps, browserExecutable, frame: Number(frameArg), output: resolve(output)});
  } else {
    const span = frameArg && frameArg !== '-' ? frameArg.split(':').map(Number) : null;
    if (span && (span.length !== 2 || span[0] < 0 || span[0] >= span[1] || span[1] > frames ||
                span.some((value) => !Number.isInteger(value)))) {
      throw new Error('Frame ranges must be valid half-open intervals.');
    }
    const count = span ? span[1] - span[0] : frames;
    await renderMedia({composition, serveUrl, inputProps, browserExecutable, codec: 'h264', pixelFormat: 'yuv420p',
      muted: true, crf: 16, colorSpace: 'bt709', jpegQuality: 98, concurrency: Number(process.env.S08_RENDER_THREADS ?? 4), outputLocation: resolve(output),
      frameRange: span ? [span[0], span[1] - 1] : undefined,
      onProgress: ({renderedFrames}) => {
        if (renderedFrames > 0 && (renderedFrames % 120 === 0 || renderedFrames === count)) {
          console.log(`Rendered ${renderedFrames}/${count}`);
        }
      },
    });
  }
} finally {
  rmSync(stage, {recursive: true, force: true});
}

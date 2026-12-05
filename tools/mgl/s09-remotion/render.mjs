import {readFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, selectComposition, renderFrames, renderStill} from '@remotion/renderer';

const spec = JSON.parse(await readFile(process.argv[2], 'utf8'));
const browserExecutable = process.env.REMOTION_BROWSER_EXECUTABLE ||
  ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome', '/usr/bin/chromium'].find(existsSync);
const options = browserExecutable ? {browserExecutable} : {};
const url = await bundle({
  entryPoint: fileURLToPath(new URL('./Film.jsx',import.meta.url)),
  publicDir: spec.public,
  outDir: join(dirname(process.argv[2]), 'bundle'),
  enableCaching: false,
});
// Each still uses a fresh browser so a sheet cannot reuse connections from an earlier plate.
for (const {output,props} of spec.jobs) {
  const browser = await openBrowser('chrome', options);
  try {
    const composition = await selectComposition({serveUrl:url,id:'Song9',
      inputProps:props,puppeteerInstance:browser});
    if (spec.stills) {
      await renderStill({composition,serveUrl:url,inputProps:props,output,
        frame:0,imageFormat:'png',puppeteerInstance:browser});
    } else {
      await renderFrames({composition,serveUrl:url,inputProps:props,outputDir:output,
        imageFormat:'png',concurrency:props.width>=3840?1:2,puppeteerInstance:browser,
        onFrameUpdate:() => {},logLevel:'warn'});
    }
  } finally {
    await browser.close({silent:true});
  }
}

import {readFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, selectComposition, renderMedia, renderStill} from '@remotion/renderer';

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
      await renderMedia({composition,serveUrl:url,inputProps:props,outputLocation:output,
        codec:'h264',crf:15,pixelFormat:'yuv420p',muted:true,colorSpace:'bt709',
        imageFormat:'png',concurrency:2,disableSharedMemoryCapture:true,
        puppeteerInstance:browser,logLevel:'warn'});
    }
  } finally {
    await browser.close({silent:true});
  }
}

import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser,selectComposition,renderStill} from '@remotion/renderer';

const job=JSON.parse(await readFile(process.argv[2],'utf8'));
const options=process.env.REMOTION_BROWSER_EXECUTABLE?
  {browserExecutable:process.env.REMOTION_BROWSER_EXECUTABLE}:{};
const serveUrl=await bundle({entryPoint:fileURLToPath(new URL('./Film.jsx',import.meta.url)),
  publicDir:job.public,outDir:join(dirname(process.argv[2]),'bundle'),enableCaching:false});
const browser=await openBrowser('chrome',options);
try {
  for (const [id, items] of [['Song3Folio',job.pages],['Song3Title',job.titles]]) {
    if (!items.length) continue;
    const composition=await selectComposition({serveUrl,id,puppeteerInstance:browser});
    for(const {output,inputProps} of items)
      await renderStill({composition,serveUrl,output,inputProps,frame:0,imageFormat:'png',puppeteerInstance:browser});
  }
} finally {await browser.close({silent:true});}

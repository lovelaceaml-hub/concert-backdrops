import React, {useEffect, useRef} from "react";
import {cancelRender, Composition, registerRoot, staticFile, useCurrentFrame, useDelayRender} from "remotion";

type Glyph = {
  originX: number; originY: number; ascent: number;
  height: number; width: number; y: number; x: number;
  key: [file: string, size: number, anchor: string, text: string];
};
type Props = {width: number; height: number; pages: Glyph[][]};

const InkPage: React.FC<Props> = ({width, height, pages}) => {
  const frame = useCurrentFrame();
  const {delayRender, continueRender} = useDelayRender();
  const handle = useRef<number | null>(null);
  if (handle.current === null) handle.current = delayRender("Preparing exact film fonts");
  const canvas = useRef<HTMLCanvasElement>(null);
  const fonts = useRef(new Map<string, Promise<FontFace>>());
  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx) return;
    const page = pages[frame] || [];
    const names = [...new Set(page.map((glyph) => glyph.key[0]))];
    const loading = names.map((file) => {
      let existing = fonts.current.get(file);
      if (!existing) {
        const face = new FontFace(file, "url(" + staticFile("fonts/" + file) + ")");
        existing = face.load().then((loaded) => {
          document.fonts.add(loaded);
          return loaded;
        });
        fonts.current.set(file, existing);
      }
      return existing;
    });
    const pending = handle.current;
    let alive = true;
    Promise.all(loading).then(() => {
      if (!alive) return;
      ctx.fillStyle = "black";
      ctx.fillRect(0, 0, width, height);
      ctx.fillStyle = "white";
      ctx.textBaseline = "alphabetic";
      for (const glyph of page) {
        const [file, size, anchor, text] = glyph.key;
        ctx.font = size + 'px "' + file + '"';
        const baseline = anchor === "lt" ? ctx.measureText(text).actualBoundingBoxAscent : glyph.ascent;
        ctx.save();
        ctx.beginPath();
        ctx.rect(glyph.x, glyph.y, glyph.width, glyph.height);
        ctx.clip();
        ctx.fillText(text, glyph.x - glyph.originX, glyph.y - glyph.originY + baseline);
        ctx.restore();
      }
      if (pending !== null) continueRender(pending);
    }).catch(cancelRender);
    return () => {alive = false;};
  }, [frame, pages, width, height, cancelRender, continueRender]);
  return <canvas ref={canvas} width={width} height={height}/>;
};

registerRoot(() => (
  <Composition id="UhdInk" component={InkPage} fps={60} durationInFrames={1}
    width={4096} height={3072}
    defaultProps={{width: 4096, height: 3072, pages: [[]]}}
    calculateMetadata={({props}) => ({durationInFrames: props.pages.length, width: props.width, height: props.height})}/>
));

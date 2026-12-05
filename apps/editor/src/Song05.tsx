import React, { useEffect, useLayoutEffect, useRef } from "react";
import {
  AbsoluteFill,
  Composition,
  OffthreadVideo,
  cancelRender,
  registerRoot,
  staticFile,
  useCurrentFrame,
  useDelayRender,
  useVideoConfig,
} from "remotion";
import "@fontsource/cormorant-garamond/500.css";
import "@fontsource/cormorant-garamond/500-italic.css";
import "@fontsource/cormorant-garamond/600.css";
import "@fontsource/cormorant-garamond/600-italic.css";
import "@fontsource/jost/400.css";
import "@fontsource/jost/500.css";

type Timing = { t: number; takes: number; style: string; step?: number };
type Row = {
  x: number;
  y: number;
  text?: string;
  picture?: string;
  rule?: number;
  height?: number;
  thick?: number;
  font?: string;
  size?: number;
  track?: number;
  colour?: string;
};
type Layout = { enter: Timing; exit: Timing; rows: Row[] };
type Part = {
  kind: string;
  start: number;
  arrive: number;
  fade: number;
  leave: number;
  lines: string[];
  font: string;
  size: number;
  tracking: number;
  y: number;
  style: string;
};
type Cue = {
  name: string;
  at: [number, number];
  colour: number;
  start: number;
  end: number;
  closing?: boolean;
  parts: Part[];
};
type Accent = [string, number, number, number, number];
type Mark = [number, number, number, number];
export type Song05Props = {
  width: number;
  height: number;
  fps: number;
  seconds: number;
  offset?: number;
  plate?: string;
  type: {
    layouts: Record<string, Layout>;
    expressions: Cue[];
    passages: Cue[];
    frames: [Accent[], Mark | null, number, [number, number] | null][];
  };
};

const site = [
  "#ff4b5a",
  "#ffaf4c",
  "#ffcd01",
  "#28bb4a",
  "#3db4ff",
  "#637aff",
  "#a768ff",
  "#ff56aa",
  "#304d9b",
];
const inks: Record<string, string> = {
  cream: "#fff0d9",
  white: "#fff9ec",
  gold: "#f6cf81",
  ink: "#1f2b4a",
};
const clamp = (p: number) => Math.min(1, Math.max(0, p));
const ease = (p: number) => {
  const q = clamp(p);
  return q * q * (3 - 2 * q);
};
const fade = (t: number, start: number, duration: number) =>
  ease((t - start) / duration);
const font = (family: string, size: number) => {
  if (family.startsWith("serif"))
    return `${family.includes("italic") ? "italic" : "normal"} ${family.includes("bold") ? 600 : 500} ${size}px "Cormorant Garamond"`;
  return `normal ${family === "sans-medium" ? 500 : 400} ${size}px Jost`;
};
const applyFont = (
  c: CanvasRenderingContext2D,
  face: string,
  size: number,
  tracking = 0,
) => {
  c.font = font(face, size);
  c.letterSpacing = `${tracking * size}px`;
  c.textBaseline = "alphabetic";
};

function optical(
  c: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
) {
  const b = c.measureText(text);
  return [
    x + (b.actualBoundingBoxLeft - b.actualBoundingBoxRight) / 2,
    y + (b.actualBoundingBoxAscent - b.actualBoundingBoxDescent) / 2,
  ] as const;
}

function textRow(
  c: CanvasRenderingContext2D,
  row: Row,
  image: HTMLImageElement,
  opacity: number,
  write = 1,
  shadow = true,
) {
  if (opacity <= 0) return;
  c.save();
  c.globalAlpha = opacity;
  if (row.picture) {
    const h = row.height ?? 100,
      w = (h * image.width) / image.height;
    c.beginPath();
    c.rect(row.x - w / 2, row.y - h / 2, w * write, h);
    c.clip();
    c.drawImage(image, row.x - w / 2, row.y - h / 2, w, h);
  } else if (row.rule) {
    c.fillStyle = inks[row.colour ?? "gold"];
    c.fillRect(
      row.x - (row.rule * write) / 2,
      row.y,
      row.rule * write,
      row.thick ?? 1.6,
    );
  } else if (row.text) {
    applyFont(c, row.font ?? "serif", row.size ?? 65, row.track);
    const [x, y] = optical(c, row.text, row.x, row.y);
    const b = c.measureText(row.text);
    const edge =
      x -
      b.actualBoundingBoxLeft +
      (b.actualBoundingBoxLeft + b.actualBoundingBoxRight + 4) * write;
    c.beginPath();
    c.rect(
      x - b.actualBoundingBoxLeft - 18,
      y - b.actualBoundingBoxAscent - 26,
      Math.max(0, edge - x + b.actualBoundingBoxLeft + 19),
      b.actualBoundingBoxAscent + b.actualBoundingBoxDescent + 52,
    );
    c.clip();
    if (shadow) {
      c.shadowColor = "rgba(7,15,28,.65)";
      c.shadowBlur = 12;
      c.shadowOffsetY = 3;
    }
    c.fillStyle = inks[row.colour ?? "cream"];
    c.fillText(row.text, x, y);
  }
  c.restore();
}

type Spark = [number, number];
function grains(
  c: CanvasRenderingContext2D,
  dust: Spark[],
  p: number,
  away = false,
  spread = 200,
) {
  if (p <= 0 || p >= 1) return;
  c.save();
  dust.forEach(([x, y], i) => {
    const grain = (Math.sin(i * 127.1) * 43758.5453) % 1;
    const phase = Math.abs(grain);
    const ang = i * 2.399963;
    const bloom = away ? ease(p) : 1 - ease(p);
    const radius = spread * bloom * (0.25 + phase);
    c.globalAlpha =
      (away ? 1 - p : Math.sin(Math.PI * p)) * (0.18 + 0.58 * phase);
    c.fillStyle = i % 3 === 0 ? "#ffe3ac" : "#fff3d7";
    const sz = 0.7 + phase * 2.1;
    c.fillRect(
      x + Math.cos(ang) * radius,
      y + Math.sin(ang) * radius * 0.51 - bloom * 29,
      sz,
      sz,
    );
  });
  c.restore();
}

function dustPoints(c: CanvasRenderingContext2D, row: Row) {
  const cols = row.text ?? "";
  applyFont(c, row.font ?? "serif", row.size ?? 80, row.track);
  const [x, y] = optical(c, cols, row.x, row.y);
  const mask = document.createElement("canvas");
  mask.width = 1920;
  mask.height = 1080;
  const probe = mask.getContext("2d", { willReadFrequently: true })!;
  applyFont(probe, row.font ?? "serif", row.size ?? 80, row.track);
  probe.fillText(cols, x, y);
  const pixels = probe.getImageData(0, 0, 1920, 1080).data;
  const points: Spark[] = [];
  for (
    let iy = Math.max(0, Math.floor(y - 130));
    iy < Math.min(1080, y + 40);
    iy += 3
  ) {
    for (
      let ix = Math.max(0, Math.floor(x - 8));
      ix < Math.min(1920, x + probe.measureText(cols).width + 8);
      ix += 4
    ) {
      if (pixels[(iy * 1920 + ix) * 4 + 3] > 140) points.push([ix, iy]);
    }
  }
  return points;
}

function bookend(
  c: CanvasRenderingContext2D,
  id: string,
  layout: Layout,
  t: number,
  image: HTMLImageElement,
  dust: Spark[],
) {
  const { enter, exit, rows } = layout;
  if (t < enter.t || t > exit.t + exit.takes) return;
  const p = clamp((t - enter.t) / enter.takes),
    q = clamp((t - exit.t) / exit.takes);
  if (id === "title") {
    grains(c, dust, p);
    grains(c, dust, q, true);
  }
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    const step = enter.step ?? 0.35;
    const per = 1 / (1 + (rows.length - 1) * step);
    const progress = clamp(p / per - i * step);
    const alpha =
      enter.style === "gather"
        ? fade(p, 0.66, 0.34)
        : enter.style === "rise"
          ? fade(p, Math.min(0.45, i * 0.1), 0.55)
          : 1;
    const leave =
      exit.style === "to"
        ? fade(q, 0, 0.76)
        : exit.style === "leave"
          ? fade(q, 0, 0.25)
          : ease(q);
    const lift = enter.style === "rise" ? 24 * (1 - alpha) : 0;
    textRow(
      c,
      { ...row, y: row.y + lift },
      image,
      alpha * (1 - leave),
      enter.style === "write" ? ease(progress) : 1,
      id !== "card",
    );
  }
}

function outlineName(
  c: CanvasRenderingContext2D, text: string, x: number, y: number,
  hue: string, growth: number, opacity: number,
) {
  c.save();
  c.globalAlpha = opacity;
  const width = c.measureText(text).width + 68;
  const h = 51, bevel = 11;
  c.translate(x, y);
  c.beginPath();
  c.rect(-width / 2 - 2, -h / 2 - 2, (width + 4) * growth, h + 4);
  c.clip();
  c.beginPath();
  c.moveTo(-width/2 + bevel, -h/2);
  c.lineTo(width/2 - bevel, -h/2);
  c.lineTo(width/2, -h/2 + bevel);
  c.lineTo(width/2, h/2 - bevel);
  c.lineTo(width/2 - bevel, h/2);
  c.lineTo(-width/2 + bevel, h/2);
  c.lineTo(-width/2, h/2 - bevel);
  c.lineTo(-width/2, -h/2 + bevel);
  c.closePath();
  const gold = c.createLinearGradient(-width/2,0,width/2,0);
  gold.addColorStop(0, hue);
  gold.addColorStop(.5, "#fff0cd");
  gold.addColorStop(1,hue);
  c.lineWidth=1.35;
  c.strokeStyle=gold;
  c.stroke();
  c.fillStyle="#ffe6bc";
  const [tx,ty]=optical(c,text,0,0);
  c.shadowColor="rgba(10,16,35,.82)";
  c.shadowBlur=5;
  c.fillText(text,tx,ty);
  c.restore();
}

function readCue(
  c: CanvasRenderingContext2D, cue: Cue, t: number, pin: [number,number] | null,
) {
  const [x,y]=pin ?? cue.at;
  for (const part of cue.parts) {
    const phase=clamp((t-part.start)/part.arrive);
    const leave=fade(t,part.fade,part.leave);
    if (phase<=0 || leave>=1) continue;
    c.save();
    if (part.kind==="name") {
      applyFont(c,part.font,part.size,part.tracking);
      outlineName(c,part.lines[0],x,y+part.y,site[cue.colour],ease(phase),1-leave);
      c.restore();
      continue;
    }
    const saying=part.kind==="phrase";
    // One plane of type has a solid cream face. Over the first second its
    // foreshortened face turns toward the lens and the last word settles.
    applyFont(c,part.font,part.size,part.tracking);
    const width=Math.max(...part.lines.map(line=>c.measureText(line).width));
    const size=part.size*Math.min(1,(saying?1635:1450)/Math.max(1,width));
    applyFont(c,part.font,size,part.tracking);
    const arrival=ease(phase);
    c.translate(x,y+part.y);
    c.scale(1-.047*(1-arrival),1-.085*(1-arrival));
    const words=part.lines.reduce((n,line)=>n+line.split(" ").length,0);
    let i=0;
    for (const [k,line] of part.lines.entries()) {
      const middle=(k-(part.lines.length-1)/2)*size*1.17;
      const [left,axis]=optical(c,line,0,middle);
      let prefix="";
      for (const word of line.split(" ")) {
        const lag=(saying?.34:.47)*i/Math.max(1,words-1);
        const unveil=ease(clamp((phase-lag)/(1-lag)));
        const px=left+c.measureText(prefix).width;
        prefix+=word+" ";
        i++;
        if (unveil===0) continue;
        c.save();
        c.globalAlpha=unveil*(1-leave);
        const yy=axis+(1-unveil)*(saying?24:34)-7*leave;
        c.shadowColor="rgba(10,16,36,.84)";
        c.shadowBlur=saying?9:7;
        c.shadowOffsetY=2.4;
        const ink=c.createLinearGradient(0,yy-size*.72,0,yy+size*.16);
        ink.addColorStop(0,"#fff7e3"); ink.addColorStop(.72,"#ffebca");
        ink.addColorStop(1,saying?"#ebcda2":"#ede0cc");
        c.fillStyle=ink;
        c.lineJoin="round";
        c.lineWidth=1.45;
        c.strokeStyle="rgba(22,22,36,.72)";
        c.strokeText(word,px,yy+.7);
        c.fillText(word,px,yy);
        if (saying && cue.name==="Greeting" && phase<1) {
          const edge=left+c.measureText(line).width*phase;
          const light=c.createLinearGradient(edge-64,0,edge+22,0);
          light.addColorStop(0,"transparent"); light.addColorStop(.67,site[cue.colour]); light.addColorStop(1,"transparent");
          c.shadowBlur=0; c.shadowOffsetY=0;
          c.fillStyle=light; c.globalAlpha*=Math.sin(Math.PI*phase)*.75;
          c.fillText(word,px,yy);
        }
        c.restore();
      }
    }
    c.restore();
  }
}

const Song05: React.FC<Song05Props> = (props) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const canvas = useRef<HTMLCanvasElement>(null);
  const mark = useRef<HTMLImageElement | null>(null);
  const points = useRef<Spark[]>([]);
  const { delayRender, continueRender } = useDelayRender();
  const handle = useRef<number | null>(null);
  if (Object.keys(props.type.layouts).length && handle.current === null)
    handle.current = delayRender("Load Song 5 type and official mark");
  useEffect(() => {
    const title = props.type.layouts.title;
    if (!title) return;
    const img = new Image();
    img.src = staticFile("mark.png");
    Promise.all([
      img.decode(),
      ...[
        '600 100px "Cormorant Garamond"',
        'italic 600 89px "Cormorant Garamond"',
        '500 60px "Cormorant Garamond"',
        'italic 500 74px "Cormorant Garamond"',
        "500 60px Jost",
        "400 35px Jost",
      ].map((f) => document.fonts.load(f)),
    ])
      .then(() => {
        mark.current = img;
        const c = canvas.current?.getContext("2d");
        if (c) points.current = dustPoints(c, title.rows[0]);
        paint();
        if (handle.current !== null) continueRender(handle.current);
      })
      .catch((error) => cancelRender(error));
    // Assets are fixed for this composition.
  }, []);
  function paint() {
    const c = canvas.current?.getContext("2d");
    if (!c || !mark.current) return;
    c.setTransform(width / 1920, 0, 0, height / 1080, 0, 0);
    c.clearRect(0, 0, 1920, 1080);
    const i = frame + (props.offset ?? 0),
      t = i / fps;
    const [accents, closing, , pin] = props.type.frames[i] ?? [[], null, 0.5, null];
    if (closing) {
      const [x, y, h, alpha] = closing;
      textRow(c, { x, y, height: h, picture: "emblem" }, mark.current, alpha);
    }
    for (const [word, x, y, alpha, r] of accents) {
      textRow(
        c,
        {
          x,
          y,
          text: word,
          font: "serif-italic",
          size: Math.min(57, r * 0.59),
        },
        mark.current,
        alpha,
      );
    }
    for (const [id, spec] of Object.entries(props.type.layouts))
      bookend(c, id, spec, t, mark.current, points.current);
    const cue = [...props.type.expressions, ...props.type.passages].find(
      (q) => q.start <= t && t < q.end,
    );
    if (cue) readCue(c, cue, t, pin);
  }
  useLayoutEffect(paint, [frame, width, height]);
  return (
    <AbsoluteFill>
      {props.plate ? (
        <OffthreadVideo
          src={staticFile(props.plate)}
          muted
          style={{ width: "100%", height: "100%" }}
        />
      ) : null}
      <canvas
        ref={canvas}
        width={width}
        height={height}
        style={{ position: "absolute", inset: 0 }}
      />
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition
    id="Song05Remotion"
    component={Song05}
    durationInFrames={4032}
    fps={24}
    width={768}
    height={432}
    defaultProps={{
      width: 768,
      height: 432,
      fps: 24,
      seconds: 168,
      type: { layouts: {}, expressions: [], passages: [], frames: [] },
    }}
    calculateMetadata={({ props }) => ({
      width: props.width,
      height: props.height,
      fps: props.fps,
      durationInFrames: Math.round(props.seconds * props.fps),
    })}
  />
));

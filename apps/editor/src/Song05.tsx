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
  at?: [number, number];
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
type Plane = [number, number, number, number];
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
    frames: [Accent[], Mark | null, number, Record<string, Plane>?][];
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

function expressionInk(
  c: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  face: CanvasGradient,
  hue: string,
  isName: boolean,
) {
  c.lineJoin = "round";
  c.strokeStyle = "rgba(16,22,37,.70)";
  c.lineWidth = isName ? 1.8 : 2.7;
  c.strokeText(text, x, y + 1.7);
  c.fillStyle = face;
  c.fillText(text, x, y);
  if (isName) {
    c.strokeStyle = hue + "81";
    c.lineWidth = 0.75;
    c.strokeText(text, x, y + 0.4);
  }
}

// A single stem on each side of the name takes the colour of the answering
// bloom. Its glint moves out into the meadow while the actual letters stay still.
function nameSprigs(
  c: CanvasRenderingContext2D, x: number, y: number, width: number,
  hue: string, phase: number, opacity: number,
) {
  const growth = ease(phase);
  if (growth <= 0 || opacity <= 0) return;
  for (const side of [-1, 1]) {
    c.save();
    c.translate(x + side * (width / 2 + 15), y);
    c.scale(side, 1);
    c.globalAlpha = opacity * growth;
    const metal = c.createLinearGradient(0, 0, 54, 0);
    metal.addColorStop(0, "#fff0c3");
    metal.addColorStop(0.57, hue);
    metal.addColorStop(1, "#d9a66c");
    c.strokeStyle = metal;
    c.lineWidth = 1.7;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(0, 0);
    for (let index = 1; index <= 18; index++) {
      const u = growth * index / 18;
      c.lineTo(54 * u, -7 * Math.sin(u * Math.PI) + 2 * u);
    }
    c.stroke();
    for (const u of [0.34, 0.60, 0.82]) {
      const open = ease((growth - u) * 4);
      if (open === 0) continue;
      const px = u * 54, py = -7 * Math.sin(u * Math.PI) + 2 * u;
      const arch = u === 0.60 ? 1 : -1;
      c.beginPath();
      c.moveTo(px, py);
      c.bezierCurveTo(px + 4, py - arch, px + 8, py + arch * 7 * open, px + 12, py + arch * 8 * open);
      c.bezierCurveTo(px + 5, py + arch * 9 * open, px + 2, py + arch * 2 * open, px, py);
      c.stroke();
    }
    c.restore();
  }
}

function readCue(
  c: CanvasRenderingContext2D,
  cue: Cue,
  t: number,
  warm: number,
  dust: Map<string, Spark[]>,
  reducedResolution: boolean,
  planes: Record<string, Plane>,
) {
  const hue = site[cue.colour];
  const [x0, y0] = cue.at;
  if (cue.closing) {
    // Feather the valley's blue shadow into the space the last line occupies.
    const line = cue.parts[0];
    c.save();
    c.globalAlpha =
      fade(t, line.start, line.arrive) * (1 - fade(t, line.fade, line.leave));
    c.translate(x0, y0);
    c.scale(1, 0.4);
    const shade = c.createRadialGradient(0, 0, 130, 0, 0, 830);
    shade.addColorStop(0, "rgba(17,27,44,.62)");
    shade.addColorStop(0.52, "rgba(17,27,44,.47)");
    shade.addColorStop(1, "rgba(17,27,44,0)");
    c.fillStyle = shade;
    c.fillRect(-830, -830, 1660, 1660);
    c.restore();
  }
  for (const part of cue.parts) {
    const phase = clamp((t - part.start) / part.arrive);
    const exiting = fade(t, part.fade, part.leave);
    if (phase <= 0 || exiting >= 1) continue;
    const [x0, y0] = part.at ?? cue.at;
    c.save();
    const plane = planes[part.kind];
    if (plane) {
      const [x, y, scale, tilt] = plane;
      c.translate(x, y);
      c.transform(scale, tilt, 0, scale, 0, 0);
      c.translate(-x0, -y0);
    }
    const write = part.style === "write";
    const gather = part.style === "gather";
    const dissolve = part.style === "dissolve";
    const prose = part.kind === "passage";
    const isName = part.kind === "name";
    // The smaller preview raster needs a fixed baseline for this italic rise.
    const steady = reducedResolution && part.style === "steady-rise";
    applyFont(c, part.font, part.size, part.tracking);
    if (isName) {
      const title = part.lines[0];
      nameSprigs(c, x0, y0 + part.y, c.measureText(title).width, hue, phase, 1 - exiting);
    }
    let i = 0;
    const count = part.lines.reduce((n, l) => n + l.split(" ").length, 0);
    for (const [k, line] of part.lines.entries()) {
      const yy =
        y0 +
        part.y +
        (k - (part.lines.length - 1) / 2) * part.size * 1.16;
      const [left, baseline] = optical(c, line, x0, yy);
      const y = baseline - 8 * exiting;
      const face = c.createLinearGradient(
        0,
        y - part.size * 0.7,
        0,
        y + part.size * 0.2,
      );
      face.addColorStop(
        0,
        isName && phase < 1 ? "#fff6d6" : isName ? "#fff1d1" : "#fff3dd",
      );
      face.addColorStop(
        1,
        isName
          ? cue.colour === 8
            ? "#9bbaff"
            : hue
          : warm > 0.65
            ? "#e9cfad"
            : "#ead8c2",
      );
      // Keep the same glyph positions throughout a staggered rise, including its hold.
      // Switching to a new whole-line text run here moves italic edges for one frame.
      if (dissolve || (phase === 1 && (write || gather))) {
        c.save();
        c.globalAlpha = ease(phase) * (1 - exiting);
        expressionInk(c, line, left, y, face, hue, isName);
        c.restore();
        continue;
      }
      if (gather) {
        const dustKey = `${cue.name}:${line}`;
        if (!dust.has(dustKey)) {
          dust.set(
            dustKey,
            dustPoints(c, {
              text: line,
              x: x0,
              y: yy,
              font: part.font,
              size: part.size,
              track: part.tracking,
            }).filter((_, index) => index % 2 === 0),
          );
        }
        grains(c, dust.get(dustKey) ?? [], phase, false, 94);
        c.save();
        c.globalAlpha = fade(phase, 0.45, 0.55) * (1 - exiting);
        expressionInk(c, line, left, y, face, hue, isName);
        c.restore();
        continue;
      }
      if (write) {
        const edge = left - 28 + (c.measureText(line).width + 56) * ease(phase);
        c.save();
        c.beginPath();
        c.rect(
          left - 24,
          y - part.size - 25,
          Math.max(0, edge - left + 24),
          part.size * 1.5 + 35,
        );
        c.clip();
        expressionInk(c, line, left, y, face, hue, isName);
        const ribbon = c.createLinearGradient(edge - 55, 0, edge + 3, 0);
        ribbon.addColorStop(0, "transparent");
        ribbon.addColorStop(0.62, hue + "c0");
        ribbon.addColorStop(1, "#fff2c9");
        c.fillStyle = ribbon;
        c.globalAlpha = 1 - fade(phase, 0.86, 0.14);
        c.fillText(line, left, y);
        c.restore();
        continue;
      }
      let prefix = "";
      for (const word of line.split(" ")) {
        const px = left + c.measureText(prefix).width;
        prefix += word + " ";
        const lag = prose
          ? (0.47 * i) / Math.max(1, count - 1)
          : Math.min((i * 0.135) / part.arrive, 0.79);
        const progress = clamp((phase - lag) / (1 - lag));
        i++;
        if (progress <= 0) continue;
        c.save();
        c.globalAlpha = ease(progress) * (1 - exiting);
        // Settle the baseline before the final opacity change, keeping the
        // large italic lines on the same raster rows throughout the hold.
        const lift = 1 - ease(steady ? progress / 0.85 : progress);
        const restingY = y + (prose ? 9 : 20) * lift;
        expressionInk(c, word, px, restingY, face, hue, isName);
        if (isName) {
          const edge =
            left - 32 + (c.measureText(line).width + 64) * ease(phase);
          const reflection = c.createLinearGradient(edge - 60, 0, edge + 48, 0);
          reflection.addColorStop(0, "transparent");
          reflection.addColorStop(0.56, "#fff1bf");
          reflection.addColorStop(1, "transparent");
          c.globalAlpha *= 0.8 * Math.sin(Math.PI * phase);
          c.fillStyle = reflection;
          c.fillText(word, px, restingY);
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
  const phraseDust = useRef(new Map<string, Spark[]>());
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
    const [accents, closing, warm, planes = {}] = props.type.frames[i] ?? [[], null, 0.5];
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
    if (cue) readCue(c, cue, t, warm, phraseDust.current, height < 1080, planes);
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

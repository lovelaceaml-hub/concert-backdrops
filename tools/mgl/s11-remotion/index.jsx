import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Composition, OffthreadVideo, continueRender, delayRender,
  Img, registerRoot, staticFile, useCurrentFrame,
} from 'remotion';
import score from '../presets/s11.json';

const FPS = 60;
const CREAM = '#fff0d9';
const INK = '#253058';
const palette = {cream: CREAM, white: '#fff8eb', gold: '#e9b774', ink: INK, navy: '#164074', rose: '#ad254e'};
const faces = {
  serif: 'cormorant-garamond-latin-500-normal',
  'serif-italic': 'cormorant-garamond-latin-500-italic',
  'serif-bold': 'cormorant-garamond-latin-600-normal',
  'serif-bold-italic': 'cormorant-garamond-latin-600-italic',
  sans: 'jost-latin-400-normal',
  'sans-medium': 'jost-latin-500-normal',
};
const getFontCss = () => Object.entries(faces).map(([family, file]) =>
  `@font-face {font-family: '${family}'; src: url('${staticFile(`type/${file}.ttf`)}') format('truetype');}`,
).join('\n');

const smooth = (v) => {
  const x = Math.max(0, Math.min(1, v));
  return x * x * (3 - 2 * x);
};
const fade = (t, at, duration) => smooth((t - at) / duration);
const shadow = '0 2px 16px rgba(3,11,28,.88), 0 1px 3px rgba(3,11,28,.66)';

function Lines({block, t}) {
  const {lines, enter, exit, id} = block;
  const visibility = fade(t, enter.t, enter.takes) * (1 - fade(t, exit.t, exit.takes));
  if (visibility === 0) return null;
  const centre = id === 'concert' || id === 'title';
  const anchor = id === 'card' ? [960, 473] : centre ? [960, 540] : block.at;
  const align = block.align === 'left' ? 'flex-start' : 'center';
  const wipe = id.startsWith('corner');
  const enterAmount = fade(t, enter.t, enter.takes);
  const exitAmount = fade(t, exit.t, exit.takes);
  return <div style={{
    position: 'absolute', left: anchor[0], top: anchor[1], width: 'max-content',
    transform: `translate(${align === 'center' ? '-50%' : '0'}, ${centre ? '-50%' : '0'})`,
    display: 'flex', flexDirection: 'column', alignItems: align,
    color: CREAM, opacity: wipe ? 1 : visibility,
    textShadow: block.shadow === 0 ? undefined : shadow,
    clipPath: wipe ? `inset(0 ${(1 - enterAmount) * 100}% 0 ${exitAmount * 100}%)` : undefined,
  }}>
    {lines.map((line, i) => {
      const marginTop = line.space ?? 0;
      if (line.picture) return <Img key={i} src={staticFile('emblem.png')} style={{height: line.height, width: 'auto', marginTop}} />;
      if (line.rule) return <div key={i} style={{width: line.rule, height: line.thick ?? 1.6, marginTop, background: palette[line.colour], opacity: .8}} />;
      const rise = id === 'card' || id === 'campaign_close' ? 8 * (1 - enterAmount) : 0;
      return <div key={i} style={{
        fontFamily: line.font ?? 'serif', fontSize: line.size,
        letterSpacing: (line.track ?? 0) * line.size, lineHeight: line.leading ?? 1.13,
        marginTop, whiteSpace: 'pre', color: palette[line.colour] ?? CREAM,
        transform: `translateY(${rise}px)`,
      }}>{line.text}</div>;
    })}
  </div>;
}

function CampaignCue({cue, t, position}) {
  const passage = Boolean(cue.passage);
  const exitSpan = .22;
  const clearSmaller = cue.clear + (passage ? 0 : .24);
  if (t < cue.enter || t >= clearSmaller + exitSpan) return null;
  const [x, y, scale] = position ?? [...cue.at, 1];
  const rows = passage ? cue.passage.map((text) => ({text, size: 48, font: 'sans-medium', offset: 0, leading: 1.22})) : [
    {text: cue.name.toUpperCase(), size: 27, font: 'sans-medium', offset: 0, leading: 1.62, label: true},
    ...cue.phrase.map((text, i) => ({text, size: 66, font: 'serif-bold', offset: i * .12, leading: i ? 1.10 : .98, large: true})),
    ...cue.explanation.map((text, i) => ({text, size: 40, font: 'sans-medium', offset: .19 + i * .08, leading: 1.08})),
  ];
  return <div style={{
    position: 'absolute', left: x, top: y, width: 'max-content', textAlign: 'center',
    transform: `translate(-50%, ${passage ? '-50%' : '0'}) scale(${scale})`,
    transformOrigin: passage ? 'center' : 'top center', textShadow: shadow,
  }}>
    {rows.map(({text, size, font, offset, leading, label, large}, i) => <div key={i} style={{
      color: label ? `color-mix(in srgb, ${cue.colour} 65%, ${CREAM})` : CREAM,
      fontFamily: font, fontSize: size, letterSpacing: label ? 6.75 : 0,
      lineHeight: leading, whiteSpace: 'pre',
    }}>{text.split(' ').map((word, j) => {
      const begin = cue.enter + offset + j * (cue.spacing ?? 0);
      const rise = fade(t, begin, .32);
      const out = fade(t, large ? cue.clear : clearSmaller, exitSpan);
      return <React.Fragment key={j}>{j > 0 && ' '}<span style={{
        display: 'inline-block', opacity: rise * (1 - out),
        transform: passage ? undefined : `translateY(${13 * (1 - rise) - 8 * out}px)`,
      }}>{word}</span></React.Fragment>;
    })}</div>)}
  </div>;
}

function ChurchSign({quad, emblem = false}) {
  if (!quad) return null;
  const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = quad;
  const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3;
  const dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3;
  const det = dx1 * dy2 - dx2 * dy1;
  if (Math.abs(det) < 1e-6) return null;
  const g = (dx3 * dy2 - dx2 * dy3) / det;
  const h = (dx1 * dy3 - dx3 * dy1) / det;
  const w = emblem ? 128 : 620, height = emblem ? 128 : 124;
  const matrix = [
    (x1 - x0 + g * x1) / w, (y1 - y0 + g * y1) / w, 0, g / w,
    (x3 - x0 + h * x3) / height, (y3 - y0 + h * y3) / height, 0, h / height,
    0, 0, 1, 0, x0, y0, 0, 1,
  ];
  return <div style={{
    position: 'absolute', inset: '0 auto auto 0', width: w, height,
    color: '#e5f4ff', fontFamily: 'sans-medium', fontSize: 56, lineHeight: '61px',
    textAlign: 'center', textShadow: '0 0 7px #8bd0ff', opacity: .83,
    transformOrigin: '0 0', transform: `matrix3d(${matrix.join(',')})`,
  }}>{emblem
    ? <Img src={staticFile('church-emblem.png')} style={{width: '100%', filter: 'drop-shadow(0 0 5px #b5e8ff)'}} />
    : <><div>World Mission Society</div><div>Church of God</div></>
  }</div>;
}

function Film({background, startFrame, fps, width, projections, churchSign, churchEmblem}) {
  const frame = useCurrentFrame();
  const absoluteFrame = frame * (FPS / fps) + startFrame;
  const t = absoluteFrame / FPS;
  const [fontHandle] = useState(() => delayRender('Load Song 11 letterforms'));
  useEffect(() => {
    Promise.all(Object.keys(faces).map((name) => document.fonts.load(`48px '${name}'`)))
      .finally(() => continueRender(fontHandle));
  }, [fontHandle]);
  return <AbsoluteFill style={{backgroundColor: '#080d1b', overflow: 'hidden'}}><div style={{
    position: 'absolute', inset: '0 auto auto 0', width: 1920, height: 1080,
    transform: `scale(${width / 1920})`, transformOrigin: '0 0',
  }}>
    <style>{getFontCss()}</style>
    {background && <OffthreadVideo src={staticFile(background)} muted style={{
      position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'fill',
    }} />}
    <ChurchSign quad={churchSign?.[absoluteFrame]} />
    <ChurchSign quad={churchEmblem?.[absoluteFrame]} emblem />
    {score.words.map((block) => <Lines block={block} t={t} key={block.id} />)}
    {[...score.expressions, ...score.passages].map((cue, i) =>
      <CampaignCue key={i} cue={cue} t={t} position={projections?.[i]?.[absoluteFrame]} />,
    )}
  </div></AbsoluteFill>;
}

registerRoot(() => <Composition
  id="Song11" component={Film} width={1920} height={1080} fps={FPS}
  durationInFrames={score.output.seconds * FPS}
  defaultProps={{background: null, startFrame: 0, fps: FPS, frames: score.output.seconds * FPS, width: 1920, height: 1080, projections: {}}}
  calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps, width: props.width, height: props.height})}
/>);

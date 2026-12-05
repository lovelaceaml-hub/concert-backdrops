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

function GatheringLight({progress, tint = '#f2bf78', quiet = false}) {
  if (progress <= 0 || progress >= 1) return null;
  const settle = smooth(progress);
  const light = Math.sin(Math.PI * progress) ** 2;
  const particles = quiet ? 7 : 27;
  return <svg aria-hidden="true" viewBox="0 0 220 66" preserveAspectRatio="none" style={{
    position: 'absolute', top: '-14%', left: '-7%', width: '114%', height: '122%',
    overflow: 'visible', pointerEvents: 'none', filter: `drop-shadow(0 0 4px ${tint})`,
  }}>
    <path d="M1 54 C37 66 58 36 90 39 S162 54 212 30" fill="none" pathLength="100"
      stroke={tint} strokeWidth={quiet ? .75 : .47} strokeLinecap="round"
      strokeDasharray="25 100" strokeDashoffset={25 - settle * 125} opacity={light * .77} />
    {Array.from({length: particles}, (_, i) => {
      const target = 11 + ((i * 73) % 200);
      const drift = Math.sin(i * 2.4) * (quiet ? 15 : 48);
      const startY = 42 + Math.sin(i * 1.7) * (quiet ? 17 : 39);
      return <circle key={i} cx={target + drift * (1 - settle)}
        cy={startY * (1 - settle) + (30 + Math.sin(i) * 6) * settle}
        r={i % 6 === 0 ? 1.2 : .54} fill={i % 4 ? tint : '#fff4da'}
        opacity={light * (.35 + ((i * 13) % 7) * .10)} />;
    })}
  </svg>;
}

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
      const gathering = id === 'title' && t < enter.t + enter.takes;
      const phase = (t - enter.t - i * .24) / (enter.takes - i * .24);
      const titleInk = gathering ? smooth((phase - .27) / .73) : 1;
      return <div key={i} style={{
        position: 'relative', fontFamily: `'${line.font ?? 'serif'}'`, fontSize: line.size,
        letterSpacing: (line.track ?? 0) * line.size, lineHeight: line.leading ?? 1.13,
        marginTop, whiteSpace: 'pre', color: palette[line.colour] ?? CREAM,
        transform: `translateY(${rise}px)`,
      }}>
        {gathering && <GatheringLight progress={phase} />}
        <span style={{opacity: titleInk}}>{line.text}</span>
      </div>;
    })}
  </div>;
}

function CampaignCue({cue, t, position}) {
  const passage = Boolean(cue.passage);
  const independentMeaning = cue.role === 'meaning';
  const exitSpan = .22;
  const clearSmaller = cue.clear + (passage ? 0 : .24);
  if (t < cue.enter || t >= clearSmaller + exitSpan) return null;
  const [x, y, scale] = position ?? [...cue.at, 1];
  const rows = passage ? cue.passage.map((text, i) => ({
    text, size: independentMeaning ? 55 : 48, font: 'sans-medium',
    offset: independentMeaning ? i * .13 : 0, leading: independentMeaning ? 1.10 : 1.22,
  })) : [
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
      fontFamily: `'${font}'`, fontSize: size, letterSpacing: label ? 6.75 : 0,
      lineHeight: leading, whiteSpace: 'pre',
    }}>{text.split(' ').map((word, j) => {
      const begin = cue.enter + offset + j * (cue.spacing ?? 0);
      const rise = fade(t, begin, .32);
      const out = fade(t, large ? cue.clear : clearSmaller, exitSpan);
      const castLight = (!passage && large || independentMeaning) && j === 0;
      const glint = castLight ? (t - begin + .13) / .45 : 1;
      const lift = passage && !independentMeaning ? 0 : 13 * (1 - rise) - 8 * out;
      return <React.Fragment key={j}>{j > 0 && ' '}<span style={{position: 'relative', display: 'inline-block'}}>
        {castLight && <GatheringLight progress={glint} tint={i === 2 ? cue.colour : undefined} quiet />}
        <span style={{display: 'inline-block', opacity: rise * (1 - out), transform: `translateY(${lift}px)`}}>{word}</span>
      </span></React.Fragment>;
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

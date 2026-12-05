import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Composition, continueRender, delayRender,
  Img, registerRoot, staticFile, useCurrentFrame,
} from 'remotion';
import score from './score.json';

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

const hues = ['#FF4B5A', '#FFAF4C', '#FFCD01', '#28BB4A', '#3DB4FF',
  '#637AFF', '#A768FF', '#FF56AA', '#304D9B'];

function WorldThought({thought, frame, projection}) {
  const elapsed = frame - thought.start;
  const end = thought.enter + thought.hold;
  if (elapsed < 0 || elapsed >= end + thought.exit) return null;
  const progress = Math.min(1, elapsed / thought.enter);
  const clear = 1 - fade(elapsed, end, thought.exit);
  const {x, y, scale, angle} = projection ?? {x: thought.at[0], y: thought.at[1], scale: 1, angle: 0};
  const tint = hues[thought.colour - 1];
  const large = thought.role === 'phrase';
  const daylight = thought.label === 'Compliment' || thought.id.startsWith('compliment-');
  const ink = daylight ? INK : CREAM;
  const units = thought.text.split(' ');
  const face = large ? 'serif-bold-italic' : thought.role === 'meaning' ? 'sans-medium' : 'serif-bold';
  const size = large ? 94 : thought.role === 'meaning' ? 65 : 64;
  return <div style={{position: 'absolute', left: x, top: y, width: large ? 1020 : 850,
    transform: `translate(-50%, -50%) scale(${scale}) rotate(${angle}deg)`,
    textAlign: 'center', color: ink, opacity: clear, isolation: 'isolate',
    textShadow: daylight ? '0 1px 10px #f1ded0' : '0 2px 0 #76523e, 0 11px 28px rgba(5,9,34,.82)'}}>
    <div aria-hidden="true" style={{position: 'absolute', inset: '-45% -12%',
      zIndex: -1, pointerEvents: 'none',
      background: daylight
        ? 'radial-gradient(ellipse, rgba(238,223,218,.76) 0%, rgba(231,216,224,.25) 47%, transparent 75%)'
        : 'radial-gradient(ellipse, rgba(15,12,40,.79) 0%, rgba(22,15,49,.28) 49%, transparent 76%)',
    }} />
    {thought.label && <div style={{fontFamily: 'sans-medium', fontSize: 31,
      color: daylight ? INK : `color-mix(in srgb, ${tint} 68%, ${CREAM})`,
      letterSpacing: 7, marginBottom: 12, opacity: smooth(progress)}}>
      {thought.label.toUpperCase()}
    </div>}
    <div style={{position: 'relative', fontFamily: face, fontSize: size, lineHeight: 1.11,
      textWrap: 'balance', fontKerning: 'normal'}}>
      {large && <GatheringLight progress={progress} tint={tint} />}
      {units.map((word, index) => {
        const lag = .36 * index / Math.max(1, units.length - 1);
        const rise = smooth((progress - lag) / (1 - lag));
        return <React.Fragment key={index}>{index > 0 && ' '}<span style={{
          display: 'inline-block', opacity: rise, transform: `translateY(${10 * (1 - rise)}px)`,
        }}>{word}</span></React.Fragment>;
      })}
    </div>
  </div>;
}

function Film({startFrame, fps, width, projection}) {
  const frame = useCurrentFrame();
  const absoluteFrame = frame * (FPS / fps) + startFrame;
  const t = absoluteFrame / FPS;
  const [fontHandle] = useState(() => delayRender('Load Song 11 letterforms'));
  useEffect(() => {
    Promise.all(Object.keys(faces).map((name) => document.fonts.load(`48px '${name}'`)))
      .finally(() => continueRender(fontHandle));
  }, [fontHandle]);
  return <AbsoluteFill style={{overflow: 'hidden'}}><div style={{
    position: 'absolute', inset: '0 auto auto 0', width: 1920, height: 1080,
    transform: `scale(${width / 1920})`, transformOrigin: '0 0',
  }}>
    <style>{getFontCss()}</style>
    {score.words.map((block) => <Lines block={block} t={t} key={block.id} />)}
    {score.thoughts.map((thought) => <WorldThought key={thought.id} thought={thought}
      frame={absoluteFrame} projection={projection?.[absoluteFrame]} />)}
  </div></AbsoluteFill>;
}

registerRoot(() => <Composition
  id="Song11" component={Film} width={1920} height={1080} fps={FPS}
  durationInFrames={score.output.seconds * FPS}
  defaultProps={{startFrame: 0, fps: FPS, frames: score.output.seconds * FPS, width: 1920, height: 1080}}
  calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps, width: props.width, height: props.height})}
/>);

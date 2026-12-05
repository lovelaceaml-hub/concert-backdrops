import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Composition, OffthreadVideo, registerRoot, staticFile,
  useCurrentFrame, useDelayRender, useVideoConfig} from 'remotion';
import campaign from './campaign.json';
import song from '../presets/s08.json';

const families = {
  serif: 'Cormorant',
  'serif-italic': 'CormorantItalic',
  'serif-bold': 'CormorantBold',
  'serif-bold-italic': 'CormorantBoldItalic',
  sans: 'Jost',
  'sans-medium': 'JostMedium',
};
const fonts = {
  Cormorant: 'cormorant-garamond-latin-500-normal',
  CormorantItalic: 'cormorant-garamond-latin-500-italic',
  CormorantBold: 'cormorant-garamond-latin-600-normal',
  CormorantBoldItalic: 'cormorant-garamond-latin-600-italic',
  Jost: 'jost-latin-400-normal',
  JostMedium: 'jost-latin-500-normal',
};
const palette = {gold: '#eac182', cream: '#fff0ce', white: '#fff9ee', ink: '#342641'};
const rims = {gratitude: '#ffaf4c', compliment: '#819dff', encouragement: '#be92ff'};
const motion = campaign.motion;
const clamp = (x) => Math.min(1, Math.max(0, x));
const ease = (x) => {
  const t = clamp(x);
  return t * t * (3 - 2 * t);
};

let canvas;
function measure(line) {
  canvas ??= document.createElement('canvas').getContext('2d');
  const font = families[line.font];
  canvas.font = `${line.size}px ${font}`;
  canvas.letterSpacing = `${(line.track ?? 0) * line.size}px`;
  let pen = 0;
  const words = line.text.split(' ').map((word) => {
    const metrics = canvas.measureText(word);
    const item = {word, x: pen, left: pen - metrics.actualBoundingBoxLeft,
      right: pen + metrics.actualBoundingBoxRight, ascent: metrics.actualBoundingBoxAscent,
      descent: metrics.actualBoundingBoxDescent};
    pen += canvas.measureText(word + ' ').width;
    return item;
  });
  const left = Math.min(...words.map((word) => word.left));
  const right = Math.max(...words.map((word) => word.right));
  const ascent = Math.max(...words.map((word) => word.ascent));
  const descent = Math.max(...words.map((word) => word.descent));
  return {words, left, right, ascent, descent};
}

function Line({line, x, y, opacity = 1, elapsed = Infinity, spacing = 0, rise = .65,
  distance = 20, leaving = 0, left = false, id, accent, sweep = false}) {
  const metrics = useMemo(() => measure(line), [line.text, line.font, line.size, line.track]);
  const dx = x - (left ? metrics.left : (metrics.left + metrics.right) / 2);
  const dy = y + (metrics.ascent - metrics.descent) / 2;
  const ink = palette[line.colour] ?? line.colour;
  return <g opacity={opacity} fontFamily={families[line.font]} fontSize={line.size}
    letterSpacing={(line.track ?? 0) * line.size} fill={ink}
    style={line.colour === 'ink' ? {} : {filter: 'drop-shadow(0 3px 4px #100d22bd)'}}>
    {metrics.words.map(({word, x: wordX}, i) => {
      const progress = ease((elapsed - spacing * i) / rise);
      const sweepPosition = clamp(progress * 1.26 - .13);
      const glint = sweep && progress < 1;
      const gradient = `${id}-${i}`;
      return <React.Fragment key={gradient}>
        {accent && <defs><linearGradient id={gradient} x1="0%" y1="15%" x2={glint ? '100%' : '0%'} y2="100%">
          <stop offset="0" stopColor={glint ? ink : '#fff4dc'}/>
          <stop offset={glint ? Math.max(0, sweepPosition - .26) : '.48'} stopColor={ink}/>
          <stop offset={glint ? sweepPosition : '1'} stopColor={accent} stopOpacity={glint ? 1 : .36}/>
          <stop offset={glint ? Math.min(1, sweepPosition + .11) : '1'} stopColor={ink}/>
        </linearGradient></defs>}
        <text x={dx + wordX} y={dy + (1 - progress) * distance - leaving * 9}
          opacity={progress} fill={accent ? `url(#${gradient})` : ink}
          stroke={accent ? '#211728' : undefined} strokeWidth={accent ? '.85' : undefined}
          paintOrder="stroke fill">{word}</text>
      </React.Fragment>;
    })}
  </g>;
}

function Card({block, t}) {
  const {enter, exit} = block;
  if (t < enter.t || t >= exit.t + exit.takes) return null;
  const isCorner = block.id.startsWith('corner');
  const centered = block.id === 'concert' || block.id === 'title';
  const x = block.at[0];
  const settled = ease((t - enter.t) / enter.takes);
  const vanish = ease((t - exit.t) / exit.takes);
  let y = block.at[1];
  const rows = block.lines.map((line) => {
    y += line.space ?? 0;
    const height = line.height ?? (line.rule ? 4 : line.size * (line.leading ?? 1.16));
    const row = {...line, mid: y + height / 2};
    y += height;
    return row;
  });
  const dy = centered ? 540 - (block.at[1] + y) / 2 : 0;
  return <g opacity={1 - vanish} transform={`translate(0,${dy - vanish * (isCorner ? 3 : 10)})`}>
    {rows.map((line, i) => {
      const stagger = enter.takes * .31 * i / Math.max(1, rows.length - 1);
      const elapsed = t - enter.t - stagger;
      const rise = enter.takes - stagger;
      const alpha = ease(elapsed / rise);
      if (line.picture) {
        const width = line.height * 1.53;
        return <image key={i} href={staticFile('emblem.png')} x={isCorner ? x : x - width / 2}
          y={line.mid - line.height / 2} width={width} height={line.height} opacity={alpha}/>;
      }
      if (line.rule) {
        return <line key={i} x1={x - line.rule / 2 * alpha} x2={x + line.rule / 2 * alpha}
          y1={line.mid} y2={line.mid} stroke={palette[line.colour]} strokeWidth={line.thick ?? 1.5} opacity={alpha}/>;
      }
      const gap = rise * .18 / Math.max(1, line.text.split(' ').length - 1);
      return <Line key={i} id={`${block.id}-${i}`} line={line} x={x} y={line.mid}
        elapsed={elapsed} rise={rise * .82} spacing={gap}
        distance={isCorner ? 6 : 16} left={isCorner} opacity={alpha + settled * (1 - alpha)}/>;
    })}
  </g>;
}

function layout(spec) {
  const phrase = campaign.phrases[spec.id];
  const meanings = campaign.meanings[spec.id];
  const labelStop = spec.paragraphs.at(-1)[1] + .045;
  const body = (text, y) => ({text, y, font: 'sans-medium', size: 47, colour: '#fff0d4'});
  return [
    {...body(spec.id.toUpperCase(), -170), size: 42, track: .22, t: spec.title, stop: labelStop, fade: .55},
    ...phrase.map((text, i) => ({
      text, y: -73 + 76 * i, font: 'serif-bold-italic', size: spec.sizes[i], colour: '#fff3da',
      t: spec.phrase + motion.phraseStep * i, stop: spec.release, fade: motion.phraseExit,
      sweep: spec.sweep && i === 0,
    })),
    ...meanings.map((text, i) => ({
      ...body(text, -73 + 76 * (phrase.length - 1) + 93 + 52 * i),
      t: spec.phrase + motion.meaningStart + motion.meaningStep * i,
      stop: spec.release + motion.meaningDelay, fade: motion.meaningExit,
    })),
    ...campaign.explanations[spec.id].flatMap((paragraph, i) => paragraph.map((text, j) => ({
      ...body(text, -75 + j * 61), t: spec.paragraphs[i][0] + j * motion.bodyLineStep,
      stop: spec.paragraphs[i][1], fade: motion.bodyExit, body: true,
    }))),
  ];
}
const expressions = song.expressions.map((spec) => ({spec, rows: layout(spec)}));

function Expression({spec, rows, t}) {
  const age = t - spec.title;
  const x = spec.centre[0] + 15 * Math.sin(age * .39);
  const y = spec.centre[1] + 9 * Math.sin(age * .32);
  return <g transform={`translate(${x},${y}) skewY(${spec.yaw * 8})`}>
    {rows.map((row, i) => {
      if (t < row.t || t >= row.stop + row.fade) return null;
      const leaving = ease((t - row.stop) / row.fade);
      return <Line key={i} id={`${spec.id}-${i}`} line={row} x={0} y={row.y}
        elapsed={t - row.t} opacity={1 - leaving} leaving={leaving} accent={rims[spec.id]}
        rise={row.body ? motion.bodyRise : motion.wordRise}
        spacing={row.body ? motion.bodyStep : motion.wordStep} sweep={row.sweep}/>;
    })}
  </g>;
}

function Song8({plate, review}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [loaded, setLoaded] = useState(false);
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [handle] = useState(() => delayRender('Loading the concert typefaces'));
  useEffect(() => {
    Promise.all(Object.entries(fonts).map(async ([family, name]) => {
      const font = await new FontFace(family, `url("${staticFile(`type/${name}.ttf`)}")`).load();
      document.fonts.add(font);
    })).then(() => {
      setLoaded(true);
    }).catch(cancelRender);
  }, [cancelRender]);
  useEffect(() => {
    if (loaded) continueRender(handle);
  }, [loaded, continueRender, handle]);

  const play = frame / fps;
  const chapter = review ? Math.min(review.starts.length - 1, Math.floor(play / review.duration)) : 0;
  const t = review ? review.starts[chapter] + play - chapter * review.duration : play;
  return <AbsoluteFill style={{backgroundColor: '#090d20'}}>
    <OffthreadVideo muted src={staticFile(plate)} style={{width: '100%', height: '100%'}}/>
    {loaded && <svg style={{position: 'absolute', width: '100%', height: '100%'}} viewBox="0 0 1920 1080">
      {song.words.map((block) => <Card key={block.id} block={block} t={t}/>)}
      {expressions.map(({spec, rows}) => <Expression key={spec.id} spec={spec} rows={rows} t={t}/>)}
      {t >= song.closing_line.start && <Line line={{text: campaign.closing_line, size: 36, font: 'sans-medium',
        colour: 'ink'}} x={960} y={song.closing_line.at} elapsed={t - song.closing_line.start} rise={.7} distance={9}/>}
    </svg>}
  </AbsoluteFill>;
}

function Root() {
  return <Composition id="Song8" component={Song8} width={1920} height={1080}
    fps={60} durationInFrames={13440} defaultProps={{plate:'plate.mp4', review:null}}
    calculateMetadata={({props}) => ({
      width: props.width ?? 1920, height: props.height ?? 1080,
      fps: props.fps ?? 60, durationInFrames: props.frames ?? 13440,
    })}/>;
}

registerRoot(Root);

import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Composition, Img, continueRender, delayRender,
  registerRoot, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';

const fonts = {
  serif: ['cormorant-garamond-latin-500-normal.ttf', 'Cormorant', 500, 'normal'],
  'serif-italic': ['cormorant-garamond-latin-500-italic.ttf', 'Cormorant', 500, 'italic'],
  'serif-bold': ['cormorant-garamond-latin-600-normal.ttf', 'Cormorant', 600, 'normal'],
  'serif-bold-italic': ['cormorant-garamond-latin-600-italic.ttf', 'Cormorant', 600, 'italic'],
  sans: ['jost-latin-400-normal.ttf', 'Jost', 400, 'normal'],
  'sans-medium': ['jost-latin-500-normal.ttf', 'Jost', 500, 'normal'],
};
const palette = {cream: '#fff2da', gold: '#f8d58d', white: '#fffaf0', ink: '#24213b', consideration:'#FF56AA', concession:'#3DB4FF', respect:'#637AFF'};
const clamp = (n) => Math.max(0, Math.min(1, n));
const ease = (u) => u*u*(3-2*u);
const progress = (t, from, to) => ease(clamp((t-from)/(to-from)));
const fontStyle = (key, size) => {
  const [,fontFamily,fontWeight,fontStyle] = fonts[key];
  return {fontFamily,fontWeight,fontStyle,fontSize:size};
};
const glow = (colour) => `0 2px 4px #071225, 0 0 17px ${colour}36`;

function Typefaces() {
  const [handle] = useState(() => delayRender('Song 6 typefaces'));
  useEffect(() => {
    Promise.all(Object.values(fonts).map(([, family, weight, style]) =>
      document.fonts.load(`${style} ${weight} 36px ${family}`)))
      .then(() => continueRender(handle), (error) => {throw error;});
  }, [handle]);
  return <style>{Object.values(fonts).map(([file,family,weight,style]) =>
    `@font-face{font-family:${family};font-weight:${weight};font-style:${style};src:url('${staticFile(`type/${file}`)}') format('truetype')}`).join('\n')}</style>;
}

function Bookend({entry, t, frame}) {
  const {enter,exit,at,lines} = entry;
  const outgoing = progress(t,exit.t,exit.t+(exit.takes??1));
  if (t < enter.t || outgoing >= 1) return null;
  const align = entry.align ?? 'center';
  const [dx,dy]=entry.positions?.[frame] ?? [0,0];
  return <div style={{position:'absolute',left:at[0]+dx,top:at[1]+dy,width:1220,
    transform:align==='left'?'none':'translateX(-50%)',
    textAlign:align,pointerEvents:'none'}}>
    {!['concert','title','card'].includes(entry.id) && !entry.id.startsWith('corner') &&
      <div style={{position:'absolute',left:'-3%',right:'-3%',top:-42,
        height:lines.length*84+60,opacity:progress(t,enter.t,enter.t+.36)*(1-outgoing),
        background:'radial-gradient(ellipse at 50% 46%,#1a193585 11%,#201c3b52 53%,transparent 75%)'}}/>}
    {lines.map((line,i) => {
      const stagger = enter.style==='rise' ? .075 : enter.style==='write' ? .11 : 0;
      const begin = enter.t+i*stagger;
      const arrive = progress(t,begin,enter.t+enter.takes);
      const rise = enter.style==='rise' ? (1-arrive)*25 : enter.style==='drop' ? (arrive-1)*22 : 0;
      const colour = palette[line.colour] ?? palette.cream;
      const expression=!['concert','title','card'].includes(entry.id) && !entry.id.startsWith('corner');
      const reveal = enter.style==='write' || enter.style==='gather';
      const lineStyle = {marginTop:line.space??0,
        opacity: (reveal ? Math.min(1,arrive*3) : arrive)*(1-outgoing),
        transform:`translateY(${rise-outgoing*(exit.style==='leave'?18:0)}px)`,
        clipPath: reveal && !line.picture ? `inset(0 ${(1-arrive)*100}% 0 0)` : undefined};
      if (line.picture) return <div key={i} style={lineStyle}>
        <Img src={staticFile('emblem.png')} style={{height:line.height,display:'inline-block'}}/>
      </div>;
      if (line.rule) return <div key={i} style={lineStyle}><div style={{
        height:line.thick??2,width:line.rule,margin:align==='center'?'0 auto':'0',
        background:`linear-gradient(90deg,transparent,${colour},transparent)`}}/></div>;
      return <div key={i} style={{...lineStyle,...fontStyle(line.font,line.size),
        lineHeight:line.leading??1.16,letterSpacing:(line.track??0)*line.size,
        whiteSpace:'nowrap',
        WebkitTextStroke:expression ? '0.72px #423350' : entry.outlined ? '0.8px #f7d9a5' : undefined,
        paintOrder:'stroke fill',color:colour,textShadow:line.colour==='ink'?'none':expression?'0 2px 3px #24182e, 0 0 12px #382242':glow(palette[entry.glint]??'#eec188')}}>
        {expression && enter.style==='rise' ? line.text.split(' ').map((word,j) => {
          const order=lines.slice(0,i).reduce((count,prev)=>count+(prev.text?.split(' ').length??0),0)+j;
          const start=Math.min(enter.t+enter.takes-.32,enter.t+order*.13);
          const q=progress(t,start,Math.min(start+.62,enter.t+enter.takes));
          const lift=(1-q)*15-(entry.settle ? 19*q*Math.sin(Math.PI*q) : 0);
          return <React.Fragment key={j}>{j>0?' ':''}<span style={{
            display:'inline-block',opacity:q,transform:`translateY(${lift}px)`}}>{word}</span>
          </React.Fragment>;
        }) : line.text}</div>;
    })}
  </div>;
}


function Film({offset,words}) {
  const {width,height,fps} = useVideoConfig();
  const frame=useCurrentFrame();
  const t=offset+frame/fps;
  return <AbsoluteFill style={{overflow:'hidden'}}>
    <Typefaces/>
    <div style={{position:'absolute',inset:0,width:1920,height:1080,transformOrigin:'0 0',
      transform:`scale(${width/1920},${height/1080})`}}>
      {words.map((entry)=><Bookend key={entry.id} entry={entry} t={t} frame={frame}/>)}
      {t >= 132.70 && <div style={{position:'absolute',left:235,right:235,top:994,
        textAlign:'center',...fontStyle('serif',38),color:palette.cream,
        textShadow:glow(palette.gold),opacity:progress(t,132.70,134.52)}}>
        Today, achieve peace through the ‘Words of Mother's Love.'
      </div>}
    </div>
  </AbsoluteFill>;
}
registerRoot(()=><Composition id="Song6" component={Film} width={3840} height={2160} fps={60}
  durationInFrames={9000} defaultProps={{width:3840,height:2160,fps:60,frames:9000,offset:0,words:[]}}
  calculateMetadata={({props})=>({width:props.width,height:props.height,fps:props.fps,durationInFrames:props.frames})}/>);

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
const palette = {cream: '#fff2da', gold: '#f8d58d', white: '#fffaf0', ink: '#24213b'};
const clamp = (n) => Math.max(0, Math.min(1, n));
const ease = (u) => u*u*(3-2*u);
const progress = (t, from, to) => ease(clamp((t-from)/(to-from)));
const fontStyle = (key, size) => {
  const [,fontFamily,fontWeight,fontStyle] = fonts[key];
  return {fontFamily,fontWeight,fontStyle,fontSize:size};
};
const glow = (colour) => `0 2px 4px #071225, 0 0 17px ${colour}36`;

function Typefaces() {
  const [handle] = useState(() => delayRender('Song 9 typefaces'));
  useEffect(() => {
    Promise.all(Object.values(fonts).map(([, family, weight, style]) =>
      document.fonts.load(`${style} ${weight} 36px ${family}`)))
      .then(() => continueRender(handle), (error) => {throw error;});
  }, [handle]);
  return <style>{Object.values(fonts).map(([file,family,weight,style]) =>
    `@font-face{font-family:${family};font-weight:${weight};font-style:${style};src:url('${staticFile(`type/${file}`)}') format('truetype')}`).join('\n')}</style>;
}

function Bookend({entry, t}) {
  const {enter,exit,at,lines} = entry;
  const outgoing = progress(t,exit.t,exit.t+(exit.takes??1));
  if (t < enter.t || outgoing >= 1) return null;
  const align = entry.align ?? 'center';
  return <div style={{position:'absolute',left:at[0],top:at[1],width:950,
    transform:align==='left'?'none':'translateX(-50%)',
    textAlign:align,pointerEvents:'none'}}>
    {lines.map((line,i) => {
      const stagger = enter.style==='rise' ? .075 : enter.style==='write' ? .11 : 0;
      const begin = enter.t+i*stagger;
      const arrive = progress(t,begin,enter.t+enter.takes);
      const rise = enter.style==='rise' ? (1-arrive)*25 : 0;
      const colour = palette[line.colour] ?? palette.cream;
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
        color:colour,textShadow:line.colour==='ink'?'none':glow('#eec188')}}>{line.text}</div>;
    })}
  </div>;
}

function GatherLight({from, to, centre, spread, colour, t, count=220}) {
  const p=progress(t,from,to);
  const power=Math.sin(Math.PI*p)**1.3;
  if (power<.008) return null;
  const bits=Array.from({length:count},(_,i)=>{
    const n=(i*137.508)%360*Math.PI/180;
    const hash=(v)=>{const a=Math.sin(v*91.531)*19387.127;return a-Math.floor(a);};
    const shift=hash(i+7);
    const radius=(.26+.74*shift)*spread;
    const curved=(1-p)*radius;
    const pathX=centre[0]+Math.cos(n+p*1.3)*curved+(hash(i+11)-.5)*spread*p;
    const pathY=centre[1]+Math.sin(n+p*1.3)*curved*.58+(hash(i+19)-.5)*32*p;
    return <circle key={i} cx={pathX} cy={pathY} r={.65+1.1*shift}
      opacity={power*(.17+.53*hash(i+29))} fill={i%7===0?'#fff2d6':colour}/>;
  });
  return <svg viewBox="0 0 1920 1080" style={{position:'absolute',inset:0,
    width:1920,height:1080,pointerEvents:'none'}}>{bits}</svg>;
}

function PhraseGroup({schedule,copy,t}) {
  const page=schedule.pages.find(({beat})=>t>=beat[0] && t<beat[3]);
  if (!page) return null;
  const {kind,lines,beat}=page, [start,ready,fade,leave]=beat;
  const incoming=progress(t,start,ready), outgoing=progress(t,fade,leave);
  const isQuote=kind==='saying';
  const [x,y]=page.anchor??schedule.anchor;
  const longest=Math.max(...lines.map(line=>line.length));
  const size=isQuote ? Math.min(100,1480/longest) : Math.min(page.sizeLimit??68,2220/longest);
  const active=(1-outgoing);
  const top=y+(1-incoming)*10-outgoing*5;
  return <div style={{position:'absolute',left:x,top,width:910,
    transform:'translate(-50%,-50%)',textAlign:'center',pointerEvents:'none',
    color:palette.cream,textShadow:'0 2px 5px #060c1c,0 0 16px #43446f38'}}>
    {isQuote && page===schedule.pages[0] && <div style={{...fontStyle('sans-medium',32),
      color:copy.colour,letterSpacing:'.29em',marginBottom:18,opacity:incoming*active}}>
      {copy.name.toUpperCase()}</div>}
    {lines.map((line,index)=><div key={line} style={{...fontStyle('serif-italic',size),
      lineHeight:1.13,whiteSpace:'nowrap'}}>
      {line.split(' ').map((word,j)=>{
        const delay=Math.min(.34,.07*j+.095*index);
        const form=progress(t,start+delay,ready);
        return <React.Fragment key={j}>{j>0?' ':''}<span style={{
          display:'inline-block',opacity:form*active,
          transform:`translateY(${(1-form)*(isQuote?9:5)}px)`}}>{word}</span></React.Fragment>;
      })}
    </div>)}
  </div>;
}

function Emblem({mark, path, t}) {
  const alpha=progress(t,...mark);
  if (!alpha || !path.length) return null;
  const right=path.findIndex((s)=>s[0]>=t);
  const before=path[right<1?0:right-1], after=path[right<0?path.length-1:right];
  const f=before[0]===after[0]?0:clamp((t-before[0])/(after[0]-before[0]));
  const [,x,y,h]=before.map((v,i)=>v+(after[i]-v)*f);
  return <Img src={staticFile('emblem.png')} style={{position:'absolute',left:x,top:y,height:h,
    transform:'translate(-50%,-50%)',opacity:alpha}}/>;
}

function Film(props) {
  const {width,height,fps}=useVideoConfig();
  const t=props.offset+useCurrentFrame()/fps;
  const close=props.campaignCue;
  const alpha=progress(t,close.enter,close.enter+close.rise);
  return <AbsoluteFill style={{overflow:'hidden'}}>
    <Typefaces/>
    {props.still && <Img src={staticFile(props.still)} style={{width,height}}/>}
    <div style={{position:'absolute',inset:0,width:1920,height:1080,transformOrigin:'0 0',
      transform:`scale(${width/1920},${height/1080})`}}>
      {props.words.map((entry)=><Bookend key={entry.id} entry={entry} t={t}/>)}
      <GatherLight from={7.1} to={10.4} centre={[960,510]} spread={490}
        colour="#f9c982" t={t} count={380}/>
      {props.expressions.map((schedule,i)=><PhraseGroup key={i}
        schedule={schedule} copy={props.copy[i]} t={t}/>)}
      <Emblem mark={props.mark} path={props.markPath} t={t}/>
      {alpha>0 && <div style={{position:'absolute',left:close.anchor[0],top:close.anchor[1],
        transform:`translate(-50%,${(1-alpha)*14}px)`,color:palette.ink,opacity:alpha,
        lineHeight:1.16,textAlign:'center',width:1150,...fontStyle('serif',close.size)}}>
        {props.campaign.map((line,i)=><div key={i}>{line}</div>)}
      </div>}
    </div>
  </AbsoluteFill>;
}

registerRoot(()=><Composition id="Song9" component={Film} width={1920} height={1080}
  fps={60} durationInFrames={17460} defaultProps={{width:1920,height:1080,fps:60,frames:17460,
    offset:0,words:[],expressions:[],copy:[],mark:[269,272],markPath:[],campaign:[],
    campaignCue:{anchor:[960,902],enter:273.4,rise:1.6,size:47}}}
  calculateMetadata={({props})=>({width:props.width,height:props.height,
    fps:props.fps,durationInFrames:props.frames})}/>);

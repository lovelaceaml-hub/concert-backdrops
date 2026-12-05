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
  const [handle] = useState(() => delayRender('Song 3 folio typefaces'));
  useEffect(() => {
    Promise.all(Object.values(fonts).map(([, family, weight, style]) =>
      document.fonts.load(`${style} ${weight} 36px ${family}`)))
      .then(() => continueRender(handle), (error) => {throw error;});
  }, [handle]);
  return <style>{Object.values(fonts).map(([file,family,weight,style]) =>
    `@font-face{font-family:${family};font-weight:${weight};font-style:${style};src:url('${staticFile(`type/${file}`)}') format('truetype')}`).join('\n')}</style>;
}


const colour = {name:'#ff0000',phrase:'#00ff00',body:'#0000ff'};
function Folio({name,content,main}) {
  const kind=content.kind??(main?'phrase':'example');
  const copy=content.copy??content;
  const phrase=kind==='phrase';
  const size=phrase?91:kind==='meaning'?68:74;
  return <AbsoluteFill style={{overflow:'hidden'}}>
    <Typefaces/>
    <div style={{position:'absolute',inset:0,width:1240,height:590,transformOrigin:'top left',transform:'scale(2)'}}>
      {phrase && <><div style={{position:'absolute',top:48,left:86,...fontStyle('sans-medium',59),
        letterSpacing:5,lineHeight:1.18,color:colour.name}}>{name.toUpperCase()}</div>
      <div style={{position:'absolute',top:143,left:86,width:200,height:3,background:colour.name}}/>
      <div style={{position:'absolute',top:136,left:296,color:colour.name,fontSize:28,lineHeight:1}}>⌁</div></>}
      <div style={{position:'absolute',top:phrase?178:151,left:86,right:86}}>
        <div style={{...fontStyle(phrase?'serif-bold-italic':'serif',size),lineHeight:1.13,
          color:phrase?colour.phrase:colour.body}}>{copy}</div>
      </div>
    </div>
  </AbsoluteFill>;
}
function TitleInk({entry}) {
  const {at,lines} = entry;
  const align=entry.align??'center';
  return <AbsoluteFill style={{overflow:'hidden'}}>
    <Typefaces/>
    <div style={{position:'absolute',inset:0,width:1920,height:1080,transformOrigin:'0 0',transform:'scale(2)'}}>
      <div style={{position:'absolute',width:1480,left:at[0],top:at[1],textAlign:align,
        transform:align==='center'?'translateX(-50%)':'none'}}>
        {lines.map((line,i) => {
          const color=palette[line.colour]??palette.cream;
          if (line.picture) return <Img key={i} src={staticFile('emblem.png')}
            style={{display:'block',height:line.height,margin:'0 auto'}}/>;
          if (line.rule) return <div key={i} style={{height:line.thick??2,width:line.rule,
            marginTop:line.space??0,marginLeft:'auto',marginRight:'auto',
            background:'linear-gradient(90deg,transparent,'+color+',transparent)'}}/>;
          return <div key={i} style={{...fontStyle(line.font,line.size),marginTop:line.space??0,
            color,lineHeight:line.leading??1.16,letterSpacing:(line.track??0)*line.size,
            whiteSpace:'nowrap',textShadow:glow(color)}}>{line.text}</div>;
        })}
      </div>
    </div>
  </AbsoluteFill>;
}
registerRoot(()=><>
  <Composition id="Song3Folio" component={Folio} width={2480} height={1180}
    fps={60} durationInFrames={1} defaultProps={{name:'',content:'',main:false}}/>
  <Composition id="Song3Title" component={TitleInk} width={3840} height={2160}
    fps={60} durationInFrames={1} defaultProps={{entry:{at:[960,360],lines:[]}}}/>
</>);

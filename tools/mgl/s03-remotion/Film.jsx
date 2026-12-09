import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Composition, Img, continueRender, delayRender, registerRoot, staticFile} from 'remotion';

const faces = {
  name: ['jost-latin-500-normal.ttf','normal',500,'#ff0000'],
  quote: ['cormorant-garamond-latin-600-italic.ttf','italic',600,'#00ff00'],
  meaning: ['cormorant-garamond-latin-500-normal.ttf','normal',500,'#0000ff'],
};

function Folio({kind, lines, size, leading, top, height}) {
  const [handle]=useState(()=>delayRender('Load the folio typeface'));
  const [file,style,weight,colour]=faces[kind];
  useEffect(()=>{
    document.fonts.load(`${style} ${weight} 80px Folio`).then(()=>continueRender(handle));
  },[handle,style,weight]);
  return <AbsoluteFill style={{background:'#000',overflow:'hidden'}}>
    <style>{`@font-face{font-family:Folio;src:url('${staticFile(`type/${file}`)}') format('truetype');font-style:${style};font-weight:${weight}}`}</style>
    <svg width="2480" height={height*2} viewBox={`0 0 1240 ${height}`}>
      {lines.map((line,i)=><text key={i} x="620" textAnchor="middle" y={top+size*.78+i*leading} fill={colour}
        fontFamily="Folio" fontSize={size} fontStyle={style} fontWeight={weight}>{line}</text>)}
      <g transform={`translate(518 ${height-46})`} stroke="#b30000" strokeWidth="2" fill="none">
        <path d="M0 0 H156 M163 0 Q187 -7 209 -7"/>
        {[0,1,2,3].map(i=><path key={i} transform={`translate(${163+13*i},${-i*2})`} d="M0 0 Q5 -10 17 -7 Q11 0 0 0 M5 0 Q12 7 23 2"/>)}
      </g>
    </svg>
  </AbsoluteFill>;
}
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
            style={{display:'block',height:line.height,margin:align==='center'?'0 auto':'0'}}/>;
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
    fps={60} durationInFrames={1} defaultProps={{kind:'quote',lines:[],size:100,leading:115,top:40,height:432}}/>
  <Composition id="Song3Title" component={TitleInk} width={3840} height={2160}
    fps={60} durationInFrames={1} defaultProps={{entry:{at:[960,360],lines:[]}}}/>
</>);

const readingScore = require('./thought-score.json');
const creamBookend = song.output.seconds === 234;
if (creamBookend) palette.ink = '#322436';
const bookends = song.words.filter((block) => !block.id.startsWith('corner')).map((block) => {
  if (!creamBookend || block.id !== 'card') return block;
  return {...block, lines: block.lines.map((line) => ({...line, colour: 'ink'}))};
});
const cues = readingScore.flatMap(([name, tint, beats]) => beats.map((beat, index) => ({
  name, tint, beat, index,
})));

function ReadingBeat({entry, t}) {
  const {name, tint, beat, index} = entry;
  const [start, end, x, y, fontSize, lines] = beat;
  const age = t - start;
  const fade = ease((t - end) / .44);
  const lit = ease(age / .74) * (1 - fade);
  const yaw = x < 800 ? -.65 : .55;
  const token = name + index;
  const lineStep = fontSize * 1.07;
  const leadSize = index === 0 ? 31 : 0;
  return <g transform={`translate(${x},${y}) skewY(${yaw})`}>
    <defs>
      <radialGradient id={token + '-mist'}>
        <stop stopColor="#10132b" stopOpacity=".61"/>
        <stop offset=".65" stopColor="#10132b" stopOpacity=".35"/>
        <stop offset="1" stopColor="#10132b" stopOpacity="0"/>
      </radialGradient>
      <linearGradient id={token + '-light'}>
        <stop stopColor={tint} stopOpacity="0"/>
        <stop offset=".5" stopColor={tint} stopOpacity=".7"/>
        <stop offset="1" stopColor={tint} stopOpacity="0"/>
      </linearGradient>
    </defs>
    <ellipse rx={Math.min(570, Math.max(...lines.map((line) => line.length * fontSize * .28)) + 115)}
      ry={fontSize * (lines.length === 1 ? 1.13 : 1.46)} fill={`url(#${token}-mist)`} opacity={lit}/>
    <path d={`M -152 ${fontSize * 1.2} Q -38 ${fontSize * 1.23}, 12 ${fontSize * 1.18} T 152 ${fontSize * 1.2}`}
      fill="none" stroke={`url(#${token}-light)`} strokeWidth=".9" opacity={lit * .7}/>
    {index === 0 && <Line id={token + '-name'} line={{text: name.toUpperCase(), size: leadSize,
      track: .2, colour: tint, font: 'sans-medium'}} x={0}
      y={-fontSize * 1.18} elapsed={age} rise={.55} opacity={1 - fade} distance={8}/>}
    {lines.map((text, j) =>
      <Line key={j} id={token + '-thought-' + j}
        line={{text, size: fontSize, colour: '#fff0d8', font: index <= 1 ? 'serif-bold-italic' : 'serif-bold'}}
        x={0} y={(j - (lines.length - 1) / 2) * lineStep}
        elapsed={age - .14 * j} rise={.50} spacing={.12} distance={10}
        opacity={1 - fade} accent={tint}/>)}
  </g>;
}

function ThoughtFilm({plate, plateOffset = 0}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [loaded, setLoaded] = useState(false);
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [handle] = useState(() => delayRender('Loading stage type'));
  useEffect(() => {
    Promise.all(Object.entries(fonts).map(async ([family, name]) => {
      const font = await new FontFace(family, `url("${staticFile(`type/${name}.ttf`)}")`).load();
      document.fonts.add(font);
    })).then(() => setLoaded(true)).catch(cancelRender);
  }, [cancelRender]);
  useEffect(() => { if (loaded) continueRender(handle); }, [loaded, continueRender, handle]);
  const t = (frame + plateOffset) / fps;
  const beating = cues.find(({beat}) => t >= beat[0] && t < beat[1] + .44);
  const closing = Math.min(song.words.find((block) => block.id === 'card').enter.t + 3.4,
    song.output.seconds - 15.9);
  return <AbsoluteFill style={{backgroundColor: '#090d21'}}>
    <OffthreadVideo muted src={staticFile(plate)} style={{width: '100%', height: '100%'}}/>
    {loaded && <svg style={{position:'absolute', width:'100%', height:'100%'}} viewBox="0 0 1920 1080">
      {bookends.map((block) => <Card key={block.id} block={block} t={t}/>)}
      {beating && <ReadingBeat key={beating.name + beating.index} entry={beating} t={t}/>}
      {t >= closing && <Line id="campaign-close" line={{text: campaign.closing_line, size: 35, font:'sans-medium',
        colour: creamBookend ? 'ink' : 'cream'}} x={960} y={954} elapsed={t - closing} rise={.7} distance={7}/>}
    </svg>}
  </AbsoluteFill>;
}
function ThoughtRoot() {
  return <Composition id="Song8" component={ThoughtFilm} width={1920} height={1080}
    fps={60} durationInFrames={13440} defaultProps={{plate:'plate.mp4'}}
    calculateMetadata={({props}) => ({width: props.width, height: props.height,
      fps: props.fps, durationInFrames: props.frames})}/>;
}
registerRoot(ThoughtRoot);

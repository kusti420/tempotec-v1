// Album playback keeps its own cursor. Only an ended event advances a station.
const names=['Hardstyle','Hardcore','Deutscher Krach','Mix']
function channel(name,tracks){
 return {name,tracks,current:null,position:0,recent:new Map(),artists:new Map()}
}
const radio={active:false,playing:false,current:null,audio:null,error:'',
 stations:names.map((name,i)=>channel(name,[0,1].map(n=>{
  const [title,artist,duration]=songs[(i+n)%songs.length]
  return {title,artist,duration}
 })))}
function sortFiles(files){
 const groups=names.map(name=>channel(name,[]))
 for(const file of files){
  if(!/\.(flac|mp3|wav|m4a|ogg|opus|aac)$/i.test(file.name))continue
  const dirs=file.webkitRelativePath.split('/').slice(0,-1)
  if(dirs.some(d=>d.startsWith('.')||d==='_rejected'))continue
  const normalized=dirs.map(d=>d.toLowerCase().replace(/[-_]+/g,' '))
  const group=groups.find(g=>normalized.includes(g.name.toLowerCase()))||groups[3]
  const parts=file.name.replace(/\.[^.]+$/,'').split(' - ')
  const artist=parts.length>1?parts.shift():dirs.at(-1)
  group.tracks.push({file,title:parts.join(' - '),artist})
 }
 return groups.filter(g=>g.tracks.length)
}
function drawTrack(c,now=Date.now()){
 const candidates=c.tracks.filter(t=>c.tracks.length===1||t!==c.current)
 const due=candidates.filter(t=>now-(c.recent.get(t)??-Infinity)>=43200000)
 const pool=due.length?due:candidates
 const fresh=pool.filter(t=>now-(c.artists.get(t.artist)??-Infinity)>=3600000)
 const choices=fresh.length?fresh:pool
 c.current=choices[Math.floor(Math.random()*choices.length)]
 c.recent.set(c.current,now)
 c.artists.set(c.current.artist,now)
 c.position=0
}
function releaseAudio(){
 const a=radio.audio
 if(!a)return
 radio.audio=null
 a.pause()
 radio.current.position=a.currentTime
 URL.revokeObjectURL(a.src)
 a.removeAttribute('src')
 a.load()
}
function radioVolume(){
 if(radio.audio)radio.audio.volume=(+$('volume').value/200)**2
}
function drawRadio(){
 const c=radio.current
 if(!c)return
 $('station').textContent=c.name
 $('song').textContent=radio.error||c.current.title
 $('song').title=c.current.title
 $('credit').textContent=c.current.artist
 $('air').textContent=c.current.file?'LOCAL':'DEMO'
 $('radioTime').textContent=time(Math.floor(radio.audio?.currentTime??c.position))
}
function advance(){
 releaseAudio()
 drawTrack(radio.current)
 syncRadio()
}
function syncRadio(){
 if(!radio.active||!local()||!radio.playing){
  releaseAudio()
  return
 }
 const c=radio.current
 radio.error=''
 drawRadio()
 if(!c.current.file||radio.audio)return
 const a=radio.audio=new Audio()
 radioVolume()
 a.onended=()=>{if(a===radio.audio)advance()}
 a.ontimeupdate=()=>{if(a===radio.audio)drawRadio()}
 function failed(){
  if(a!==radio.audio)return
  releaseAudio()
  radio.playing=false
  radio.error='Cannot play file'
  refresh()
  drawRadio()
 }
 a.onerror=failed
 a.src=URL.createObjectURL(c.current.file)
 if(c.position)a.currentTime=c.position
 a.play().catch(failed)
}
function tune(c){
 releaseAudio()
 radio.current=c
 if(!c.current)drawTrack(c)
 radio.active=radio.playing=true
 changeInput('microSD')
}
function navigate(d){
 if(!local())return
 if(!radio.active)return select(index+d)
 const all=radio.stations
 tune(all[(all.indexOf(radio.current)+d+all.length)%all.length])
}
function stationMenu(){
 for(const c of radio.stations)
  row(c.name,()=>tune(c),c.tracks[0].file?String(c.tracks.length):'Demo',c===radio.current)
 row('Choose music folder',()=>$('files').click())
 row('Music player',()=>{radio.active=false;closePage()})
}
$('files').onchange=e=>{
 const stations=sortFiles(e.target.files)
 e.target.value=''
 if(!stations.length){enter('No music');return}
 releaseAudio()
 radio.stations=stations
 radio.current=null
 radio.playing=radio.active=false
 refresh()
 render()
}
function bindVolume(id,d){
 const button=$(id)
 let timer,held=false
 button.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return
  button.setPointerCapture(e.pointerId)
  held=false
  timer=setTimeout(()=>{held=true;navigate(d)},600)
 }
 button.onpointercancel=button.onlostpointercapture=button.onpointerup=()=>clearTimeout(timer)
 button.oncontextmenu=e=>e.preventDefault()
 button.onclick=e=>{if(!held||!e.detail)step(d);held=false}
}
bindVolume('minus',-1)
bindVolume('plus',1)
document.addEventListener('keydown',e=>{
 if(page||!local()||e.repeat)return
 if(['MediaTrackNext','MediaTrackPrevious'].includes(e.key)){
  e.preventDefault()
  navigate(e.key==='MediaTrackNext'?1:-1)
 }
})

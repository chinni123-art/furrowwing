'use strict';
const $=id=>document.getElementById(id);
const all=q=>Array.from(document.querySelectorAll(q));
const fmt=(n,d=0)=>Number(n).toLocaleString('en-US',{maximumFractionDigits:d});
function save(name,content,type='text/csv'){
  const url=URL.createObjectURL(new Blob([content],{type:type+';charset=utf-8'}));
  const a=document.createElement('a'); a.href=url; a.download=name;
  document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
$('paper').onclick=()=>save('FurrowWing_Research.pdf',Uint8Array.from(atob(PAPER),x=>x.charCodeAt(0)),'application/pdf');
function menu(open){
  $('nav').classList.toggle('open',open);
  $('menu').setAttribute('aria-expanded',String(open));
}
$('menu').onclick=()=>menu(!$('nav').classList.contains('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape') menu(false);});
document.addEventListener('click',e=>{if(!e.target.closest('header')) menu(false);});
function header(){
  document.body.classList.toggle('top',window.scrollY<18);
}
function route(){
  const key=location.hash.slice(1);
  const page=['scan','irrigation','research','drone'].includes(key)?key:'overview';
  const home=page==='drone'||page==='overview';
  document.body.classList.toggle('home',home);
  $('overview').hidden=!home;
  all('.page').forEach(s=>s.hidden=s.id!==page);
  all('nav a').forEach(a=>a.hash==='#'+page?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
  menu(false);
  const y=page==='drone' ? $('drone').getBoundingClientRect().top+window.scrollY-$('nav').closest('header').offsetHeight : 0;
  window.scrollTo(0,y);
  header();
  if(key==='main') $('main').focus({preventScroll:true});
}
window.addEventListener('hashchange',route);
window.addEventListener('scroll',header,{passive:true});
all('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
  if(a.hash==='#main'){e.preventDefault();$('main').focus({preventScroll:true});window.scrollTo(0,0);return;}
  if(a.hash===location.hash){e.preventDefault();route();}
  menu(false);
}));
const pods=[
  ['thermal','Radiometric thermal','Compare leaf surface temperatures to find patches that may have lost evaporative cooling. Walk those rows with a soil probe.','Heat alone cannot measure soil moisture, identify the cause or set a water dose.'],
  ['rgb','Visible-light camera','Survey crop rows, fences and equipment on authorized land. Check for stand gaps, damaged lines, pooling and changes after repairs.','Color images show surface clues. They cannot measure canopy temperature or confirm root conditions.'],
  ['multispectral','Multispectral camera','Compare red and near-infrared reflectance over time to spot uneven canopy vigor. Match each change with an RGB pass and a ground visit.','Crop stage, soil exposure and lighting affect vegetation indices. They cannot identify a specific pest or nutrient deficiency.'],
  ['relay','Soil probe relay','Collect timestamped readings from compatible probes already buried at known depths. Pair them with a warm patch during the field visit.','The aircraft carries a receiver. It needs ground probes, calibration, geolocation and a tested radio link.']
];
let viewer=null, currentPod=0;
function setPod(i){
  currentPod=i;
  const [name,title,task,limit]=pods[i];
  $('partLabel').textContent='FW-01 / '+(i===2?'MULTI':name.toUpperCase());
  all('[data-pod]').forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  $('podDetail').innerHTML='<div class="podTitle"><img alt="'+title+' CAD detail" src="'+PODS[name]+'"><h3>'+title+'</h3></div><p><b>Intended use</b> · '+task+'</p><p><b>Limit</b> · '+limit+'</p>';
  $('fallback').src=PODS[name];
  if(viewer) viewer('pod',i);
}
all('[data-pod]').forEach((b,i)=>b.onclick=()=>setPod(i));
setPod(0);
mountViewer($('model'),MESH).then(fn=>{
  viewer=fn;fn('pod',currentPod);
  $('minus').onclick=()=>fn('zoom',.8);
  $('plus').onclick=()=>fn('zoom',1.25);
  function detach(on){
    $('explode').setAttribute('aria-pressed',String(on));$('explode').textContent=on?'Attach pod':'Detach pod';
    fn('explode',on);
  }
  $('explode').onclick=()=>detach($('explode').getAttribute('aria-pressed')!=='true');
  $('reset3d').onclick=()=>{detach(false);fn('reset');};
}).catch(()=>{
  $('model').hidden=true;$('fallback').hidden=false;$('explode').hidden=true;
  document.querySelector('.tools').hidden=true;
  $('viewHint').textContent='Pod detail · 3D view needs a modern browser';
});

// Scouting inputs and annotations stay in this tab's memory.
const fields=DB.samples.map(csv=>Field.analyze(Field.parse(csv),32,20));
const notes=[{},{},{},{}];
let source=0, field, zone, normalized=false;
const palette=[[23,33,74],[58,99,152],[67,173,172],[238,211,122],[246,124,67],[173,24,66]];
function drawMap(){
  const m=field, canvas=$('heat');
  canvas.height=m.rows;canvas.width=m.cols;
  const ctx=canvas.getContext('2d');
  const pix=ctx.createImageData(m.cols,m.rows);
  const data=(normalized?m.scores:m.grid).flat();
  const lo=normalized?0:Math.floor(Math.min(...data));
  const hi=normalized?1:Math.max(lo+1,Math.ceil(Math.max(...data)));
  // The sample temperature layers share one scale so widespread heat stays visible.
  const low=source<3&&!normalized?26:lo, high=source<3&&!normalized?37:hi;
  data.forEach((v,i)=>{
    const f=Math.min(5,Math.max(0,5*(v-low)/(high-low)));
    const k=Math.min(4,Math.floor(f));
    for(let j=0;j<3;j++) pix.data[i*4+j]=palette[k][j]+(palette[k+1][j]-palette[k][j])*(f-k);
    pix.data[i*4+3]=255;
  });
  ctx.putImageData(pix,0,0);
  $('cold').textContent=low+(normalized?'':' °C');$('hot').textContent=high+(normalized?'':' °C');
  $('temp').setAttribute('aria-pressed',String(!normalized));$('score').setAttribute('aria-pressed',String(normalized));
  $('score').disabled=!m.valid;
  $('map').style.aspectRatio=String(Math.max(.85,Math.min(2,m.cols/m.rows)));
  $('zones').replaceChildren();$('zoneSelect').replaceChildren();
  const condensed=Math.ceil(m.cols/10)>6||Math.ceil(m.rows/10)>7||m.cols%10>0||m.rows%10>0;
  m.zones.forEach(z=>{
    const el=document.createElement('button');el.className='zone'+(z.flag?' flag':'');
    el.style.cssText='top:'+100*z.y/m.rows+'%;left:'+100*z.x/m.cols+'%;width:'+100*z.w/m.cols+'%;height:'+100*z.h/m.rows+'%';
    el.setAttribute('aria-label',z.id+' · '+z.priority+' · '+z.mean.toFixed(1)+' °C');
    el.title=el.getAttribute('aria-label');
    if(!condensed) el.innerHTML='<span>'+z.id+'</span>';
    else if(z.flag) el.classList.add('marker');
    el.dataset.id=z.id;el.onclick=()=>pick(z);
    $('zones').append(el);
    $('zoneSelect').add(new Option(z.id+(z.flag?' •':''),z.id));
  });
  const count=m.zones.filter(z=>z.flag).length;
  $('mapNote').textContent=(m.valid?count+' of '+m.zones.length+' zones flagged for inspection. ':'All zones unscored. ')+(condensed?'Use the zone selector for small areas. ':'')+'Grid proportions adapt to the screen.';
  pick(zone);
}
function pick(z){
  zone=z;
  $('zoneName').textContent='Zone '+z.id;
  $('zoneSelect').value=z.id;
  all('.zone').forEach(el=>{
    el.setAttribute('aria-pressed',String(el.dataset.id===z.id));
    el.tabIndex=el.dataset.id===z.id?0:-1;
  });
  const flagged=z.flag, d=z.mean-field.air;
  const message=field.hold?'Verify the field and references before interpreting local scores.':
    flagged?'Compare root-zone moisture here and in a cooler row. Check for blocked emitters, broken hoses and exposed soil.':
    'Sample this zone as a comparison. A low score can still hide stress throughout the field.';
  $('readout').innerHTML='<span class="tag '+(flagged||field.hold?'alert':'')+'">'+(field.hold?'Whole field check':z.priority)+'</span>'+
   '<div class="zoneStats"><div><strong>'+z.mean.toFixed(1)+' °C</strong>Mean canopy</div><div><strong>'+(z.score===null?'N/A':z.score.toFixed(3))+'</strong>Heat score</div></div>'+
   '<div class="caption">'+(d>=0?'+':'')+d.toFixed(1)+' °C vs. air · '+fmt(z.area,4)+' m²</div><p>'+message+'</p>';
  const mark=notes[source][z.id];
  $('check').selectedIndex=mark?.index||0;$('note').value=mark?.note||'';
  countNotes();
}
function countNotes(){
  const count=Object.keys(notes[source]).length;
  $('logStatus').textContent=count+(count===1?' zone':' zones')+' with entries. Export before closing or reloading.';
}
function record(){
  if(!$('check').selectedIndex && !$('note').value.trim()) delete notes[source][zone.id];
  else notes[source][zone.id]={index:$('check').selectedIndex,observation:$('check').value,note:$('note').value};
  countNotes();
}
function selectGrid(n){
  source=n;field=fields[n];normalized=false;
  $('sample').value=String(n);
  $('gridOrigin').textContent=n<3?'Simulation':'Local data';
  $('fieldStats').textContent=field.rows+' × '+field.cols+' cells · '+(field.rows*field.cols*field.cell**2<1?'<0.0001':fmt(field.rows*field.cols*field.cell**2/1e4,5))+' ha · Air '+fmt(field.air,2)+' °C';
  $('warning').hidden=!field.hold;$('warning').textContent=field.hold;
  $('refs').textContent='Cool reference '+field.wet.toFixed(2)+' °C · Dry reference '+field.dry.toFixed(2)+' °C · Field median '+field.median.toFixed(2)+' °C';
  zone=field.zones.reduce((best,z)=>z.mean>best.mean?z:best);
  drawMap();
}
$('zones').onkeydown=e=>{
  const d={ArrowLeft:[-10,0],ArrowRight:[10,0],ArrowUp:[0,-10],ArrowDown:[0,10]}[e.key];
  if(!d) return;
  e.preventDefault();
  const target=field.zones.find(z=>z.x===zone.x+d[0]&&z.y===zone.y+d[1]);
  if(target){pick(target);document.querySelector('.zone[aria-pressed="true"]').focus({preventScroll:true});}
};
$('check').onchange=$('note').oninput=record;
$('sample').onchange=e=>selectGrid(+e.target.value);
$('zoneSelect').onchange=e=>pick(field.zones.find(z=>z.id===e.target.value));
$('temp').onclick=()=>{normalized=false;drawMap();};
$('score').onclick=()=>{normalized=true;drawMap();};
$('openInput').onclick=()=>{$('err').textContent='';$('importer').showModal();};
$('close').onclick=()=>$('importer').close();
$('template').onclick=()=>save('canopy.csv',DB.samples[0]);
$('uploadForm').onsubmit=async e=>{
  e.preventDefault();$('err').textContent='';
  try{
    const f=$('file').files[0];
    if(!f||f.size>2000000) throw Error('Choose a CSV of 2 MB or less.');
    const m=Field.analyze(Field.parse(await f.text()),$('air').valueAsNumber,$('cell').valueAsNumber);
    if(!$('importer').open) return;
    fields[3]=m;notes[3]={};
    if($('sample').options.length<4) $('sample').add(new Option('Imported grid','3'));
    selectGrid(3);$('importer').close();
  }catch(ex){$('err').textContent=ex.message;}
};
function csvText(rows){
  return rows.map(r=>r.map(v=>{
    if(typeof v==='string'&&/^[\s]*[=+@-]/.test(v)) v="'"+v;
    return '"'+String(v??'').replaceAll('"','""')+'"';
  }).join(',')).join('\r\n')+'\r\n';
}
$('export').onclick=()=>{
  const rows=[['source','grid_rows','grid_columns','cell_width_m','zone','row','column','area_m2','air_C','mean_canopy_C','score','local_flag','whole_field_hold','observation','note']];
  for(const z of field.zones){
    const n=notes[source][z.id];
    rows.push([source===3?'Imported':('Simulation / '+$('sample').selectedOptions[0].text),field.rows,field.cols,field.cell,z.id,z.y/10+1,z.x/10+1,
      +z.area.toFixed(6),field.air,+z.mean.toFixed(4),z.score===null?'':+z.score.toFixed(6),z.priority,
      field.hold||'None',n?.observation||'Unchecked',n?.note||'']);
  }
  save('FurrowWing-scout-'+(source===3?'local':'sample-'+(source+1))+'.csv',csvText(rows));
};
selectGrid(0);

// This table is computed by fieldpair.plan at build time.
function simulate(){
  const flow=+$('flow').value, delay=+$('delay').value, ready=$('ready').checked;
  const [soloA,shared,soloB,fuel,saved,percent,kwh,co2]=SCHEDULES[[flow,delay,+ready].join('/')];
  $('q').textContent=(flow/10).toFixed(1)+' L/s';$('b').textContent=(delay/2).toFixed(1)+' h';
  $('flow').setAttribute('aria-valuetext',$('q').textContent);$('delay').setAttribute('aria-valuetext',$('b').textContent);
  $('planName').textContent=shared?'Run together for '+fmt(shared,2)+' h':'Run separately';
  $('metrics').innerHTML='<div><strong>'+fuel.toFixed(2)+' L</strong>Loaded diesel</div><div><strong>'+saved.toFixed(2)+' L</strong>Saved vs. solo</div><div><strong>'+fmt(soloA+shared+soloB,2)+' h</strong>Total run time</div>';
  $('timeline').innerHTML=[['A',0,soloA+shared],['B',soloA,shared+soloB]].map(([name,start,length])=>
   '<div class="tracks '+(name==='B'?'alt':'')+'"><b>Pump '+name+'</b><div><i style="width:'+100*length/7+'%;margin-left:'+100*start/7+'%"></i></div></div>').join('')+
   '<div class="scale">'+Array.from({length:8},(_,h)=>'<span>'+h+'h</span>').join('')+'</div>';
  let why=!ready?'Equipment limits have not been verified.':delay===8?'B is cleared only when A finishes.':!shared?'The gain does not exceed the 0.25 L margin.':
    'B starts at hour '+fmt(soloA,3)+'. A finishes at hour '+fmt(soloA+shared,3)+'.';
  $('explanation').textContent=why+' Compared with 19.60 L running separately, the modeled reduction is '+percent.toFixed(1)+'%. The generator supplies '+fmt(kwh,1)+' kWh.';
}
for(const id of ['flow','delay','ready']) $(id).oninput=simulate;
$('restore').onclick=()=>{$('flow').value='100';$('delay').value='2';$('ready').checked=true;simulate();};
function water(){
  const inputs=['area','depth','eff'].map($);
  const v=Field.volume(...inputs.map(el=>el.valueAsNumber));
  $('volume').textContent=inputs.every(el=>el.validity.valid)&&v!==null?'Gross volume · '+(v>0&&v<.001?'<0.001':fmt(v,3))+' m³':'Check area, depth and efficiency.';
}
for(const id of ['area','depth','eff']) $(id).oninput=water;
simulate();water();

function region(){
 const state=DB.states.find(s=>s.code===$('state').value);
 const rank=1+DB.states.slice(1).filter(s=>+s.irrigated_acres>+state.irrigated_acres).length;
 const share=k=>(100*state[k]/state.any_method).toFixed(1)+'%';
 $('stateReport').innerHTML='<div class="facts">'+[['irrigated_acres','Irrigated acres'],['farms','Irrigating farms'],['water_acre_ft','Acre-feet applied'],['avg_acre_ft_per_acre','Acre-feet per acre']].map(([k,t])=>'<div><strong>'+fmt(state[k],1)+'</strong>'+t+'</div>').join('')+'</div>'+
  '<div class="tag">'+(state.code==='US'?'National estimate':'Rank '+rank+' of 50 by irrigated acres')+'</div>'+
  '<p>Of '+fmt(state.any_method)+' farms reporting how they decide when to irrigate, <b>'+share('crop_condition')+'</b> used crop condition and <b>'+share('soil_moisture_device')+'</b> used soil moisture devices.</p>';
}
function counties(){
 const key=$('measure').value, sorted=DB.counties.slice().sort((a,b)=>b[key]-a[key]);
 $('countyChart').innerHTML=sorted.map(c=>'<a class="county" target="_blank" rel="noopener" href="'+c.source_url+'"><span>'+c.county+'</span><i style="width:'+100*c[key]/sorted[0][key]+'%"></i><span>'+fmt(c[key])+'</span></a>').join('');
}
for(const s of DB.states) $('state').add(new Option(s.state,s.code));
$('state').value='TX';$('state').onchange=region;$('measure').onchange=counties;
$('downloadData').onclick=()=>save('FurrowWing-USDA-2023.csv',csvText([Object.keys(DB.states[0]),...DB.states.map(s=>Object.values(s))]));
region();counties();route();

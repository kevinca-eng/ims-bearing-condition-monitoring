"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($('data').textContent);
const {cases,model,costs}=data;
const money=x=>Math.round(x).toLocaleString('en-US');
const hr=x=>x.toFixed(1)+' h';
const set=(id,text)=>{$(id).textContent=text};
const lineName=x=>x==='2xBSF'?'2×BSF':x;
let active=0, graph;
function selectCase(index){
  active=index;
  for(const [i,b] of [...$('tabs').children].entries())b.setAttribute('aria-pressed',String(i===index));
  const c=cases[index];
  $('probe').max=c.values.length-1;
  set('metric',lineName(c.line)+' envelope · channel '+c.ch);
  set('clock','Test '+c.test+' has '+money(c.values.length)+' snapshots and '+c.gaps+
    ' acquisition gaps over 20 minutes. Each such interval contributes 10 minutes to the running clock. Baseline size: '+c.baseline+' snapshots.');
  const first=Math.min(...c.channels.filter(v=>v.index!==null).map(v=>v.index));
  const known=c.channels.find(v=>v.ch===c.ch);
  const tie=c.channels.filter(v=>v.index===first).map(v=>'B'+v.bearing+' / Ch '+v.ch).join(' and ');
  const finding=known.index===null?'The selected channel never triggered.':
    first!==known.index?tie+' triggered '+hr(c.hours[known.index]-c.hours[first])+' before the selected channel.':
    tie+' triggered first at '+hr(c.hours[first])+'.';
  set('localize',finding+' All housings share a shaft. A threshold crossing on its own cannot identify the damaged bearing.');
  $('race').innerHTML=c.channels.map(v=>{
    const time=v.index===null?null:c.hours[v.index];
    const pos=time===null?'':'<i class="dot" style="left:'+100*time/c.hours.at(-1)+'%"></i>';
    return '<div class="track '+(v.ch===c.ch?'sel':'')+'"><b>B'+v.bearing+' / Ch '+v.ch+
      '</b><span class="rail">'+pos+'</span><span>'+(time===null?'No alarm':hr(time))+'</span></div>';
  }).join('')+'<div class="track small"><span>Running time</span><span class="flex"><span>0</span><span>End</span></span><span>Hours</span></div>';
  refresh();
}
function setting(){return $('sigma').value+'/'+$('hits').value}
function refresh(){
  const c=cases[active], preset=setting(), [threshold,i]=c.settings[preset], roller=c.line==='2xBSF';
  const t=c.hours, end=t.at(-1), alt=preset!=='5/3', lead=i===null?null:end-t[i];
  $('reading').className=roller||alt?'warn':'';
  $('reading').innerHTML=i===null?'<b>No alarm</b><small>No qualifying streak before the last snapshot.</small>':
    '<b>'+hr(lead)+'</b> '+(roller?'from trigger to end · unconfirmed':alt?'from trigger to end · trial setting':'of warning before test end')+
    '<small>Alarm at '+hr(t[i])+' of '+hr(end)+' running time · '+hr(c.wall.at(-1)-c.wall[i])+' on the wall clock</small>';
  const entries=[['Threshold',threshold.toFixed(5)+' g'],['Expected frequency',c.theory.toFixed(1)+' Hz'],
    ['Original peak',c.spectrum?c.spectrum.hz.toFixed(1)+' Hz':'Unavailable'],
    ['Peak / noise floor',c.spectrum?c.spectrum.x_noise_floor.toFixed(1)+'×':'Unavailable']];
  $('detail').innerHTML=entries.map(([a,b])=>'<div><dt>'+a+'</dt><dd>'+b+'</dd></div>').join('');
  set('preset',alt?'Trial rule. Peak and diagnosis still refer to the original alarm.':'Original rule. Peak from the archived spectrum after the alarm.');
  const outer=c.line==='BPFO';
  set('interpret',roller?'Roller fault unresolved':outer?'Outer race supported':'Inner race needs sidebands');
  set('context',roller?'The early signal fades for over 100 hours. This trigger is excluded from the three warnings used for cost modelling.':
    outer?(c.test===2?'The peak and its harmonics support the outer-race diagnosis. This run was used to set the rule.':
    'Two housings triggered together under the original rule. The frequency supports the fault type, but cannot localise it by itself.'):
    'The weak peak alone is inconclusive. The final spectrum has sidebands spaced 33.7 and 33.8 Hz from the carrier.');
  $('jump').disabled=i===null;
  $('probe').value=i??t.length-1;
  plot();
}
function plot(){
  const c=cases[active], svg=$('plot'), t=c.hours, values=c.values;
  const [cut,i]=c.settings[setting()], end=t.at(-1);
  const W=svg.clientWidth,H=svg.clientHeight;
  const L=51,R=W-12,T=28,B=H-46;
  if(R<=L)return;
  const min=Math.floor(Math.log10(Math.min(...values,cut))),max=Math.ceil(Math.log10(Math.max(...values,cut)));
  const x=v=>L+(R-L)*v/end, y=v=>B-(B-T)*(Math.log10(v)-min)/(max-min);
  graph={x,y,L,R,T,B};
  const text=(px,py,str,col='#4b6172',anchor='middle')=>'<text x="'+px+'" y="'+py+'" fill="'+col+'" text-anchor="'+anchor+'" font-size="12">'+str+'</text>';
  const line=(u,v,a,b,col,dash='')=>'<line x1="'+u+'" x2="'+a+'" y1="'+v+'" y2="'+b+'" stroke="'+col+'" stroke-dasharray="'+dash+'"/>';
  let marks='<rect x="'+L+'" y="'+T+'" width="'+(x(t[c.baseline-1])-L)+'" height="'+(B-T)+'" fill="#e7eff4"/>';
  if(i!==null)marks+='<rect x="'+x(t[i])+'" y="'+T+'" width="'+(R-x(t[i]))+'" height="'+(B-T)+'" fill="#eaf7f2"/>';
  for(let j=min;j<=max;j++){
    const v=Math.pow(10,j);
    marks+=line(L,y(v),R,y(v),'#d0dee4')+text(L-7,y(v)+4,j<-4?'1e'+j:String(+v.toPrecision(1)),'#4b6172','end');
  }
  const ticks=W<450?4:7;
  for(let j=0;j<=ticks;j++){
    const h=end*j/ticks;
    marks+=text(x(h),B+17,h.toFixed(j===0?0:1),'#4b6172',j===0?'start':j===ticks?'end':'middle');
  }
  marks+=text((L+R)/2,H-6,'Running time (hours)');
  marks+='<polyline stroke="#145eb7" stroke-width="1.25" fill="none" stroke-linejoin="round" points="'+values.map((v,k)=>x(t[k]).toFixed(2)+','+y(v).toFixed(2)).join(' ')+'"/>';
  marks+=line(L,y(cut),R,y(cut),'#ad4b14','5 3');
  if(i!==null){
    const px=x(t[i]),near=px>R-126;
    marks+=line(px,T-5,px,B,'#007665','3 2')+text(px+(near?-4:4),16,'Alarm '+hr(t[i]),'#006357',near?'end':'start');
    marks+='<circle cx="'+px+'" cy="'+y(values[i])+'" r="4" fill="#007665" stroke="white"/>';
  }
  svg.innerHTML=marks+'<line id="guide" stroke="#17334b" opacity=".5"/><circle id="point" r="4.3" stroke="#fff" fill="#123d63"/>';
  svg.setAttribute('aria-label',$('metric').textContent+', '+$('reading').textContent);
  sample(false);
}
function sample(tip){
  if(!graph)return;
  const {x,y,L,R,T,B}=graph, c=cases[active], k=+$('probe').value;
  const t=c.hours[k],v=c.values[k],px=x(t),py=y(v);
  for(const [key,value] of Object.entries({x1:px,x2:px,y1:T,y2:B}))$('guide').setAttribute(key,value);
  $('point').setAttribute('cx',px);$('point').setAttribute('cy',py);
  const reading=t.toFixed(2)+' h · '+v.toPrecision(4)+' g';
  set('sample','Sample '+money(k+1)+' · '+reading);
  $('probe').setAttribute('aria-valuetext', $('sample').textContent);
  $('tip').hidden=!tip;
  if(tip){
    set('tip',reading);
    $('tip').style.left=Math.min(R-$('tip').offsetWidth,Math.max(0,px-65))+'px';
    $('tip').style.top=Math.max(T-10,py-39)+'px';
  }
}
$('plot').addEventListener('pointermove',e=>{
  if(!graph||e.pointerType==='touch')return;
  const {L,R}=graph, t=cases[active].hours;
  const h=(e.clientX-$('plot').getBoundingClientRect().left-L)/(R-L)*t.at(-1);
  let l=0,r=t.length-1;
  while(l<r){const m=(l+r)>>1;if(t[m]<h)l=m+1;else r=m}
  $('probe').value=l&&h-t[l-1]<t[l]-h?l-1:l; sample(true);
});
$('plot').addEventListener('pointerleave',()=>sample(false));
$('probe').oninput=()=>sample(false);
$('jump').onclick=()=>{$('probe').value=cases[active].settings[setting()][1];sample(false)};
$('reset').onclick=()=>{$('sigma').value=5;$('hits').value=3;refresh()};
$('sigma').onchange=$('hits').onchange=refresh;
cases.forEach((c,i)=>{
  const button=document.createElement('button');
  button.innerHTML='Test '+c.test+' · Bearing '+c.bearing+'<span>'+c.defect[0].toUpperCase()+c.defect.slice(1)+'</span>';
  button.onclick=()=>selectCase(i);$('tabs').appendChild(button);
});
selectCase(0);
new ResizeObserver(plot).observe($('graph'));
function economic(){
  const h=+$('response').value, mode=$('choice').selectedIndex;
  set('delay',hr(h));set('compare',h===54?'Return to 24 h':'Compare at 54 h');
  const scenario=model.scenario;
  set('basis',mode?'Each detected case draws one of the three reviewed times with equal probability.':
      'Each detected case draws a warning uniformly between '+hr(scenario.lead_time_min_h)+' and '+hr(scenario.lead_time_max_h)+'.');
  const names=['Run to failure','Fixed interval','Condition-based'];
  const values=[...model.policies.slice(0,2).map(p=>p.cost_per_year),costs[mode][h/2]];
  const win=values.indexOf(Math.min(...values));
  const top=Math.max(...costs.flat(),...values);
  $('bars').innerHTML=values.map((val,i)=>'<div class="flex"><span>'+names[i]+(i===win?' · lowest':'')+'</span><strong>'+money(val)+'</strong></div><i class="'+(i===win?'best':'')+'" style="width:'+100*val/top+'%"></i>').join('');
  const saving=100*(1-values[2]/values[0]);
  set('result',names[win]+' has the lowest simulated cost. Monitoring costs '+Math.abs(saving).toFixed(1)+'% '+(saving>0?'less':'more')+' than run to failure.');
  set('caveat','At '+h+' h, condition-based cost is '+money(costs[0][h/2])+' with uniform lead times and '+money(costs[1][h/2])+' when resampling the three warnings. These results depend on the assumed detection rate and costs.');
}
$('response').oninput=$('choice').onchange=economic;
$('compare').onclick=()=>{$('response').value=+$('response').value===54?24:54;economic()};
economic();
const s=model.scenario;
set('assumptions','Each policy uses '+money(model.simulation.cycles)+' simulated cycles. Weibull life has L10 '+money(s.l10_hours)+' h and shape '+s.weibull_shape+'. Planned and unplanned stops last '+s.planned_stop_h+' and '+s.unplanned_stop_h+' h. Including downtime, each costs '+money(model.derived.planned_replacement_total)+' and '+money(model.derived.unplanned_failure_total)+' units respectively. Annual monitoring and false alarm overhead is '+money(s.monitoring_cost_per_year+s.false_alarm_cost*s.false_alarms_per_year)+'. Detection is assumed at '+100*s.detection_probability+'% using three reviewed cases out of four. Their warning times are '+model.measured_lead_times_h.join(', ')+' h. The fixed replacement age is '+money(model.derived.best_fixed_interval_h)+' h.');
set('audit','The original rule matched '+data.count+' channel and indicator results, including channels that stayed below the alarm rule. Resetting unfinished streaks after acquisition gaps changed '+data.changed+' first alarms. These are consistency checks on saved features, not independent trials.');
$('download').onclick=()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([data.csv],{type:'text/csv'}));
  a.download='alarm_audit.csv';document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};

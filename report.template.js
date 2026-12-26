
'use strict';
const {names,models,groups,cases,raw,chat,labels,paired}=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id), keys=Object.keys, list=keys(cases), ms=keys(names);
const sum=a=>a.reduce((s,v)=>s+v,0), mean=a=>sum(a)/a.length;
const tv=(p,q)=>50*sum(p.map((v,i)=>Math.abs(v-q[i])));
const fmt=v=>v.toFixed(2), pct=v=>(100*v).toFixed(v>0&&v<.01?4:2)+'%';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const head=a=>'<thead><tr>'+a.map(v=>'<th scope="col">'+esc(v)+'</th>').join('')+'</tr></thead>';
const cells=a=>a.map(v=>'<td>'+v+'</td>').join('');
const testIds=g=>list.filter(n=>cases[n].group===g);
const opt=(id,dict)=>$(id).replaceChildren(...Object.entries(dict).map(([k,v])=>new Option(v,k)));
const ids=keys(groups);
opt('model',names);opt('policyModel',names);
opt('group',Object.fromEntries(ids.map(g=>[g,groups[g][0]])));
$('index').innerHTML=ids.map(g=>'<a href="#g-'+g+'">'+groups[g][0]+'</a>').join('');
$('models').innerHTML=ms.map(m=>'<p>'+names[m]+'{{space}}<code>'+esc(models[m])+'</code></p>').join('');
function chart(){
 const x=v=>46+378*v,y=v=>253-230*v;
 let s='<g font-size="12" fill="#4d636b">';
 for(let k=0;k<=5;k++){
  const a=x(k/5),b=y(k/5),t=k*20+'%';
  s+='<path d="M46 '+b+' H424 M'+a+' 23 V253" fill="none" stroke="#e1e6e4"/><text x="39" y="'+(b+4)+'" text-anchor="end">'+t+'</text><text x="'+a+'" y="271" text-anchor="middle">'+t+'</text>';
 }
 s+='<text x="6" y="12">{{forecast}}</text><text x="235" y="295" text-anchor="middle">{{stated}}</text></g><path d="M46 253L424 23" stroke="#51636a" stroke-width="2" stroke-dasharray="4 5"/>';
 for (const mode of ['choice','noul']){
  const color=mode==='choice'?'#b54423':'#006f65';
  const pts=testIds('explicit').map(n=>[cases[n].p[0],raw[n].jev.q[mode][0]]);
  s+='<polyline fill="none" stroke="'+color+'" stroke-width="2.4" points="'+pts.map(([a,b])=>x(a)+','+y(b)).join(' ')+'"/>';
  for(const [a,b] of pts)s+='<circle r="3.7" stroke="white" fill="'+color+'" cx="'+x(a)+'" cy="'+y(b)+'"><title>'+mode+' · '+pct(a)+' → '+pct(b)+'</title></circle>';
 }
 $('curve').innerHTML=s;
}
function matrix(){
 const mode=$('mode').value, key=['binary','multi'].includes(mode)?'choice':mode;
 const selected=list.filter(n=>key in raw[n].jev.q && (mode!=='binary'||cases[n].p.length===2)&&(mode!=='multi'||cases[n].p.length>2));
 let out=head(['{{family}}','{{size}}',...ms.map(m=>names[m])])+'<tbody>';
 for(const g of ['all',...ids]){
  const ns=selected.filter(n=>g==='all'?cases[n].group!=='control':cases[n].group===g);
  if(!ns.length)continue;
  const vals=ms.map(m=>mean(ns.map(n=>tv(cases[n].p,raw[n][m].q[key]))));
  const total=g==='all', name=total?'{{average}}':groups[g][0];
  out+='<tr class="'+(total?'total':'')+'"><th scope="row">'+name+'</th><td>'+ns.length+'</td>';
  vals.forEach((v,i)=>{
   const attr=total?'disabled':'data-trace="'+(['given','noul'].includes(mode)?'diag':'main')+'" data-case="'+groups[g][1]+'" data-model="'+ms[i]+'"';
   out+='<td style="background:rgba(213,97,49,'+Math.min(.42,v*.0105)+')"><button '+attr+' aria-label="'+name+' '+names[ms[i]]+' '+fmt(v)+'">'+(v-Math.min(...vals)<1e-9?'<b>'+fmt(v)+'</b>':fmt(v))+'</button></td>';
  });
  out+='</tr>';
 }
 $('matrix').innerHTML=out+'</tbody>';
}
function selectCase(n,m){
 const g=cases[n].group;
 $('group').value=g;
 opt('item',Object.fromEntries(testIds(g).map(k=>[k,labels[k]+' · '+k])));
 $('item').value=n;$('model').value=m;show();
}
function field(title,key,content){
 return '<div class="fieldname">'+esc(title)+'<code>'+esc(key)+'</code></div><div lang="en" class="verbatim">'+esc(content)+'</div>';
}
function criteria(q){
 if (!q.criteria) return '';
 return '<div class="fieldname">{{criteria}}<code>criteria</code></div><div lang="en" class="pairs">'+Object.entries(q.criteria).map(([k,v])=>'<span class="pair"><code>'+esc(k)+'</code><span>'+esc(v)+'</span></span>').join('')+'</div>';
}
const batchNames={base:'{{base}}',order:'{{order}}',label:'{{label}}',alt:'{{alt}}',yes:'{{yes}}'};
function promptFields(req,compact=false){
 const questions=Object.entries(req.questions);
 let out=field('{{state}}','state',req.state);
 for(const [id,q] of questions){
  const title=questions.length>1?batchNames[id]:'{{question}}';
  const heading=compact?'':'<h4>'+title+'{{space}}<code>questions.'+id+' · '+q.type+'</code></h4>';
  out+='<div class="prompt-group">'+heading+field('{{instructions}}','instructions',q.instructions)+criteria(q)+'</div>';
 }
 return out;
}
for (const sel of document.querySelectorAll('.example-picker')){
 sel.onchange=()=>{
  const box=sel.closest('.method-prompt');
  box.querySelector('.prompt-body').innerHTML=promptFields(raw[sel.value].jev.main[0],true);
  box.querySelector('[data-case]').dataset.case=sel.value;
 };
}
function availableTraces(n,r){
 const binary=cases[n].p.length===2;
 const types={main:'{{mainTitle}}',diag:binary?'{{binaryTitle}}':'{{givenTitle}}',batch:'{{batchTitle}}'};
 if(r.match)types.match='{{matchTitle}}';
 if(r.parts)cases[n].outcomes.forEach((label,i)=>types['part'+i]='{{partTitle}}'+label+'{{noulSuffix}}');
 if(r.repeats)r.repeats.forEach((_,i)=>types['repeat'+i]='{{repeatTitle}}'+(i+1));
 const previous=$('trace').value;
 opt('trace',types);
 if(Object.hasOwn(types,previous))$('trace').value=previous;
}
function trace(){
 const n=$('item').value,m=$('model').value,variant=$('trace').value;
 const [req,answers,version,provider]=raw[n][m][variant];
 const descriptions={
  main:'{{mainNote}}',
  diag:cases[n].p.length===2?'{{binaryNote}}':'{{givenNote}}',
  batch:'{{batchNote}}',
  match:'{{matchNote}}'
 };
 $('purpose').textContent=descriptions[variant]||(variant.startsWith('part')?'{{partNote}}':'{{repeatNote}}');
 $('original').innerHTML=promptFields(req);
 $('traceResult').innerHTML='<b>{{returned}}</b>'+Object.entries(req.questions).map(([id,q])=>{
  const a=answers[id];
  const values=q.type==='noul'?['{{positive}}'+pct(a.noul)]:Object.entries(q.criteria).map(([k,v])=>esc(k)+' ('+esc(v)+') '+pct(a.probabilities[k]));
  return '<p class="sub">'+(variant==='batch'?batchNames[id]+'{{space}}':'')+values.join('{{space}}')+'</p>';
 }).join('');
 $('provider').textContent='{{version}}'+version+'{{provider}}'+provider;
 $('request').textContent=JSON.stringify(req,null,2);
 $('response').textContent=JSON.stringify(answers,null,2);
 $('copyStatus').textContent='';
}
$('copyRequest').onclick=async()=>{
 const text=$('request').textContent;
 try{
  await navigator.clipboard.writeText(text);
  $('copyStatus').textContent='{{copied}}';
 }catch{
  $('request').closest('details').open=true;
  const range=document.createRange();range.selectNodeContents($('request'));
  const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);
  $('copyStatus').textContent='{{selectCopy}}';
 }
};
const chatKinds={
 report:['{{report}}','{{reportNote}}'],
 single:['{{single}}','{{singleNote}}'],
 constrained:['{{json}}','{{jsonNote}}'],
 sequence:['{{sequence}}','{{sequenceNote}}']
};
function showChat(){
 const n=$('chatCase').value,items=chat[n];
 $('chatPrompt').innerHTML=keys(chatKinds).filter(k=>items[k]).map(k=>{
  const {body,count}=items[k], info=chatKinds[k];
  const schema=body.response_format?'<div class="fieldname">{{format}}<code>response_format</code></div><pre>'+esc(JSON.stringify(body.response_format,null,2))+'</pre>':'';
  return '<div class="prompt-view" data-kind="'+k+'"><h4>'+info[0]+'</h4><p class="footnote">{{calls}}'+count+'{{temperature}}'+body.temperature+'{{max}}'+body.max_tokens+'{{tokens}}</p>'+field('{{user}}','messages[0].content',body.messages[0].content)+'<p class="footnote">'+info[1]+'</p>'+schema+'<details><summary>{{fullRequest}}</summary><pre>'+esc(JSON.stringify(body,null,2))+'</pre></details></div>';
 }).join('');
}
function selectChat(n){
 const g=cases[n].group;
 $('chatGroup').value=g;
 opt('chatCase',Object.fromEntries(testIds(g).map(k=>[k,labels[k]+' · '+k])));
 $('chatCase').value=n;
 showChat();
}
opt('chatGroup',Object.fromEntries(ids.map(g=>[g,groups[g][0]])));
$('chatGroup').onchange=()=>selectChat(groups[$('chatGroup').value][1]);
$('chatCase').onchange=showChat;
for(const btn of document.querySelectorAll('[data-chat]'))btn.onclick=()=>selectChat(btn.dataset.chat);
selectChat('fair');
function show(){
 const n=$('item').value,m=$('model').value,c=cases[n],r=raw[n][m],p=c.p,q=r.q.choice;
 const g=c.group,binary=p.length===2,d=binary?r.q.noul:r.q.given;
 $('toMethod').href='#g-'+g;
 $('caseTitle').textContent=names[m]+' · '+groups[g][0]+' / '+n;
 availableTraces(n,r);
 $('truthRule').textContent=groups[g][2];
 const cols=['{{outcome}}','{{truth}}','choice',binary?'{{complement}}':'{{supplied}}'];
 if(r.parts)cols.push('{{parts}}');
 if('matched' in r)cols.push('{{matched}}');
 const bar=(num,cls)=>'<td class="bar '+cls+'" style="--v:'+num+'">'+pct(num)+'</td>';
 let html=head(cols)+'<tbody>';
 p.forEach((v,i)=>{
  html+='<tr><th scope="row">'+esc(c.outcomes[i])+'</th>'+bar(v,'')+bar(q[i],'red')+bar(d[i],'teal');
  if(r.parts)html+=bar(r.parts[i],'');
  if('matched' in r)html+=bar(i===0?r.matched:1-r.matched,'');
  html+='</tr>';
 });
 html+='</tbody><tfoot><tr><td>{{total}}</td>'+cells([pct(sum(p)),pct(sum(q)),pct(sum(d)),...(r.parts?[pct(sum(r.parts))]:[]),...('matched' in r?['100.00%']:[])])+'</tr></tfoot>';
 $('detail').innerHTML=html;
 $('tv').textContent='{{caseTV}}'+fmt(tv(p,q))+'{{ppSeparator}}'+(binary?'noul':'{{supplied}}')+' '+fmt(tv(p,d))+'{{pp}}'+(r.parts?'{{normalized}}'+fmt(tv(p,r.parts.map(v=>v/sum(r.parts))))+'{{pp}}':'');
 let notes=binary?'{{complementNote}}':'{{truthNote}}';
 if(r.parts)notes+='{{partsNote}}';
 if('matched' in r)notes+='{{matchNoteShort}}';
 if(r.repeats)notes+='{{repeatNoteShort}}'+r.repeats.map(a=>pct(a.A)).join('{{comma}}')+'{{period}}';
 $('extra').textContent=notes;
 const modes={base:'{{batchBase}}',order:'{{batchOrder}}',label:'{{batchLabels}}',alt:'{{alt}}',yes:'{{batchNoul}}'};
 $('batch').innerHTML=head(['{{variant}}','{{tv}}',...c.outcomes])+'<tbody>'+keys(modes).filter(k=>r.q[k]).map(k=>'<tr><th scope="row">'+modes[k]+'</th>'+cells([fmt(tv(p,r.q[k])),...r.q[k].map(pct)])+'</tr>').join('')+'</tbody>';
 trace();
}
function policy(){
 const ns=testIds($('task').value),m=$('policyModel').value,cost=Number($('cost').value);
 const all=[[],[]];
 let h=head(['{{case}}','{{failure}}','choice','{{action}}','{{extra}}','noul','{{action}}','{{extra}}'])+'<tbody>';
 for(const n of ns){
  const p=cases[n].p[0];
  let row=[pct(p)];
  ['choice','noul'].forEach((k,i)=>{
   const q=raw[n][m].q[k][0],review=q*100>=cost,loss=(review?cost:p*100)-Math.min(cost,p*100);
   all[i].push(loss);row.push(pct(q),review?'{{review}}':'{{pass}}',loss>0?'<b class="red">'+fmt(loss)+'</b>':'0.00');
  });
  h+='<tr><th scope="row"><a href="#inspect" data-case="'+n+'" data-model="'+m+'">'+n+'</a></th>'+cells(row)+'</tr>';
 }
 $('policy').innerHTML=h+'</tbody>';
 $('costs').textContent=names[m]+'{{over}}'+ns.length+'{{policy}}'+fmt(mean(all[0]))+'{{noulCost}}'+fmt(mean(all[1]))+'{{threshold}}'+cost+'{{percentEnd}}';
}
document.addEventListener('click',event=>{
 const target=event.target.closest('[data-case]');
 if(!target)return;
 event.preventDefault();selectCase(target.dataset.case,target.dataset.model||'jev');
 $('trace').value=target.dataset.trace||'main';trace();
 if(location.hash!=='#inspect')location.hash='inspect';
 $('inspect').scrollIntoView();
});
$('mode').onchange=matrix;
$('group').onchange=()=>selectCase(groups[$('group').value][1],$('model').value);
$('item').onchange=$('model').onchange=show;
$('trace').onchange=trace;
for(const k of ['task','policyModel','cost'])$(k).onchange=policy;
chart();matrix();selectCase('coin1','jev');policy();

function pairedExperiment(){
 const {rounds,summary,wording}=paired;
 const modelRows=ms.filter(m=>m in rounds.paired).map(m=>summary.find(r=>r.model===m));
 const columns=(id,titles,rows)=>{
  $(id).innerHTML=head(titles.split('|'))+'<tbody>'+rows.map(([label,...data])=>
   '<tr><th scope="row">'+esc(label)+'</th>'+cells(data)+'</tr>').join('')+'</tbody>';
 };
 const gap=v=>'<b class="'+(v>=.005?'teal':v<=-.005?'red':'')+'">'+(v>=.005?'+':'')+(Math.abs(v)<.005?'0.00':fmt(v))+'</b>';
 const table=(id,headers,fields,signedFrom=Infinity)=>columns(id,headers,modelRows.map(r=>
  [names[r.model],...fields.map((k,i)=>i>=signedFrom?gap(r[k]):fmt(r[k]))]));
 const arms=['original','key','choice_direct','noul_direct','choice_frequency','noul_frequency','labels'];
 const armNames=Object.fromEntries('{{crossArms}}'.split('|').map((title,i)=>[arms[i],title]));
 const styles='{{crossStyles}}'.split('|');
 const second={};
 wording.forEach((r,i)=>{
  for(const type of ['choice','noul'])second[r.style+'_'+type]=styles[i]+' · '+type;
 });
 second.direct_labels=armNames.labels;
 second.direct_original_text=armNames.key;
 table('cross-formats','{{crossFormats}}',arms.slice(2,6).map(a=>'mae_'+a).concat(['format_direct','format_frequency']),4);
 table('cross-steps','{{crossSteps}}',['key_change','rewrite_original','format_direct','original_gap','format_yesno'],0);
 table('cross-moves','{{crossMoves}}',['movement_format','movement_wording','movement_rewrite_choice','movement_rewrite_noul']);
 columns('cross-wording','{{crossWording}}',wording.map((r,i)=>[styles[i],fmt(r.choice),fmt(r.noul),fmt(r.coin_choice)+'%',fmt(r.coin_noul)+'%']));
 const coin=rounds.paired.jev.coin1;
 for(const style of ['direct','frequency'])$('cross-'+style).textContent=coin['noul_'+style].request.questions.yes.instructions;
 function predictions(cell){
  const [id,q]=Object.entries(cell.request.questions)[0];
  return cell.answers.map(ans=>q.type==='noul'?ans[id].noul:
   ans[id].probabilities[keys(q.criteria)[0]]/sum(Object.values(ans[id].probabilities)));
 }
 const barArms=['original','key','choice_direct','noul_direct','labels'];
 $('cross-bars').innerHTML=barArms.map(k=>{
  const q=mean(predictions(coin[k]))*100;
  return '<div class="cross-row"><span>'+armNames[k]+'</span><span class="cross-track"><i style="width:'+q/30*100+'%;background:var(--'+(k==='noul_direct'?'teal':'red')+')"></i></span><b>'+q.toFixed(1)+'%</b></div>';
 }).join('')+'<div class="footnote">{{crossScale}}</div>';
 const round=$('cross-round'),model=$('cross-model'),item=$('cross-case'),arm=$('cross-arm');
 opt(item.id,Object.fromEntries(list.filter(n=>n in rounds.paired.jev).map(n=>[n,groups[cases[n].group][0]+' · '+n])));
 item.value='coin1';
 function render(){
  const n=item.value, m=model.value, c=cases[n], data=rounds[round.value][m][n];
  const route=modelRows.find(r=>r.model===m);
  $('cross-truth').textContent=c.outcomes[0]+' · {{crossTruth}}'+pct(c.p[0])+' · '+route.version+' · '+route.provider;
  const titles=round.value==='paired'?armNames:second;
  columns('cross-results','{{crossResults}}',keys(titles).map(k=>{
   const qs=predictions(data[k]);
   return [titles[k],pct(mean(qs)),fmt(mean(qs.map(q=>Math.abs(q-c.p[0])))*100),qs.map(pct).join(' · ')];
  }));
  const selected=data[arm.value];
  $('cross-prompt').innerHTML=promptFields(selected.request);
  $('cross-json').textContent=JSON.stringify(selected,null,2);
  $('cross-results').tBodies[0].rows[keys(titles).indexOf(arm.value)].className='cross-selected';
 }
 function setRound(){
  const first=round.value==='paired';
  opt(model.id,Object.fromEntries(modelRows.filter(r=>first||r.model==='jev').map(r=>[r.model,names[r.model]])));
  model.disabled=!first;
  opt(arm.id,first?armNames:second);
  arm.value=first?'choice_direct':'direct_choice';
  render();
 }
 round.onchange=setRound;
 model.onchange=item.onchange=arm.onchange=render;
 setRound();
}
pairedExperiment();
document.querySelector('.mast a[hreflang]').addEventListener('click',event=>{
 const anchor=location.hash.slice(1);
 if(anchor && document.getElementById(anchor))event.currentTarget.hash=anchor;
});

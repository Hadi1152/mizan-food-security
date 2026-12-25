// العوامل المناخية: يمينًا قوة ارتباط كل عامل، ويسارًا مواسم العامل المختار نقطةً نقطة. النقر على عامل يحرّك النقاط.
const calm=matchMedia('(prefers-reduced-motion:reduce)'),ease=t=>1-Math.pow(1-t,3),mix=(a,b,t)=>a+(b-a)*t;
const esc=s=>String(s).replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
const sign=(v,d=2)=>(v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(d),num=t=>`<span class="n">${t}</span>`;
const nice=(lo,hi)=>{const raw=(hi-lo)/4||1,p=10**Math.floor(Math.log10(raw)),s=[1,2,2.5,5,10].map(k=>k*p).find(k=>k>=raw),o=[];for(let v=Math.ceil(lo/s)*s;v<=hi+1e-9;v+=s)o.push(+v.toPrecision(12));return o};

export default function({data:D,parentElement}){
  const box=parentElement.querySelector('.box'),S=box._s||(box._s={bars:{},dots:null});
  if(!D.rows.some(r=>r.id===S.pick))S.pick=D.rows[0].id;
  const N=D.rows.length,RH=60,H=N*RH+58,row=()=>D.rows.find(r=>r.id===S.pick),clear=r=>r.low>0||r.high<0;
  box.innerHTML='<div class="two"><div class="plot l" style="direction:ltr"></div><div class="r"><p class="head"></p><p class="say"></p><div class="plot s"><div class="tip"></div></div></div></div>';
  const left=box.querySelector('.l'),side=box.querySelector('.s'),head=box.querySelector('.head'),say=box.querySelector('.say'),tip=box.querySelector('.tip');
  let raf;

  function bars(e){
    const W=Math.max(280,left.clientWidth),X=v=>22+(v+1)/2*(W-44);
    let o=[-1,-.5,0,.5,1].map(v=>`<line x1="${X(v)}" x2="${X(v)}" y1="6" y2="${H-50}" stroke="${v?'#E3E8E0':'#94A399'}" stroke-width="${v?1:1.6}"/><text class="t" x="${X(v)}" y="${H-32}" text-anchor="middle">${v?sign(v,1):'0'}</text>`).join('')
      +`<text x="${X(-1)}" y="${H-10}" font-size="13" style="font-size:13px;fill:#5B6B62">← إنتاجية أقل</text><text x="${X(1)}" y="${H-10}" text-anchor="end" style="font-size:13px;fill:#5B6B62">إنتاجية أعلى →</text>`;
    const now={};
    D.rows.forEach((r,i)=>{
      const w=S.bars[r.id]||{r:0,low:0,high:0,i},v={r:mix(w.r,r.r,e),low:mix(w.low,r.low,e),high:mix(w.high,r.high,e),i:mix(w.i,i,e)};now[r.id]=v;
      const y=v.i*RH,c=r.color,ok=clear(r);
      o+=`<g class="row ${r.id===S.pick?'on':''}" data-r="${r.id}" tabindex="0" role="button" aria-label="${esc(r.name)} ${sign(r.r)}"><rect class="bg" x="2" y="${y+3}" width="${W-4}" height="${RH-6}" rx="10"/>
<text class="nm" x="${W-14}" y="${y+22}" text-anchor="end">${esc(r.name)}</text><text class="e" x="14" y="${y+23}">${sign(v.r)}</text>
<rect x="${X(v.low)}" y="${y+33}" width="${Math.max(0,X(v.high)-X(v.low))}" height="12" rx="6" fill="${c}" opacity="${ok?.3:.14}"/>
<line x1="${X(0)}" x2="${X(v.r)}" y1="${y+39}" y2="${y+39}" stroke="${c}" stroke-width="4" stroke-linecap="round" opacity="${ok?1:.45}"/>
<circle cx="${X(v.r)}" cy="${y+39}" r="7.5" fill="${ok?c:'#fff'}" stroke="${ok?'#fff':c}" stroke-width="2.4"/></g>`});
    left.innerHTML=`<svg viewBox="0 0 ${W} ${H}" height="${H}" style="cursor:default" role="group" aria-label="ارتباط العوامل المناخية بالإنتاجية">${o}</svg>`;
    S.shownBars=now;
  }
  function fit(){                      // خط المربعات الصغرى على المواسم المعروضة
    const p=D.points.filter(q=>q.in),x=p.map(q=>q[S.pick]),y=p.map(q=>q.y),mx=x.reduce((a,b)=>a+b)/x.length,my=y.reduce((a,b)=>a+b)/y.length;
    let a=0,b=0;x.forEach((v,i)=>{a+=(v-mx)*(y[i]-my);b+=(v-mx)**2});return{k:a/b,c:my-a/b*mx,lo:Math.min(...x),hi:Math.max(...x)};
  }
  const SH=Math.max(290,H-112);
  function target(){
    const W=Math.max(260,side.clientWidth),v=D.points.map(q=>q[S.pick]),pad=(Math.max(...v)-Math.min(...v))*.06,lo=Math.min(...v)-pad,hi=Math.max(...v)+pad,ys=D.points.map(q=>q.y),yh=Math.max(...ys)*1.08;
    return{W,lo,hi,yh,X:u=>44+(u-lo)/(hi-lo)*(W-58),Y:u=>SH-46-u/yh*(SH-62)};
  }
  function dots(e){
    const t=target(),f=fit(),c=row().color,was=S.dots;
    const line=[t.X(f.lo),t.Y(f.c+f.k*f.lo),t.X(f.hi),t.Y(f.c+f.k*f.hi)],L=was?line.map((v,i)=>mix(was.line[i],v,e)):[line[0],mix((line[1]+line[3])/2,line[1],e),line[2],mix((line[1]+line[3])/2,line[3],e)];
    const xs=D.points.map((q,i)=>was?mix(was.xs[i],t.X(q[S.pick]),e):t.X(q[S.pick])),ys=D.points.map(q=>was?t.Y(q.y):mix(t.Y(0),t.Y(q.y),e));
    side.querySelector('svg')?.remove();
    side.insertAdjacentHTML('afterbegin',`<svg viewBox="0 0 ${t.W} ${SH}" height="${SH}" style="cursor:default" role="img" aria-label="المواسم بحسب ${esc(row().name)} والإنتاجية">${nice(0,t.yh).map(v=>`<line x1="44" x2="${t.W-14}" y1="${t.Y(v)}" y2="${t.Y(v)}" stroke="#E3E8E0"/><text class="t" x="36" y="${t.Y(v)+4}" text-anchor="end">${v}</text>`).join('')}${nice(t.lo,t.hi).map(v=>`<text class="t" x="${t.X(v)}" y="${SH-26}" text-anchor="middle">${v}</text>`).join('')}<text x="${(t.W+30)/2}" y="${SH-5}" text-anchor="middle" style="font-size:13px;fill:#5B6B62">${esc(row().axis)}</text>
<line x1="${L[0]}" y1="${L[1]}" x2="${L[2]}" y2="${L[3]}" stroke="${c}" stroke-width="3" stroke-linecap="round" stroke-dasharray="${clear(row())?'':'7 6'}"/>${D.points.map((q,i)=>`<circle class="dot" data-i="${i}" cx="${xs[i]}" cy="${ys[i]}" r="${q.in?6:4}" fill="${c}" fill-opacity="${q.in?.72:.12}" stroke="#fff" stroke-width="1.2"/>`).join('')}</svg>`);
    S.now={xs,line:L};
  }
  function words(){
    const r=row(),ok=clear(r),up=r.r>0;head.textContent=`${r.name} والإنتاجية`;
    say.innerHTML=`${num(`r = ${sign(r.r)}`)}، والمدى ${num(`${sign(r.low)} – ${sign(r.high)}`)} على ${r.n} موسمًا. ${ok?`<b>كلما زاد هذا العامل، كانت الإنتاجية ${up?'أعلى':'أقل'} غالبًا</b>، ويفسّر وحده نحو ${num((r.r*r.r*100).toFixed(0)+'%')} من تباينها.`:'<b>المدى يقطع الصفر</b>، فلا نستطيع أن نجزم بوجود ارتباط.'}`;
  }
  function animate(what,time){
    cancelAnimationFrame(raf);const t0=performance.now();time=calm.matches?0:time;
    const step=now=>{const k=time?Math.min(1,Math.max(0,(now-t0)/time)):1,e=ease(k);what(e);if(k<1)raf=requestAnimationFrame(step);else{S.bars=S.shownBars;S.dots=S.now}};step(t0);
  }
  function pick(id){if(id===S.pick)return;S.pick=id;S.dots=S.now;S.bars=S.shownBars;words();animate(e=>{bars(e);dots(e)},650)}
  left.onclick=e=>{const g=e.target.closest('[data-r]');g&&pick(g.dataset.r)};
  left.onkeydown=e=>{const g=e.target.closest('[data-r]');if(g&&(e.key==='Enter'||e.key===' ')){e.preventDefault();const id=g.dataset.r;pick(id);left.querySelector(`[data-r="${id}"]`).focus()}};
  side.onpointermove=e=>{const c=e.target.closest('.dot');tip.style.opacity=c?1:0;if(!c)return;const q=D.points[c.dataset.i],x=+c.getAttribute('cx'),y=+c.getAttribute('cy');
    tip.innerHTML=`<b>موسم ${q.year}</b><div><span>${esc(row().name)}</span><em>${q[S.pick].toFixed(row().digits)}</em></div><div><span>الإنتاجية (طن لكل هكتار)</span><em>${q.y.toFixed(2)}</em></div>${q.in?'':'<small>خارج الفترة المختارة</small>'}`;
    const k=side.clientWidth/target().W,w=tip.offsetWidth;tip.style.transform=`translate(${Math.min(Math.max(0,x*k-w/2),side.clientWidth-w)}px,${y>110?y-tip.offsetHeight-14:y+16}px)`};
  side.onpointerleave=()=>tip.style.opacity=0;
  words();animate(e=>{bars(e);dots(e)},S.ready?650:1200);S.ready=true;
  S.watch&&S.watch.disconnect();let width=left.clientWidth;
  S.watch=new ResizeObserver(()=>{if(Math.abs(left.clientWidth-width)>2&&left.clientWidth){width=left.clientWidth;S.dots=null;bars(1);dots(1);S.dots=S.now}});S.watch.observe(left);
  return()=>{cancelAnimationFrame(raf);S.watch&&S.watch.disconnect()};
}

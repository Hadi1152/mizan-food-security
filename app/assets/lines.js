// رسم خطي متحرك مكتوب يدويًا (SVG بلا مكتبات). البيانات كلها تأتي من Python، ولا يُحسب هنا أي رقم جديد.
const NS='http://www.w3.org/2000/svg',calm=matchMedia('(prefers-reduced-motion:reduce)');
const ease=t=>1-Math.pow(1-t,3),mix=(a,b,t)=>a+(b-a)*t;
const esc=s=>String(s).replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
const make=(tag,at,to)=>{const e=document.createElementNS(NS,tag);for(const k in at)e.setAttribute(k,at[k]);to&&to.append(e);return e};
const mark=s=>s.dots?`<circle cx="13" cy="6" r="4" fill="none" stroke="${s.color}" stroke-width="1.8"/>`:`<path d="M0 6h26" stroke="${s.color}" stroke-width="2.8" stroke-dasharray="${s.dash||''}"/>`;

function linear(lo,hi){const raw=(hi-lo)/5||1,p=10**Math.floor(Math.log10(raw)),s=[1,2,2.5,5,10].map(k=>k*p).find(k=>k>=raw);
  const out=[];for(let v=Math.ceil(lo/s-1e-9)*s;v<=hi+1e-9;v+=s)out.push(+v.toPrecision(12));return out}
function decades(lo,hi){let out=[];for(let e=-3;e<6;e++)for(const k of[1,2,5])out.push(+(k*10**e).toPrecision(3));out=out.filter(v=>v>=lo&&v<=hi);
  return out.length>8?out.filter(v=>/^0*\.?0*1/.test(String(v).replace('.',''))):out}

export default function({data:D,parentElement}){
  const box=parentElement.querySelector('.box'),S=box._s||(box._s={off:new Set(),scale:null,vals:{},zoom:null});
  cancelAnimationFrame(S.raf);cancelAnimationFrame(S.play);S.playing=false;
  if(S.id!==D.view.join()){S.zoom=null}S.id=D.view.join();
  for(const id of[...S.off])if(!D.series.some(s=>s.id===id))S.off.delete(id);
  box.innerHTML=`<div class="top">${D.series.filter(s=>s.name&&!s.of).map(s=>`<button data-s="${esc(s.id)}" aria-pressed="${!S.off.has(s.id)}" title="انقر للإخفاء أو الإظهار"><svg viewBox="0 0 26 12">${mark(s)}</svg>${esc(s.name)}</button>`).join('')}${D.keys.map(k=>`<span class="k"><svg viewBox="0 0 26 12">${k[0]}</svg>${esc(k[1])}</span>`).join('')}<button class="act" data-a="all" hidden>عرض الفترة كلها</button><button class="act" data-a="play"></button></div><div class="plot"><div class="tip"></div></div>`;
  const plot=box.querySelector('.plot'),tip=box.querySelector('.tip'),play=box.querySelector('[data-a=play]'),all=box.querySelector('[data-a=all]');
  const H=D.height,T=14,B=H-34,L=52,fmt=v=>v.toFixed(D.digits);let W=0,svg,g={},cur=null;
  const shown=()=>D.series.filter(s=>!S.off.has(s.id)&&!S.off.has(s.of));
  const playIcon=on=>play.innerHTML=on?'<svg viewBox="0 0 12 12"><path d="M1 1h10v10H1z" fill="#14532D"/></svg>إيقاف':'<svg viewBox="0 0 12 12"><path d="M1 0l10 6-10 6z" fill="#14532D"/></svg>شغّل الزمن';

  function scale(){
    const[a,b]=S.zoom||D.view,R=W-(D.ends?64:18),v=[];
    for(const s of shown())for(let i=Math.floor(a);i<=Math.ceil(b);i++)for(const q of[s.y[i],s.lo&&s.lo[i],s.hi&&s.hi[i]])if(q!=null)v.push(q);
    let lo=v.length?Math.min(...v):0,hi=v.length?Math.max(...v):1;
    const log=D.log&&lo>0;
    if(log){lo/=1.15;hi*=1.15}else{const pad=(hi-lo||1)*.08;lo=D.zero?0:Math.max(D.floor??-1e9,lo-pad);hi+=pad}
    const f=log?Math.log:x=>x,p=f(lo),q=f(hi);
    return{a,b,lo,hi,log,R,x:i=>L+(i-a)/(b-a||1)*(R-L),y:u=>B-(f(log?Math.max(u,1e-9):u)-p)/(q-p||1)*(B-T),ticks:(log?decades:linear)(lo,hi)}
  }
  function build(){
    W=Math.max(280,plot.clientWidth);svg&&svg.remove();
    svg=make('svg',{viewBox:`0 0 ${W} ${H}`,height:H,tabindex:0,role:'img','aria-label':D.label});plot.prepend(svg);
    const id='c'+Math.random().toString(36).slice(2),clip=make('clipPath',{id},make('defs',{},svg));
    g={clip:make('rect',{x:0,y:0,width:W,height:H},clip),shade:make('g',{},svg),grid:make('g',{},svg),area:make('g',{'clip-path':`url(#${id})`},svg),line:make('g',{},svg),dots:make('g',{'clip-path':`url(#${id})`},svg),ends:make('g',{},svg),hair:make('line',{y1:T,y2:B,stroke:'#5B6B62','stroke-width':1.3,'stroke-dasharray':'4 4',opacity:0},svg),hot:make('g',{},svg),brush:make('rect',{y:T,height:B-T,fill:'rgba(21,128,61,.14)',width:0},svg)};
    g.line.setAttribute('clip-path',`url(#${id})`);g.hot.style.pointerEvents='none';
    svg.onpointermove=e=>{if(S.playing)return;const x=place(e);if(S.drag!=null){const a=Math.min(x,S.drag),b=Math.max(x,S.drag);g.brush.setAttribute('x',a);g.brush.setAttribute('width',b-a)}hover(near(x))};
    svg.onpointerleave=()=>{if(!S.playing&&S.drag==null)hover(null)};
    svg.onpointerdown=e=>{if(e.pointerType==='mouse'&&!S.playing){S.drag=place(e);svg.setPointerCapture(e.pointerId)}};
    svg.onpointerup=e=>{const from=S.drag,x=place(e);S.drag=null;g.brush.setAttribute('width',0);if(from==null||Math.abs(x-from)<14)return;const s=S.scale,at=p=>s.a+(p-L)/(s.R-L)*(s.b-s.a),a=Math.round(at(Math.min(x,from))),b=Math.round(at(Math.max(x,from)));if(b-a>=2){S.zoom=[Math.max(a,D.view[0]),Math.min(b,D.view[1])];go()}};
    svg.onmousedown=e=>e.preventDefault();
    svg.ondblclick=()=>{S.zoom=null;go()};
    svg.onkeydown=e=>{const k={ArrowRight:1,ArrowLeft:-1}[e.key];if(!k)return;e.preventDefault();hover(Math.min(S.scale.b,Math.max(S.scale.a,(cur??S.scale.b+(k<0?1:0))+k)))};
  }
  const place=e=>{const r=svg.getBoundingClientRect();return Math.min(S.scale.R,Math.max(L,(e.clientX-r.left)*W/r.width))};
  const near=x=>{const s=S.scale;return Math.min(s.b,Math.max(s.a,Math.round(s.a+(x-L)/(s.R-L)*(s.b-s.a))))};

  // e: تقدّم الانتقال من المقياس القديم s0 إلى الجديد s1، فيتحرك الخط بدل أن يقفز
  function frame(s0,s1,old,e){
    const X=i=>s0?mix(s0.x(i),s1.x(i),e):s1.x(i),Y=(v,was)=>s0?mix(s0.y(was??v),s1.y(v),e):s1.y(v);
    g.shade.innerHTML=D.shades.map(h=>{const a=Math.max(L,X(h[0])),b=Math.min(s1.R,X(h[1]));return b>a?`<rect x="${a}" y="${T}" width="${b-a}" height="${B-T}" fill="${h[2]}"/>`:''}).join('');
    let every=1;const seen=D.ticks.filter(t=>t[0]>=s1.a-.5&&t[0]<=s1.b+.5),use=seen.length>1?seen:[[s1.a,D.x[s1.a]],[s1.b,D.x[s1.b]]];
    while(use.length/every>(s1.R-L)/(D.tick||74))every++;
    g.grid.innerHTML=s1.ticks.map(t=>`<line x1="${L}" x2="${s1.R}" y1="${Y(t)}" y2="${Y(t)}" stroke="#E3E8E0"/><text class="t" x="${L-8}" y="${Y(t)+4}" text-anchor="end">${+t.toPrecision(4)}</text>`).join('')+use.filter((_,i)=>i%every==0).map(t=>{const x=X(t[0]);return x<L-2||x>s1.R+2?'':`<text class="t" x="${Math.min(W-26,Math.max(L-6,x))}" y="${H-10}" text-anchor="middle">${esc(t[1])}</text>`}).join('');
    let area='',line='',dots='';const ends=[],from=Math.max(0,Math.floor(Math.min(s0?s0.a:1e9,s1.a))-1),to=Math.min(D.x.length-1,Math.ceil(Math.max(s0?s0.b:-1,s1.b))+1);
    for(const s of D.series){
      const off=S.off.has(s.id)||S.off.has(s.of),fade=S.focus&&S.focus!==s.id&&S.focus!==s.of?.18:1,op=off?0:fade,was=old[s.id]||[];
      if(!op)continue;
      if(s.lo){const up=[],dn=[];for(let i=from;i<=to;i++)if(s.lo[i]!=null){up.push(`${X(i).toFixed(1)},${Y(s.hi[i]).toFixed(1)}`);dn.unshift(`${X(i).toFixed(1)},${Y(s.lo[i]).toFixed(1)}`)}
        if(up.length)area+=`<path d="M${up.join('L')}L${dn.join('L')}Z" fill="${s.color}" opacity="${.2*op}"/>`}
      let d='',pen=false,first=null,last=null;
      for(let i=from;i<=to;i++){const v=s.y[i];if(v==null){pen=false;continue}
        const x=X(i).toFixed(1),y=Y(v,was[i]).toFixed(1);
        if(s.dots||s.points)dots+=`<circle cx="${x}" cy="${y}" r="${s.points&&s.points>1?s.points:3.4}" fill="${s.dots?'none':s.color}" stroke="${s.dots?s.color:'#fff'}" stroke-width="1.4" opacity="${op}"/>`;
        else if(!pen&&(i==to||s.y[i+1]==null))dots+=`<circle cx="${x}" cy="${y}" r="2" fill="${s.color}" opacity="${op}"/>`;
        d+=(pen?'L':'M')+x+','+y;pen=true;first??=x;if(i<=s1.b)last=[+x,+y,v,i]}
      if(!s.dots&&d){line+=`<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${S.focus===s.id?4:2.6}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="${s.dash||''}" opacity="${op}"/>`;
        if(s.fill&&!d.slice(1).includes('M'))area+=`<path d="${d}L${last[0]},${B}L${first},${B}Z" fill="${s.color}" opacity="${.08*op}"/>`}
      if(D.ends&&s.end!==false&&last&&last[3]===Math.floor(s1.b))ends.push({y:last[1],x:last[0],v:last[2],c:s.color,op})
    }
    g.area.innerHTML=area;g.line.innerHTML=line;g.dots.innerHTML=dots;
    ends.sort((a,b)=>a.y-b.y);ends.forEach((q,i)=>{q.ly=i?Math.max(q.y,ends[i-1].ly+17):q.y});const over=ends.length?ends.at(-1).ly-B:0;if(over>0)ends.forEach(q=>q.ly-=over);
    g.ends.innerHTML=ends.map(q=>`<circle cx="${q.x}" cy="${q.y}" r="4.5" fill="${q.c}" stroke="#fff" stroke-width="1.8" opacity="${q.op}"/><text class="e" x="${s1.R+9}" y="${q.ly+5}" opacity="${q.op}">${fmt(q.v)}</text>`).join('');
  }
  function go(first){
    cancelAnimationFrame(S.raf);const s0=first?null:S.scale,s1=scale(),old=first?{}:S.vals;S.scale=s1;S.vals=Object.fromEntries(D.series.map(s=>[s.id,s.y]));
    all.hidden=!S.zoom;hover(null);const time=calm.matches?0:first?1300:650,t0=performance.now();
    const step=now=>{const k=time?Math.min(1,Math.max(0,(now-t0)/time)):1,e=ease(k);
      frame(s0,s1,old,e);g.clip.setAttribute('x',L-7);g.clip.setAttribute('width',(first?e:1)*(s1.R-L+14));g.ends.setAttribute('opacity',first?Math.max(0,k*4-3):1);
      if(k<1)S.raf=requestAnimationFrame(step)};step(t0);
  }
  function hover(i){
    cur=i;const s=S.scale,rows=i==null?[]:shown().filter(q=>q.y[i]!=null&&(!q.known||q.known.includes(i)));
    g.hair.setAttribute('opacity',i==null?0:1);tip.style.opacity=rows.length?1:0;g.hot.innerHTML='';if(i==null)return;
    const x=s.x(i);g.hair.setAttribute('x1',x);g.hair.setAttribute('x2',x);
    g.hot.innerHTML=rows.map(q=>`<circle cx="${x}" cy="${s.y(q.y[i])}" r="6.5" fill="${q.color}" stroke="#fff" stroke-width="2.4"/>`).join('');
    if(!rows.length)return;
    tip.innerHTML=`<b>${esc(D.x[i])}</b>`+rows.sort((a,b)=>b.y[i]-a.y[i]).map(q=>`<div><i style="background:${q.color}"></i><span>${esc(q.tip||q.name)}</span><em>${fmt(q.y[i])}</em></div>${q.lo&&q.lo[i]!=null&&q.lo[i]!==q.hi[i]?`<div><i></i><span>المدى</span><em>${fmt(q.lo[i])} – ${fmt(q.hi[i])}</em></div>`:''}`).join('')+`<small>${esc(D.unit)}</small>`;
    const k=plot.clientWidth/W,w=tip.offsetWidth,left=x*k;tip.style.transform=`translate(${left+w+22>plot.clientWidth?Math.max(0,left-w-16):left+16}px,${T+4}px)`;
  }
  function run(){
    if(S.playing){S.playing=false;cancelAnimationFrame(S.play);playIcon(false);g.clip.setAttribute('width',S.scale.R-L+14);g.ends.setAttribute('opacity',1);return hover(null)}
    S.playing=true;playIcon(true);cancelAnimationFrame(S.raf);const s=S.scale;frame(null,s,{},1);const time=Math.min(9000,Math.max(3500,(s.b-s.a)*90)),t0=performance.now();g.ends.setAttribute('opacity',0);
    const step=now=>{const k=Math.min(1,Math.max(0,(now-t0)/time)),at=mix(s.a,s.b,k);g.clip.setAttribute('width',s.x(at)-L+7);hover(Math.floor(at+1e-6));
      if(k<1)S.play=requestAnimationFrame(step);else{S.playing=false;playIcon(false);g.clip.setAttribute('width',s.R-L+14);g.ends.setAttribute('opacity',1)}};
    S.play=requestAnimationFrame(step);
  }
  box.onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.a==='play')return run();if(S.playing)run();
    if(b.dataset.a==='all')S.zoom=null;else{const id=b.dataset.s,on=!S.off.has(id);if(on&&D.series.filter(s=>s.name&&!s.of&&!S.off.has(s.id)).length<2)return;S.off[on?'add':'delete'](id);S.focus=null;b.setAttribute('aria-pressed',!on)}go()};
  box.onpointerover=e=>{const b=e.target.closest('[data-s]'),f=b&&!S.off.has(b.dataset.s)?b.dataset.s:null;if(f!==(S.focus||null)&&!S.playing&&g.line){S.focus=f;if(S.scale)frame(null,S.scale,{},1)}};
  playIcon(false);build();
  // عند تغيير الخيار ينتقل الرسم من شكله السابق، وعند أول ظهور يُرسم من البداية
  go(!S.scale);S.watch&&S.watch.disconnect();
  S.watch=new ResizeObserver(()=>{if(Math.abs(plot.clientWidth-W)>2&&plot.clientWidth>0){build();const s=scale();S.scale=s;cancelAnimationFrame(S.raf);frame(null,s,{},1)}});S.watch.observe(plot);
  return()=>{cancelAnimationFrame(S.raf);cancelAnimationFrame(S.play);S.watch&&S.watch.disconnect()};
}

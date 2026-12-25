// بطاقات أرقام: يعدّ الرقم حتى قيمته، ويُرسم تحته خط صغير بتاريخه. القيم كلها جاهزة من Python.
const calm=matchMedia('(prefers-reduced-motion:reduce)'),NS='http://www.w3.org/2000/svg';
const esc=s=>String(s).replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
const TINT={green:'#15803D',up:'#DC2626',rain:'#0284C7',wheat:'#C28A00'};
const write=(c,v)=>{const a=Math.abs(v).toFixed(c.d||0),[i,f]=a.split('.'),zero=+a===0;return(zero?'':v<0?'−':c.signed?'+':'')+i.replace(/\B(?=(\d{3})+$)/g,',')+(f?'.'+f:'')+(c.suffix||'')};

export default function({data:D,parentElement}){
  const box=parentElement.querySelector('.box'),S=box._s||(box._s={was:{}});cancelAnimationFrame(S.raf);
  const sign=JSON.stringify(D.cards);if(S.sign===sign)return;S.sign=sign;
  box.innerHTML=D.cards.map((c,i)=>`<div class="card ${c.cls}"><b>${esc(c.title)}</b><span class="v ${c.text!=null?(c.small?'num small':''):'num'}" data-v="${i}" ${c.text==null?`aria-label="${esc(write(c,c.value))}"`:''}>${c.text!=null?esc(c.text):''}</span><small>${c.note}</small>${c.spark?`<svg data-s="${i}" role="img" aria-label="${esc(c.cap)}"></svg><span class="cap">${esc(c.cap)}</span>`:''}</div>`).join('');
  const draw=(i,e)=>{const c=D.cards[i],g=box.querySelector(`[data-s="${i}"]`);if(!g)return;const w=Math.max(60,g.clientWidth),h=46,y=c.spark.filter(v=>v!=null),lo=Math.min(...y),hi=Math.max(...y),n=c.spark.length-1;
    const X=k=>5+k/n*(w-10),Y=v=>h-5-(v-lo)/(hi-lo||1)*(h-10);let d='',pen=false;c.spark.forEach((v,k)=>{if(v==null){pen=false;return}d+=(pen?'L':'M')+X(k).toFixed(1)+','+Y(v).toFixed(1);pen=true});
    const at=c.at??n,id='k'+i+Math.random().toString(36).slice(2),color=TINT[c.cls];
    g.setAttribute('viewBox',`0 0 ${w} ${h}`);g.innerHTML=`<defs><clipPath id="${id}"><rect x="0" y="-4" width="${w*e}" height="${h+8}"/></clipPath></defs>${c.zero&&lo<0&&hi>0?`<line x1="5" x2="${w-5}" y1="${Y(0)}" y2="${Y(0)}" stroke="#94A399" stroke-dasharray="3 4"/>`:''}<path d="${d}" clip-path="url(#${id})" fill="none" stroke="${color}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>${c.spark[at]!=null?`<circle cx="${X(at)}" cy="${Y(c.spark[at])}" r="4.5" fill="${color}" stroke="#fff" stroke-width="2" opacity="${e<.97?0:1}"/>`:''}`};
  const all=e=>D.cards.forEach((c,i)=>{if(c.text==null)box.querySelector(`[data-v="${i}"]`).textContent=write(c,e<1?(S.was[c.title]??0)+(c.value-(S.was[c.title]??0))*e:c.value);draw(i,first?e:1)});
  const first=!S.ready,time=calm.matches?0:first?1300:450,t0=performance.now();S.ready=true;
  const step=now=>{const k=time?Math.min(1,Math.max(0,(now-t0)/time)):1;all(k<1?1-(1-k)**3:1);if(k<1)S.raf=requestAnimationFrame(step);else S.was=Object.fromEntries(D.cards.map(c=>[c.title,c.value]))};step(t0);
  S.watch&&S.watch.disconnect();let W=box.clientWidth;S.watch=new ResizeObserver(()=>{if(Math.abs(box.clientWidth-W)>2){W=box.clientWidth;D.cards.forEach((c,i)=>draw(i,1))}});S.watch.observe(box);
}

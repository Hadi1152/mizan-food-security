// خريطة تتحرك عبر الزمن: السعر أو تغيّره في كل محافظة، شهرًا بعد شهر.
const BINS=[[-3,'#15803D','أقل من −3%'],[-1,'#8CC7A0','−3 إلى −1%'],[1,'#E4E7DF','−1 إلى +1%'],[3,'#F8BDB5','+1 إلى +3%'],[5,'#EE7F78','+3 إلى +5%'],[1e9,'#DC2626','أكثر من +5%']];
const RAMP=['#E3F3E6','#B9E0C3','#F6E3A1','#F3B95B','#E07B39','#B8391F'],DARK=['#DC2626','#15803D','#B8391F'],SPAN=36;
const calm=matchMedia('(prefers-reduced-motion:reduce)');
const digits=v=>v<10?2:1;

export default function({data:D,parentElement,setTriggerValue}){
  const el=parentElement.querySelector('.wrap'),bar=parentElement.querySelector('.bar'),note=parentElement.querySelector('.note'),S=el._s||(el._s={kind:'change',long:false,month:null});
  S.D=D;S.send=id=>setTriggerValue('picked',id);const last=D.months.length-1,G=D.govs;
  if(S.month==null||S.month>last)S.month=last;
  const start=()=>S.long?0:Math.max(0,last-SPAN);
  const value=(m,i)=>D[S.kind][m][i];
  // حدود ألوان السعر: ستة أقسام متساوية العدد ضمن الفترة المعروضة
  let cuts=[];const cutter=()=>{const v=D.price.slice(start()).flat().filter(q=>q!=null).sort((a,b)=>a-b);cuts=[1,2,3,4,5].map(k=>v[Math.floor(v.length*k/6)])};
  const color=v=>v==null?'#fff':S.kind==='change'?BINS.find(b=>v<b[0])[1]:RAMP[cuts.filter(q=>v>=q).length];
  const text=v=>v==null?'—':S.kind==='change'?(Math.abs(v)<.05?'0.0':(v>0?'+':'−')+Math.abs(v).toFixed(1))+'%':v.toFixed(digits(v));

  function build(){
    const order=[...G].sort((a,b)=>(a.id==D.selected)-(b.id==D.selected));
    el.innerHTML=`<div><svg class="map" viewBox="-92 -8 650 522" role="group" aria-label="خريطة المحافظات">${order.map(r=>`<path data-g="${r.id}" class="${r.id==D.selected?'on':''}" d="${D.shapes[r.id]}"><title></title></path>`).join('')}${G.map(r=>{const[x,y,a,b]=D.labels[r.id],out=a!=null;
      return`${out?`<line x1="${x+(r.id=='damascus'||r.id=='daraa'?14:30)}" y1="${y+(r.id=='daraa'?-16:r.id=='damascus'?16:4)}" x2="${a}" y2="${b}"/>`:''}<text data-t="${r.id}" x="${x}" y="${y}">${r.name}</text><text class="m" data-v="${r.id}" x="${x}" y="${y+20}"></text>`}).join('')}</svg><div class="leg"></div></div><ol>${G.map(r=>`<li data-l="${r.id}"><button data-g="${r.id}" aria-pressed="${r.id==D.selected}"><span>${r.name}</span><i></i><span class="n"></span></button></li>`).join('')}</ol>`;
    bar.innerHTML=`<div class="g" role="group" aria-label="ماذا نعرض"><button data-k="change">التغيّر خلال شهر</button><button data-k="price">السعر</button></div><div class="g" role="group" aria-label="الفترة"><button data-p="0">آخر 3 سنوات</button><button data-p="1">كل السنوات</button></div><div class="time"><button class="play"></button><input type="range" aria-label="الشهر"><span class="when"></span></div>`;
  }
  const at=(k,id)=>parentElement.querySelector(`[data-${k}="${id}"]`);
  function show(){
    const m=S.month,row=G.map((_,i)=>value(m,i)),outside=id=>D.labels[id][2]!=null,known=row.filter(v=>v!=null),top=Math.max(S.kind==='change'?.1:1e-9,...known.map(Math.abs));
    G.forEach((r,i)=>{const v=row[i],f=color(v),p=el.querySelector(`path[data-g="${r.id}"]`),w=!outside(r.id)&&DARK.includes(f);
      p.style.fill=f;p.style.stroke=v==null&&r.id!=D.selected?'#AEBBAF':'';p.firstChild.textContent=`${r.name}: ${text(v)}`;
      const t=at('t',r.id),q=at('v',r.id);t.setAttribute('class',w?'w':'');q.setAttribute('class','m'+(w?' w':''));q.textContent=text(v);
      const li=at('l',r.id);li.querySelector('.n').textContent=text(v);const b=li.querySelector('i');b.style.width=(v==null?0:Math.max(1.5,Math.abs(v)/top*100))+'%';b.style.background=S.kind==='change'?(v>=0?'#DC2626':'#15803D'):f===RAMP[0]?'#9CCFAA':f});
    [...G.keys()].sort((a,b)=>(row[b]??-1e9)-(row[a]??-1e9)||a-b).forEach((i,k)=>at('l',G[i].id).style.transform=`translateY(${k*33}px)`);
    const time=bar.querySelector('input');time.min=start();time.max=last;time.value=m;time.setAttribute('aria-valuetext',D.months[m]);bar.querySelector('.when').textContent=D.months[m];
    note.textContent=!known.length?(S.kind==='change'&&D.rounded.includes(m)?'قرّب المصدر أسعار هذه الأشهر إلى ليرة كاملة، فلا نحسب تغيّرها. اختر «السعر» لرؤيتها.':'لا توجد قيم في هذا الشهر.'):known.length<G.length?`المحافظات البيضاء بلا ${S.kind==='change'?'تغيّر محسوب':'سعر مرصود'} في هذا الشهر.`:'';
  }
  function frame(){
    cutter();bar.querySelectorAll('[data-k]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===S.kind));bar.querySelectorAll('[data-p]').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.p==='1')===S.long));
    el.querySelector('.leg').innerHTML=S.kind==='change'?BINS.map(b=>`<span><i style="background:${b[1]}"></i>${b[2].replace(/[+−]?\d+%?/g,'<bdi dir="ltr">$&</bdi>')}</span>`).join(''):RAMP.map((q,i)=>`<span><i style="background:${q}"></i>${i==0?`أقل من ${cuts[0].toFixed(digits(cuts[0]))}`:i==5?`${cuts[4].toFixed(digits(cuts[4]))} فأكثر`:`${cuts[i-1].toFixed(digits(cuts[i-1]))} إلى ${cuts[i].toFixed(digits(cuts[i]))}`}</span>`).join('')+`<span>${D.unit}</span>`;
    show();
  }
  const face=()=>{bar.querySelector('.play').innerHTML=S.tick?'<svg viewBox="0 0 12 12"><path d="M1 1h10v10H1z" fill="#14532D"/></svg>إيقاف':'<svg viewBox="0 0 12 12"><path d="M1 0l10 6-10 6z" fill="#14532D"/></svg>شغّل الزمن'};
  const stop=()=>{clearInterval(S.tick);S.tick=0;face()};
  function play(){
    if(S.tick)return stop();if(S.month>=last)S.month=start();show();
    S.tick=setInterval(()=>{S.month++;show();if(S.month>=last)stop()},calm.matches?900:S.long?160:420);face();
  }
  clearInterval(S.tick);S.tick=0;build();frame();face();
  el.onclick=e=>{const t=e.target.closest('[data-g]');if(t&&t.dataset.g!=D.selected){stop();S.send(t.dataset.g)}};
  bar.onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.classList.contains('play'))return play();stop();if(b.dataset.k)S.kind=b.dataset.k;if(b.dataset.p){S.long=b.dataset.p==='1';S.month=Math.max(S.month,start())}frame()};
  bar.oninput=e=>{if(e.target.type==='range'){stop();S.month=+e.target.value;show()}};
  return()=>{clearInterval(S.tick);S.tick=0};
}

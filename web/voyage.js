function fleetScene(step, progress, light) {
  const s = Math.max(0, Math.min(4, Math.floor(+step || 0)));
  const p = Math.max(0, Math.min(1, +progress || 0));
  const tau = Math.PI * 2, xs = [80, 230, 380, 530, 680];
  const fy = x => 136 - 44 * Math.sin(((x - 80) / 600) * tau - 0.65);
  const fa = x => Math.atan2(-44 * (tau / 600) * Math.cos(((x - 80) / 600) * tau - 0.65), 1) * 180 / Math.PI;
  const f = n => n.toFixed(1);
  const curve = (a, b, n = 48, dy = 0) => Array.from({ length: n + 1 }, (_, i) => {
    const x = a + (b - a) * (i / n);
    return `${i ? 'L' : 'M'}${f(x)},${f(fy(x) + dy)}`;
  }).join(' ');
  const P = light ? {
    sea: '#64748B', route: '#94A3B8', done: '#059669', doneHi: '#10B981', act: '#6D28D9', actHi: '#8B5CF6',
    mute: '#94A3B8', hullD: '#ECFDF5', deckD: '#D1FAE5', hullA: '#F5F3FF', deckA: '#EDE9FE',
    hullM: '#F1F5F9', deckM: '#E2E8F0', bridge: '#FFFFFF', brStroke: '#475569', wake: '#475569',
    cD: ['#047857', '#059669', '#10B981'], cA: ['#6D28D9', '#7C3AED', '#8B5CF6'], cM: ['#CBD5E1', '#94A3B8', '#CBD5E1']
  } : {
    sea: '#94A3B8', route: '#64748B', done: '#10B981', doneHi: '#34D399', act: '#6D28D9', actHi: '#A78BFA',
    mute: '#64748B', hullD: '#0F172A', deckD: '#1E293B', hullA: '#1E1B4B', deckA: '#2E1065',
    hullM: '#0F172A', deckM: '#1E293B', bridge: '#E2E8F0', brStroke: '#0F172A', wake: '#CBD5E1',
    cD: ['#059669', '#10B981', '#34D399'], cA: ['#6D28D9', '#7C3AED', '#A78BFA'], cM: ['#334155', '#475569', '#64748B']
  };
  const gp = (p + 0.35) % 1, gx = 24 + gp * 712, gTail = Math.max(24, gx - 88), gOp = Math.sin(gp * Math.PI);
  const lx0 = s ? xs[s - 1] : 24, lp = (p + 0.55) % 1, lx = lx0 + (xs[s] - lx0) * lp, lTail = Math.max(lx0, lx - 48), lOp = Math.sin(lp * Math.PI);
  const swells = [-76, -40, 42, 78].map((dy, k) =>
    `<path d="${curve(18, 742, 36, dy + Math.sin(p * tau + k) * 2.8)}" fill="none" stroke="${P.sea}" stroke-opacity="${light ? 0.14 : 0.11}" stroke-width="1" stroke-dasharray="18 22" stroke-dashoffset="${f(-p * 40 * (k % 2 ? 1 : -1))}"/>`
  ).join('');
  const ships = xs.map((x, i) => {
    const y = fy(x), ang = fa(x), isD = i < s, isA = i === s;
    const acc = isA ? P.act : isD ? P.done : P.mute, hi = isA ? P.actHi : isD ? P.doneHi : P.mute;
    const hull = isA ? P.hullA : isD ? P.hullD : P.hullM, deck = isA ? P.deckA : isD ? P.deckD : P.deckM;
    const cols = isA ? P.cA : isD ? P.cD : P.cM, op = isA ? 1 : isD ? 0.94 : 0.42;
    const bob = Math.sin(p * tau + i * 1.3) * (isA ? 1.5 : 0.7), wCol = isA ? hi : isD ? P.doneHi : P.wake;
    const ripples = [0, 1, 2].map(k => {
      const t = (p + k / 3) % 1, rx = -39 - t * (isA ? 52 : 36), ry = 5 + t * (isA ? 15 : 10);
      return `<path d="M${f(rx + 6)},${f(-ry)} Q${f(rx - 4)},0 ${f(rx + 6)},${f(ry)}" fill="none" stroke="${wCol}" stroke-width="${isA ? 1.5 : 1}" stroke-opacity="${f((1 - t) * (isA ? 0.65 : isD ? 0.36 : 0.18))}" stroke-linecap="round"/>`;
    }).join('');
    const bays = [-16.5, -3, 10.5].map((bx, b) => [-6.8, -2, 2.8].map((by, r) =>
      `<rect x="${bx}" y="${by}" width="11" height="4" rx="0.8" fill="${cols[(b + r) % 3]}" stroke="${deck}" stroke-width="0.5"/>`
    ).join('')).join('');
    const pulse = isA ? [0, 0.5].map(o => {
      const t = (p + o) % 1;
      return `<circle cx="0" cy="0" r="${f(16 + t * 28)}" fill="none" stroke="${P.act}" stroke-width="${f(2.2 - t * 1.6)}" stroke-opacity="${f((1 - t) * 0.72)}"/>`;
    }).join('') + `<path d="M42,0 L76,-15 L76,15 Z" fill="url(#fs-beam)" opacity="0.55"/>` : '';
    const up = y < 136, buoyY = y + (up ? -35 : 35);
    const tether = `<line x1="${f(x)}" y1="${f(y + (up ? -15 : 15))}" x2="${f(x)}" y2="${f(buoyY + (up ? 9 : -9))}" stroke="${acc}" stroke-width="1" stroke-opacity="${isA ? 0.7 : 0.4}" stroke-dasharray="2 2"/>`;
    const badge = isD
      ? `${tether}<g transform="translate(${f(x)},${f(buoyY)})"><circle r="9" fill="${P.done}" stroke="${P.doneHi}" stroke-width="1.2"/><path d="M-3.8,0.4 L-1.1,3.1 L4.2,-2.9" fill="none" stroke="#FFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>`
      : `${tether}<circle cx="${f(x)}" cy="${f(buoyY)}" r="${isA ? 5.2 : 3.8}" fill="${isA ? P.act : 'none'}" stroke="${acc}" stroke-width="1.5" stroke-opacity="${isA ? 1 : 0.55}"/>`;
    return `<g opacity="${op}">${badge}<g transform="translate(${f(x)},${f(y + bob)}) rotate(${f(ang)})">${pulse}<path d="M-38,-6 L-82,-17 M-38,6 L-82,17" fill="none" stroke="${wCol}" stroke-width="1.2" stroke-opacity="${isA ? 0.45 : 0.22}" stroke-dasharray="5 5" stroke-dashoffset="${f(-p * 20)}"/>${ripples}<path d="M36,-9 Q46,-4.5 47.5,0 Q46,4.5 36,9" fill="none" stroke="${wCol}" stroke-width="1.1" stroke-opacity="${f((isA ? 0.55 : 0.25) * (0.7 + 0.3 * Math.sin(p * tau + i)))}" stroke-linecap="round"/><path d="M-36,-10 L21,-11.5 Q35,-10 44,0 Q35,10 21,11.5 L-36,10 Q-41,0 -36,-10 Z" fill="${hull}" stroke="${isA && !light ? hi : acc}" stroke-width="${isA ? 1.8 : 1.3}" ${isA ? 'filter="url(#fs-glow)"' : ''}/><path d="M-33,-8 L20,-9 Q31,-7.5 39,0 Q31,7.5 20,9 L-33,8 Z" fill="${deck}"/><path d="M25,-7 Q34,-5 39,0 Q34,5 25,7 Z" fill="${acc}" opacity="0.28"/><circle cx="33" cy="-2.2" r="1" fill="${hi}"/><circle cx="33" cy="2.2" r="1" fill="${hi}"/>${bays}<rect x="-28.5" y="-10.2" width="9" height="20.4" rx="1.8" fill="${P.bridge}" stroke="${P.brStroke}" stroke-width="0.8"/><rect x="-26.5" y="-12.5" width="4" height="25" rx="1" fill="${P.bridge}" stroke="${P.brStroke}" stroke-width="0.6"/><rect x="-34.5" y="-3.2" width="4.7" height="6.4" rx="1.2" fill="${acc}"/><line x1="-24" y1="-3.8" x2="-24" y2="3.8" stroke="${acc}" stroke-width="1.4" stroke-linecap="round" transform="rotate(${f(isA ? p * 360 : 25)} -24 0)"/><circle cx="41.5" cy="0" r="${isA ? 2.1 : 1.3}" fill="${hi}"/></g></g>`;
  }).join('');
  return `<defs><filter id="fs-glow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter><linearGradient id="fs-beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="${P.actHi}" stop-opacity="0.75"/><stop offset="100%" stop-color="${P.act}" stop-opacity="0"/></linearGradient><radialGradient id="fs-glint"><stop offset="0%" stop-color="#FFF"/><stop offset="45%" stop-color="${P.actHi}" stop-opacity="0.85"/><stop offset="100%" stop-color="${P.act}" stop-opacity="0"/></radialGradient></defs>${swells}<path d="${curve(24, 736, 72)}" fill="none" stroke="${P.route}" stroke-opacity="${light ? 0.55 : 0.36}" stroke-width="1.8" stroke-dasharray="4 7" stroke-dashoffset="${f(-p * 22)}" stroke-linecap="round"/>${s > 0 ? `<path d="${curve(24, xs[s - 1], 48)}" fill="none" stroke="${P.done}" stroke-width="2.4" stroke-opacity="0.85" stroke-linecap="round"/>` : ''}<path d="${curve(lx0, xs[s], 28)}" fill="none" stroke="${P.act}" stroke-width="2.4" stroke-opacity="0.78" stroke-dasharray="6 5" stroke-dashoffset="${f(-p * 22)}" stroke-linecap="round"/><path d="${curve(gTail, gx, 16)}" fill="none" stroke="${P.actHi}" stroke-width="3.2" stroke-opacity="${f(0.55 * gOp)}" stroke-linecap="round" filter="url(#fs-glow)"/><path d="${curve(lTail, lx, 12)}" fill="none" stroke="${P.act}" stroke-width="2.8" stroke-opacity="${f(0.85 * lOp)}" stroke-linecap="round" filter="url(#fs-glow)"/><circle cx="${f(gx)}" cy="${f(fy(gx))}" r="7.5" fill="url(#fs-glint)" opacity="${f(gOp)}"/><circle cx="${f(lx)}" cy="${f(fy(lx))}" r="5.5" fill="url(#fs-glint)" opacity="${f(lOp)}"/>${ships}`;
}

// Coordinates describe the illustrative system links, not vessel positions or routes.
(function(){
const colors={CRITICAL:'#ff657b',HIGH:'#ffb45b',MEDIUM:'#f3d374',LOW:'#42dab3'};
const sym={
 ECDIS:'M-10 -9h20V6h-20zM0 6v5m-6 0H6M-6 1l4-5 4 4 4-5',
 AIS_GPS:'M0-13v6M0 7v6M-13 0h6M7 0h6M-9 0a9 9 0 1 1 18 0a9 9 0 1 1-18 0',
 VSAT:'M-10-6q0 16 16 16ZM-2 4l7-7M4-8q4 0 4 4M4-12q8 0 8 8M-5 4l-5 8h13',
 OT_ENGINE:'M-13 1h6l3-9 5 17 4-13 3 5h6',
 IT_OFFICE:'M-11-8h22V8h-22ZM-11-8L0 1l11-9'
};
const token=(x,y,color,path,r=21)=>`<g transform="translate(${x} ${y})"><circle r="${r}" fill="#0c1326" stroke="${color}" stroke-width="2"/><path d="${path}" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>`;
function pathSignal(d,c,f){
 return `<path d="${d}" fill="none" stroke="${c}" stroke-width="2" opacity=".55" stroke-dasharray="5 5"/><path d="${d}" pathLength="1" fill="none" stroke="${c}" stroke-width="5" stroke-linecap="round" stroke-dasharray=".11 1" stroke-dashoffset="${.11-f*1.11}"/>`
}
function pulses(x,y,c,f,size){
 return [0,.5].map(v=>{const q=(f*2+v)%1;return `<circle cx="${x}" cy="${y}" r="${size*(.2+q*.8)}" fill="none" stroke="${c}" stroke-width="2" opacity="${(1-q)*.9}"/>`}).join('')
}
window.shipScene=({system,severity,f,label,light})=>{
 const [x,y]=({ECDIS:[234,125],AIS_GPS:[238,80],VSAT:[205,95],OT_ENGINE:[338,190],IT_OFFICE:[217,148]})[system];
 const c=light?'#6d28d9':colors[severity], d=`M${x} ${y} Q${x+34} 31 480 54`;
 return pathSignal(d,c,f)+pulses(x,y,c,f,70)+`<circle cx="${x}" cy="${y}" r="6" fill="${c}" stroke="white" stroke-width="2"/>
 <rect x="462" y="29" width="178" height="50" rx="24" fill="#0c1326" stroke="${c}"/><text x="519" y="62" fill="white" font-size="21" font-weight="600">${label}</text>`+token(487,54,c,sym[system],24)
}
window.chartScene=({system,severity,step,stage,f,label},point)=>{
 const {x,y,width:w,height:h}=point, sign=y<h*.48?1:-1;
 const c=step<0?colors[severity]:'#c0a0ff';
 const radius=Math.min(140,w*.27,h*.34);
 const count=step<0?1:5;
 let scene=pulses(x,y,c,f,Math.min(radius,90));
 const angle=f*Math.PI*2;
 const zone=a=>[x+radius*Math.cos(a),y+radius*Math.sin(a)];
 scene+=`<path fill="${c}" fill-opacity=".12" d="M${x} ${y}L${zone(angle-.68)}A${radius} ${radius} 0 0 1 ${zone(angle)}Z"/>`;
 for(let i=0;i<count;i++){
   const a=step>=0?(i-2)*.51:({ECDIS:-.8,AIS_GPS:-.36,VSAT:.48,OT_ENGINE:stage?.5:-.5,IT_OFFICE:stage?.2:-.3})[system];
   const tx=Math.min(w-64,Math.max(46,x+Math.sin(a)*radius*(step>=0?1.28:1.12)));
   const ty=Math.min(h-50,Math.max(50,y+sign*Math.cos(a)*radius));
   const active=step<0||step===i, tint=active?c:i<step?'#65e1be':'#798ba1';
   const d=`M${x} ${y}Q${x+(tx-x)*.18} ${ty} ${tx} ${ty}`;
   if(active)scene+=pathSignal(d,c,f);
   else scene+=`<path d="${d}" fill="none" stroke="${tint}" opacity=".45"/>`;
   if(system==='AIS_GPS'&&step<0)scene+=`<circle cx="${tx}" cy="${ty}" r="${22+f*19}" stroke-dasharray="4 6" fill="none" stroke="${c}"/>`;
   if(step<0)scene+=token(tx,ty,tint,sym[system],18);
   else scene+=`<circle cx="${tx}" cy="${ty}" r="${active?16:12}" stroke="${tint}" fill="#0c1326" stroke-width="2"/><text x="${tx}" y="${ty+4}" fill="${tint}" text-anchor="middle" font-weight="700" font-size="12">${i+1}</text>`;
   if(active){
    const name=label, tw=Math.min(w-15,20+name.length*8.5);
    const left=Math.max(6,Math.min(tx-tw/2,w-tw-7)), top=ty+(sign===1?23:-46);
    scene+=`<rect x="${left}" y="${top}" width="${tw}" height="23" rx="7" fill="#0c1326"/><text x="${left+tw/2}" y="${top+16}" text-anchor="middle" fill="${c}" font-size="13" font-weight="600">${name}</text>`
   }
 }
 return scene+`<g transform="translate(${x} ${y}) rotate(32)"><path d="M0-19 9-6V15L0 18 -9 15V-6Z" stroke="white" fill="#6d28d9" stroke-width="2"/><path fill="none" stroke="#fff" stroke-width="3" d="M-5-4H5M-5 2H5M-5 9H5"/></g>`
}
})();

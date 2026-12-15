// 사진으로 모델 만들기 ① — 모델 편집기 '인물 분석'(격자 대조)을 브라우저에서 자동으로 돌려 사진 얼굴 비율에 맞춘 모델값 글을 만듦 (사용자 2026-12-12)
//   격자 맞춤(anaRun, 얼굴형 포함) → 격자 3번 더 → 슬라이더 하나씩 좁혀 찾기 → 사진 비율 맞춤(runFit) → 위치 다시 → 눈썹 털 높이
//   사용: NODE_PATH=$(npm root -g) node 실사3D/사진맞춤.cjs <얼굴 사진> <바탕 모델 번호> <결과.png> <포트> [옆모습 코끝x,y,뒤통수x,y(원본 픽셀) 또는 ''] [정수리 y(원본 픽셀) 또는 ''] [머리 너비 px 또는 'skull=0.72,jaw2=0.41'(정수리~턱=1 비율로 바로) — 선 그림은 머리 옆선·턱 윤곽을 못 찾음]  → <결과>.txt(모델값 글)·.png(맞춘 모델)·_ref.png(사진 격자)
//   편집기 서버는 부르는 쪽(사진으로_모델만들기.py)이 띄움: python -m http.server <포트> (실사3D/모델편집기)
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1400,height:900}});
await p.addInitScript(k=>{try{localStorage.clear();localStorage.setItem('model-pick',k)}catch(e){}},process.argv[3]);
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://localhost:'+(process.argv[5]||'8767')+'/index.html');await p.waitForFunction(()=>typeof M!=='undefined'&&M&&M.sliders&&cur&&parts.eye,null,{timeout:300000});await p.waitForTimeout(2000);
await p.evaluate(()=>{sec="얼굴";tab="인물 분석";buildSec();buildTabs();buildList();fitPow=1});
await p.setInputFiles('#anf',process.argv[2]);
await p.waitForFunction(()=>ana&&ana.T,null,{timeout:300000});
if(process.argv[6]||process.argv[7]||process.argv[8]){const iw=require('fs').readFileSync(process.argv[2]).readUInt32BE(16), v=(process.argv[6]||'').split(',').filter(x=>x!=='').map(Number), cr=process.argv[7]?Number(process.argv[7]):null, sw=process.argv[8]||null;
  await p.evaluate(([v,iw,cr,sw])=>{const k=ana.cv.width/iw; if(cr!==null) ana.crown=cr*k; if(v.length===4) ana.side=[{x:v[0]*k,y:v[1]*k},{x:v[2]*k,y:v[3]*k}]; if(sw!==null){const ov={}; if(sw.includes('=')) for(const kv of sw.split(',')){const [a,b]=kv.split('='); ov[a.trim()]=Number(b)} const o=anaTargets; anaTargets=function(){const T=o(); if(!sw.includes('=')) T.skull=Number(sw)*k/ana.H; Object.assign(T,ov); return T}} anaTargets()},[v,iw,cr,sw]);
  console.log('T2',JSON.stringify(await p.evaluate(()=>ana.T)))}   // 옆모습 코끝·뒤통수(원본 PNG 픽셀) → 머리 앞뒤 두께, 정수리 y(선 그림은 얼굴 속도 흰색이라 정수리를 이마에서 찾음) (사용자 2026-12-15 '정면얼굴과 측면얼굴을 그리드 활용으로')
console.log('T',JSON.stringify(await p.evaluate(()=>({T:ana.T,V:ana.V,turn:ana.turn}))));
const r=await p.evaluate(async()=>{ana.shape=true; anaFit=await anaRun(()=>{}); buildList(); return {f0:anaFit.f0,f1:anaFit.f1,ch:anaFit.ch.map(c=>c[0].id+' '+c[1]+'→'+c[2])}});
const r2=await p.evaluate(async()=>{ana.shape=false; const out=[]; for(let k=0;k<3;k++){const R=await anaRun(()=>{}); out.push(R.ch.map(c=>c[0].id+' '+c[1]+'→'+c[2]).join(', '))}
  const T=ana.T,keys=Object.keys(T); const E=f=>keys.reduce((s,k)=>s+((f[k]-T[k])*ANA_W[k])**2,0);
  const ids=[...ANA_IDS,"chin-bones-decr-incr","chin-prominent-decr-incr","head-triangular","head-square","head-invertedtriangular","head-oval","head-round","jaw-scale-horiz-decr-incr"].filter(id=>id in S);
  let e0=E(modelMeas()); const log=[];
  for(let round=0;round<3;round++) for(const id of ids){ const lo=(M.sliders.find(x=>x.id===id)||{}).neg?.length?-1:0; let bestv=S[id],be=e0;
    for(const d of [-0.4,-0.2,-0.1,-0.05,0.05,0.1,0.2,0.4]){const v=Math.max(lo,Math.min(1,S[id]+d)); const o=S[id]; S[id]=v; const e=E(modelMeas()); S[id]=o; if(e<be-1e-6){be=e;bestv=v}}
    if(bestv!==S[id]){log.push(id+' '+S[id]+'→'+Math.round(bestv*100)/100); S[id]=Math.round(bestv*100)/100; e0=E(modelMeas())}}
  out.push(log.join(', ')+' E='+e0.toFixed(5));
  const R=await runFit(()=>{},ana.f); out.push('photo: '+R.ch.map(c=>c[0].id+' '+c[1]+'→'+c[2]).join(', ')+' gridE='+E(modelMeas()).toFixed(5));
  const rel=(a,t)=>a.reduce((s,v,i)=>s+Math.abs(v-t[i])/Math.max(Math.abs(t[i]),0.08),0).toFixed(2); { const ids2=["eye-trans-down-up","forehead-scale-vert-decr-incr","head-scale-vert-decr-incr","nose-trans-down-up","nose-scale-vert-decr-incr","chin-width-decr-incr"].filter(id=>id in S); let e1=E(modelMeas()),lg=[];
  for(let round=0;round<2;round++) for(const id of ids2){let bv=S[id],be=e1; for(const d of [-0.2,-0.1,-0.05,0.05,0.1,0.2]){const v=Math.max(-1,Math.min(1,S[id]+d)),o=S[id]; S[id]=v; const e=E(modelMeas()); S[id]=o; if(e<be-1e-6){be=e;bv=v}} if(bv!==S[id]){lg.push(id+' '+S[id]+'→'+Math.round(bv*100)/100); S[id]=Math.round(bv*100)/100; e1=E(modelMeas())}}
  out.push('grid2: '+lg.join(', ')+' gridE='+e1.toFixed(5)) }
  out.push('photoErr '+rel(R.f0,ana.f)+' → '+rel(R.f1,ana.f));
  // 눈썹 털 높이로 눈썹 선 맞춤
  let best=null; for(let v=-1;v<=1.001;v+=0.1){ST.brow["높이"]=Math.round(v*10)/10; const f=modelMeas(); const e=Math.abs(f.brow-ana.T.brow); if(!best||e<best[1]) best=[ST.brow["높이"],e]} ST.brow["높이"]=best[0]; remember();
  return {out,brow:best,f:modelMeas()}}); console.log('2nd',JSON.stringify(r2));
console.log('f0',JSON.stringify(r.f0)); console.log('f1',JSON.stringify(r.f1)); console.log(r.ch.join('\n'));
if(typeof photo!=='undefined'&&photo&&photo.f){ console.log('photo f',JSON.stringify(photo.f)) }
require('fs').writeFileSync(process.argv[4].replace('.png','.txt'),await p.evaluate(()=>saveText()));
await p.evaluate(()=>{view.yaw=0; gridOn=true}); await p.waitForTimeout(1500);
const st=await p.locator('#stage').boundingBox(); await p.screenshot({path:process.argv[4],clip:st});
const an=await p.locator('#anbox canvas').boundingBox().catch(()=>null); if(an) await p.screenshot({path:process.argv[4].replace('.png','_ref.png'),clip:an});
await b.close()})();

// 모델 편집기의 얼굴형 기준 12가지 값(m/<번호>/presets.json)을 미리 계산 — 편집기를 http://localhost:<포트>/ 로 띄운 뒤: node 실사3D/모델편집기_기준맞춤.js <결과 presets.json> <모델 번호> [포트 8767]
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1200,height:900}}); await p.addInitScript(k=>{try{localStorage.clear();localStorage.setItem('model-pick',k)}catch(e){}},process.argv[3]);
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://localhost:'+(process.argv[4]||8767)+'/index.html');await p.waitForFunction(()=>typeof M!=='undefined'&&M&&M.sliders,null,{timeout:120000});await p.waitForTimeout(3000);
const out=await p.evaluate(async()=>{await loadPresets(); PFIT={}; fitPow=1; const R={};
  for(const P of PRESETS){ for(const s of M.sliders) if(s.part==="얼굴") S[s.id]=V0[s.id]; await runFit(()=>{},P.f);
    const v={}; for(const s of M.sliders) if(s.part==="얼굴") v[s.id]=Math.round(S[s.id]*100)/100; R[P.key]=v }
  return R});
require('fs').writeFileSync(process.argv[2],JSON.stringify(out)); console.log(Object.keys(out).length); await b.close()})();

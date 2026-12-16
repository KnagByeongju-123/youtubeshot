// 모델 목록 그림을 '모델 편집기'에 보이는 모습 그대로 찍음 (사용자 2026-12-15 '모든 모델은 앞으로 보여줄 때 편집기 기준으로')
// 편집기를 http://localhost:<포트>/ 로 띄운 뒤(실사3D/모델편집기 폴더에서 python3 -m http.server <포트>):
//   NODE_PATH=$(npm root -g) node 실사3D/편집기_모델목록.js <결과 폴더> [포트 8769] [번호,번호,...]
// → <결과 폴더>/<번호>.png (모델마다 편집기 화면의 3D 부분)
const {chromium}=require('playwright'); const fs=require('fs');
(async()=>{
  const out=process.argv[2], port=process.argv[3]||8769; fs.mkdirSync(out,{recursive:true});
  const list=JSON.parse(fs.readFileSync(__dirname+'/모델편집기/m/list.json','utf8'));
  const BL=JSON.parse(fs.readFileSync(__dirname+'/모델편집기/m/blobs.json','utf8')); const REV={}; for(const [k,v] of Object.entries(BL)) REV[v.split('/_blob/')[1]]=k;
  // 추가 자료 묶음(머리·옷, xlib)은 아티팩트 자산에만 있음 → 편집기_묶음_로컬.py 가 만든 models/편집기묶음_로컬/<묶음> 을 줌
  const ROOT=__dirname+'/..'; try{for(const [n,v] of Object.entries(JSON.parse(fs.readFileSync(__dirname+'/모델편집기/xlib/addr.json','utf8')))) REV[v.split('/_blob/')[1]]='@'+n}catch(e){}
  const keys=process.argv[4]?process.argv[4].split(','):list.map(e=>e.key);
  const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
  for(const k of keys){
    const p=await b.newPage({viewport:{width:1700,height:1100}});
    await p.addInitScript(k=>{try{localStorage.clear();localStorage.setItem('model-pick',k)}catch(e){}},k);
    await p.route('**/_blob/*',r=>{const id=r.request().url().split('/_blob/')[1]; const f=REV[id];   // 자산 주소(/_blob/…)는 이 서버에 없음 → 같은 파일을 저장소에서 줌 (없으면 피부가 하얗게 나옴)
      const fp=f&&(f[0]=='@'?ROOT+'/models/편집기묶음_로컬/'+f.slice(1):__dirname+'/모델편집기/'+f); if(fp&&fs.existsSync(fp)) r.fulfill({path:fp}); else r.fulfill({status:404,body:''})});
    p.on('pageerror',e=>console.log(k,'ERR',e.message));
    await p.goto('http://localhost:'+port+'/index.html');
    try{
      await p.waitForFunction(()=>typeof M!=='undefined'&&M&&M.sliders,null,{timeout:180000});
      await p.waitForTimeout(4000);
      await p.waitForFunction(()=>{const e=document.getElementById('busy'); return !e||e.hidden},null,{timeout:180000});   // 머리·옷 불러오기가 끝날 때까지
      await p.waitForTimeout(12000);                                                       // 피부 그림까지
      const bb=await (await p.$('#cv')).boundingBox(); await p.screenshot({path:`${out}/${k}_얼굴.png`,clip:bb});
      await p.getByRole('button',{name:'전신',exact:true}).click(); await p.waitForTimeout(4000);
      await p.screenshot({path:`${out}/${k}.png`,clip:bb}); console.log('찍음',k);
    }catch(e){console.log(k,'실패',e.message)}
    await p.close();
  }
  await b.close();
})();

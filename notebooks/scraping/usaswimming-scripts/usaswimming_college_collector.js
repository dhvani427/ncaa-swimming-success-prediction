const SEASONS={2017:34,2018:35,2019:36,2020:37,2021:38,2022:39,2023:40}, GENDERS={2:'Female',1:'Male'};
const EVENTS={1:'50 FR',2:'100 FR',3:'200 FR',4:'500 FR',5:'1000 FR',6:'1650 FR',12:'100 BK',13:'200 BK',15:'100 BR',16:'200 BR',18:'100 FL',19:'200 FL',21:'200 IM',22:'400 IM'};
const AGES=[19,20,21,22], GAP_MS=60000, BACKOFF_MS=30*60000, MAX_CONSEC_BACKOFFS=4, LOAD_TIMEOUT_MS=90000;
const HEADER=['season','season_start','season_end','gender','event','course','age_filter','rank_in_age','name','age','lsc','club','time','relay_leadoff','time_standard','meet','team_usa_eligible'];
const q=v=>{v=v==null?'':String(v);return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const already=()=>false;
const db=await new Promise((res,rej)=>{const o=indexedDB.open('swimCollege',1);o.onupgradeneeded=()=>{o.result.createObjectStore('lists');o.result.createObjectStore('chunks');};o.onsuccess=()=>res(o.result);o.onerror=()=>rej(o.error);});
const idb=(store,mode,fn)=>new Promise((res,rej)=>{const tx=db.transaction(store,mode);const r=fn(tx.objectStore(store));tx.oncomplete=()=>res(r&&r.result);tx.onerror=()=>rej(tx.error);});
const doneKeys=new Set(await idb('lists','readonly',s=>s.getAllKeys()));
const savedChunks=new Set(await idb('chunks','readonly',s=>s.getAllKeys()));
const loggedOut=async()=>{try{const r=await fetch('/bff/securityinfo',{credentials:'include'});return r.status===401;}catch(e){return false;}};
const load=url=>new Promise(resolve=>{const f=document.createElement('iframe');f.style.cssText='position:fixed;left:-3000px;top:0;width:1400px;height:900px;';f.src=url;document.body.appendChild(f);const t0=Date.now();let last=-1,stable=0;const iv=setInterval(()=>{let d;try{d=f.contentDocument;}catch(e){}const txt=d&&d.body?d.body.innerText:'';const rows=d?[...d.querySelectorAll('div[class*="_tableRowPadding_"]')]:[];if(/Too many requests/i.test(txt)){clearInterval(iv);f.src='about:blank';f.remove();return resolve({status:'ratelimited',rows:[]});}if(/LOG IN TO GET FULL ACCESS/i.test(txt)){clearInterval(iv);f.src='about:blank';f.remove();return resolve({status:'loggedout',rows:[]});}const done=/Showing \d+ top times/.test(txt)||/not found/i.test(txt);if(done&&rows.length===last)stable++;else stable=0;last=rows.length;if((done&&stable>=2)||Date.now()-t0>LOAD_TIMEOUT_MS){clearInterval(iv);const out=rows.map(r=>r.innerText.split('\n'));f.src='about:blank';f.remove();resolve({status:!done?'timeout':(out.length?'ok':'empty'),rows:out});}},1000);});
const download=(name,text)=>{const u=URL.createObjectURL(new Blob([text],{type:'text/csv'}));const a=document.createElement('a');a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),60000);};
let todo=0;for(const s in SEASONS)for(const g of Object.values(GENDERS))for(const e of Object.values(EVENTS))for(const a of AGES)if(!already(s,g,e,a))todo++;
window.__swimC={started:new Date().toISOString(),todo,alreadyStored:doneKeys.size,doneThisRun:0,state:'running',current:'',backoffs:0,totalBackoffs:0,empties:[],saved:[...savedChunks],log:[]};
(async()=>{try{
for(const [season,key] of Object.entries(SEASONS))for(const [gid,gname] of Object.entries(GENDERS)){
  const chunk=`${season}_${gname}`; let lists=0;
  for(const [eid,ename] of Object.entries(EVENTS))for(const age of AGES){
    if(already(season,gname,ename,age))continue; lists++;
    const k=`${season}|${gname}|${ename}|${age}`; if(doneKeys.has(k))continue;
    if(await idb('lists','readonly',s=>s.count(k)))continue;
    __swimC.current=k;
    const url=`/leaderboards/top-times?eventId=${eid}&course=SCY&competitionGenderTypeId=${gid}&seasonKey=${key}&minAge=${age}&maxAge=${age}`;
    let r=await load(url); __swimC.log.push(new Date().toLocaleTimeString()+' '+k+' '+r.status); if(__swimC.log.length>20)__swimC.log.shift();
    if(r.status==='loggedout'||(r.status==='timeout'&&await loggedOut())){__swimC.state='stopped: logged out at '+k+' ('+new Date().toLocaleTimeString()+')';return;}
    if(r.status==='empty'){await sleep(GAP_MS);r=await load(url);if(r.status==='empty'){__swimC.empties.push(k);r.status='ok';}}
    if(r.status==='timeout'){await sleep(GAP_MS);r=await load(url);}
    while(r.status!=='ok'){
      if(r.status==='loggedout'||await loggedOut()){__swimC.state='stopped: logged out at '+k+' ('+new Date().toLocaleTimeString()+')';return;}
      if(__swimC.backoffs>=MAX_CONSEC_BACKOFFS){__swimC.state='stopped: blocked repeatedly at '+k;return;}
      const wait=r.status==='timeout'?5*60000:BACKOFF_MS;__swimC.backoffs++;__swimC.totalBackoffs++;__swimC.state=`paused (${r.status}) until ${new Date(Date.now()+wait).toLocaleTimeString()}`;
      await sleep(wait);__swimC.state='running';r=await load(url);if(r.status==='empty'){__swimC.empties.push(k);r.status='ok';}
    }
    __swimC.backoffs=0;
    const lines=r.rows.map(c=>{const [rank,name,meta,time,std,meet,usa]=c;const [ag,lsc,...club]=(meta||'').split(' • ');return [season,`9/1/${season-1}`,`8/31/${season}`,gname,ename,'SCY',age,rank,name,ag,lsc,club.join(' • '),(time||'').replace(/r$/,''),/r$/.test(time||''),std,meet,usa].map(q).join(',');});
    await idb('lists','readwrite',s=>s.put(lines,k)); doneKeys.add(k); __swimC.doneThisRun++;
    await sleep(GAP_MS);
  }
  if(lists&&!savedChunks.has(chunk)&&!(await idb('chunks','readonly',s=>s.count(chunk)))){
    const all=[HEADER.join(',')];
    for(const [eid,ename] of Object.entries(EVENTS))for(const age of AGES){if(already(season,gname,ename,age))continue;const v=await idb('lists','readonly',s=>s.get(`${season}|${gname}|${ename}|${age}`));if(v)all.push(...v);}
    download(`usaswimming_college_${chunk}.csv`,all.join('\n'));
    await idb('chunks','readwrite',s=>s.put(true,chunk)); savedChunks.add(chunk); __swimC.saved.push(chunk);
  }
}
__swimC.state='finished';
}catch(err){__swimC.state='error: '+err.message;}})();
`college collector: ${doneKeys.size} of ${todo} stored`
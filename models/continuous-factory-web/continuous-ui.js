export async function createProcessUI({T,model,groups,chooseGroup,focusItems,prepareTourView}){
 const plan=await (await fetch('./continuous-process.json')).json(),$=id=>document.getElementById(id);let followKey='';
 const bands=[['备料',0,18],['七站逐件作业',18,88],['定位复核',88,132],['配套合流',132,144],['主线取放检测',144,188],['输送分流入库',188,216],['泵组功能验证',216,264]];
 $('processSteps').innerHTML=bands.map(([s,a,b],i)=>`<div data-start="${a}" data-end="${b}"><span>${String(i+1).padStart(2,'0')}</span><b>${s}</b></div>`).join('');
 const tracker=document.createElement('div');tracker.className='workorder-card';tracker.innerHTML='<div class="eyebrow">LIVE MATERIAL / 工单追踪</div><strong id="workOrderState"></strong><p id="materialDetail"></p><div id="stationChecks"></div><button id="followMaterial">定位当前物料</button><details><summary>查看23道工序与工位交接</summary><ol id="routeList"></ol></details>';$('viewport').after(tracker);
 $('routeList').innerHTML=plan.stages.filter(s=>!s.label.includes('工位交接')).map(s=>`<li data-at="${s.start}"><button title="${s.detail}">${s.label} <small>${s.start}–${s.end}s</small></button></li>`).join('');
 tracker.querySelectorAll('[data-at] button').forEach(b=>b.onclick=()=>{$('timeline').value=b.parentElement.dataset.at;$('timeline').dispatchEvent(new Event('input',{bubbles:true}));follow(Number(b.parentElement.dataset.at),true)});
 const shaft=model.getObjectByName('Flow_AX001');
 // A visible identity halo and label follow the same exported CAD workpiece.
 const marker=new T.Mesh(new T.TorusGeometry(.11,.003,5,42),new T.MeshBasicMaterial({color:0x75f0ca,depthTest:false}));marker.rotation.x=Math.PI/2;marker.renderOrder=10;model.add(marker);
 const cv=document.createElement('canvas');cv.width=512;cv.height=96;const ctx=cv.getContext('2d');ctx.fillStyle='#102a34ed';ctx.fillRect(0,0,512,96);ctx.strokeStyle='#6be4be';ctx.strokeRect(1,1,510,94);ctx.fillStyle='#c7f5e8';ctx.font='bold 32px sans-serif';ctx.fillText('AX-001  /  WO-001',24,61);const label=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(cv),depthTest:false}));label.scale.set(.46,.086,1);label.renderOrder=11;model.add(label);
 function phase(t){const s=plan.stages.find(s=>t>=s.start&&t<s.end)||plan.stages.at(-1);return {...s,key:String(s.start)}}
 function animate(t){if(!shaft)return;const p=shaft.getWorldPosition(new T.Vector3());marker.position.copy(p).add(new T.Vector3(0,.07,0));label.position.copy(p).add(new T.Vector3(0,.22,0));}
 function follow(t,force=false){const st=phase(t),id=st.start;if(!force&&id===followKey)return;followKey=id;prepareTourView(st.equipment);chooseGroup(st.equipment,false);let objects=[...(groups.get(st.equipment)||[])];if(shaft&&(st.equipment==='cad_assembly'||force)){const p=shaft.getWorldPosition(new T.Vector3());objects=objects.filter(o=>{const b=new T.Box3().setFromObject(o);return b.getCenter(new T.Vector3()).distanceTo(p)<.65&&b.getSize(new T.Vector3()).length()<1.6})}if(shaft)objects.push(shaft);focusItems(objects,new T.Vector3(.5,.68,1));}
 $('followMaterial').onclick=()=>follow(Number($('timeline').value),true);
 function update(t,running,completed){const st=phase(t),inMain=t>=144&&t<188,stored=t>=216;const done=plan.stages.filter(x=>!x.label.includes('工位交接')&&t>=x.end-.01).length;
 $('phaseLabel').textContent=st.label+' · '+st.state;$('workOrderState').textContent=`WO-001 · AX-001${t>=144?' + DR-001':''}`;
 $('materialDetail').textContent=st.detail;$('materialTrack').textContent=`物料 AX-001 ｜ ${st.state} ｜ ${done} / 23 工序完成${stored?' ｜ 合格套件已入库':''}`;
 $('cycleTime').textContent=`${t.toFixed(1)} / 264.0 s`;
 document.querySelectorAll('#processSteps [data-start]').forEach(o=>{o.classList.toggle('current',t>=+o.dataset.start&&t<+o.dataset.end);o.classList.toggle('past',t>=+o.dataset.end)});
 document.querySelectorAll('#routeList [data-at]').forEach(o=>o.classList.toggle('active',+o.dataset.at===st.start));
 $('stationChecks').innerHTML=Array.from({length:7},(_,i)=>`<span class="${t>=24+i*10?'done':t>=18+i*10?'current':''}">S${i+1} ${t>=24+i*10?'✓':t>=18+i*10?'作业':'待料'}</span>`).join('');
 $('systemState').textContent=t>=263.99?'工单完成 · 套件已入库':running?'连续生产中':'已暂停 / 可逐工序查看';
 const selected=$('equipment').value,active=selected===st.equipment;
 if(selected.startsWith('cad_')||selected==='process_transfer'){
 ['工单物料','到位互锁','本站状态','后续放行'].forEach((x,i)=>$('metricLabel'+i).textContent=x);
 const completedAt={cad_silo:18,cad_assembly:88,cad_accessories:110,cad_belt:216,process_transfer:216}[selected]||264,finished=t>=completedAt;const station=selected==='cad_assembly'?t>=18&&t<88:selected==='cad_silo'?t<18:selected==='cad_accessories'?t>=100&&t<110:selected==='cad_belt'?t>=200&&t<216:active;
 ['AX-001',station?'已到位':finished?'本站完成':'等待上游',station?'按工序动作':finished?'已完成 / 保持':'待料',station?'动作完成后放行':finished?'已交给下游':'待条件满足'].forEach((x,i)=>$(['palletState','vacuum','clampState','probeState'][i]).textContent=x);
 $('deviceState').textContent=(running?'运行 / ':'暂停 / ')+(station?st.state:finished?'本站完成 / 保持':'等待物料');
 }
 if(inMain){const q=(t-144)*48/44;$('vacuum').textContent=(q>=12&&q<19)||(q>=21&&q<28)?'吸附DR-001':'释放';$('palletState').textContent=q<10||q>=29&&q<36||q>=40?'套件输送':'托盘停稳';$('clampState').textContent=q>=19&&q<21?'检测座夹紧':'张开';$('probeState').textContent=q>=36&&q<40?'终检测量':q>=40?'通过':'待机'}
 $('pumpPhase').textContent=t<216?'等待套件入库 → 开放同工单泵样机验证':st.label;$('tourProgress').textContent=`当前：${st.label} · ${st.state}`;
 animate(t);
 }
 return{phase,update,follow,animate};
}

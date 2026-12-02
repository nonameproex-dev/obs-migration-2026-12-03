'use strict';
const W=720,H=1280,stageEl=document.getElementById('stage'),bubble=document.getElementById('bubble'),textEl=document.getElementById('text'),missing=document.getElementById('missing'),spark=document.getElementById('spark'),debug=document.getElementById('debug');
const qs=new URLSearchParams(location.search);if(qs.has('preview'))document.body.classList.add('grid');
let state=null,model=null,app=null,modelUrl='',failedUrl='',loading=false,params=[],lastBeat='',pos={x:560,y:990},target={...pos},lastTime=performance.now(),nextRoam=0,roamCell=0,beatStarted=0,dragging=false,lastLayout='',rendererError='';
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const locomotion=new HamsterMotion();let poseTargets={},rigSmooth={},poseClock=performance.now(),renderShape={hop:0,roll:0,sx:1,sy:1};
function fit(){stageEl.style.transform=`scale(${Math.min(innerWidth/W,innerHeight/H)})`;}
addEventListener('resize',fit);fit();
function moveTarget(nx,ny){let size=(state?.layout.size||.25)*W;target.x=clamp(nx*W,size*.58+16,W-size*.58-16);target.y=clamp(ny*H,size*.58+16,H-size*.58-16);}
async function loadModel(manifest){
 if(!manifest.ready||!manifest.url||manifest.url===modelUrl||manifest.url===failedUrl||loading)return;
 loading=true;
 try{
  if(!app){app=new PIXI.Application({width:W,height:H,backgroundAlpha:0,antialias:true,resolution:1,preserveDrawingBuffer:true});stageEl.prepend(app.view);}
  const next=await PIXI.live2d.Live2DModel.from(manifest.url,{autoInteract:false});
  if(model){app.stage.removeChild(model);model.destroy();}model=next;modelUrl=manifest.url;model.anchor.set(.5,.5);app.stage.addChild(model);
  const c=model.internalModel.coreModel;params=c._parameterIds||c._model?.parameters?.ids||[];
  model._naturalW=model.width;model._naturalH=model.height;
  locomotion.install(model);
  model.internalModel.on('beforeModelUpdate',()=>pose());missing.style.display='none';rendererError='';
 }catch(e){failedUrl=manifest.url;rendererError=String(e);missing.innerHTML='모델 로드 실패<br>제어판에서 확인';console.error(e)}finally{loading=false;}
}
function setp(id,value){if(params.includes(id))poseTargets[id]=value;}
function beatNow(){if(!state||Date.now()/1000>=state.expires)return null;let elapsed=Date.now()/1000-state.started;return state.beats.find(b=>elapsed>=b.offset&&elapsed<b.offset+b.duration)||null;}
function visualBeat(){
 let spoken=beatNow();if(spoken)return spoken;
 if(state?.presence?.listening)return {gesture:'lean',emotion:state.affect?.label||'curious',intensity:.3,gaze:'speaker',text:''};
 let r=state?.reaction;if(r&&Date.now()/1000<r.expires&&r.action!=='none')return {...r,gesture:r.action,text:''};
 return null;
}
function pose(){
 if(!model)return;poseTargets={};let t=performance.now()/1000,b=visualBeat(),phase=t-beatStarted,e=b?.emotion||state?.affect?.label||'neutral',g=b?.gesture;
 let blink=Math.pow(Math.max(0,Math.sin(t*.68)),30),eye=1-blink;
 setp('ParamEyeLOpen',eye);setp('ParamEyeROpen',eye);
 setp('ParamEyeLSmile',['happy','amused','proud'].includes(e)?1:0);setp('ParamEyeRSmile',['happy','amused','proud'].includes(e)?1:0);
 setp('ParamMouthForm',['happy','amused','proud'].includes(e)?1:['sad','concerned'].includes(e)?-.6:0);
 setp('ParamMouthOpenY',b?.text?(.08+.2*Math.abs(Math.sin(t*8))):(e==='surprised'?.35:0));
 setp('ParamBrowLY',['concerned','sad'].includes(e)?-.6:e==='surprised'?.6:0);setp('ParamBrowRY',['concerned','sad'].includes(e)?-.6:e==='surprised'?.6:0);
 setp('ParamCheek',e==='shy'?.8:0);setp('ParamEyeBallX',Math.sin(t*.45)*.3);setp('ParamEyeBallY',Math.sin(t*.28)*.15);
 setp('ParamAngleX',g==='look'?Math.sin(phase*1.4)*20:g==='shake'?Math.sin(phase*5)*14:Math.sin(t*.8)*4);
 setp('ParamAngleY',g==='nod'?Math.sin(phase*3)*12:Math.sin(t*.6)*3);
 setp('ParamAngleZ',g==='tilt'?Math.sin(phase)*16:g==='sway'?Math.sin(phase*2)*9:Math.sin(t*.5)*2);
 setp('ParamBodyAngleZ',g==='sway'?Math.sin(phase*2)*7:Math.sin(t*.65)*2);setp('ParamBreath',(Math.sin(t*2)+1)/2);
 setp('ParamArmLA',g==='wave'?Math.sin(phase*6)*18:0);setp('ParamArmRA',g==='wave'?Math.sin(phase*6+1)*18:0);
 setp('ParamBodyAngleX',g==='look'?Math.sin(phase*1.4)*10:0);setp('ParamBodyAngleY',g==='lean'?8:0);
 setp('ParamEarL',g==='tilt'?Math.sin(phase*2)*6:Math.sin(t*1.2));setp('ParamEarR',g==='tilt'?Math.sin(phase*2+1)*6:Math.sin(t*1.2+.5));
 setp('ParamWiskersL',e==='surprised'?5:0);setp('ParamWhiskersR',e==='surprised'?5:0);
 setp('ParamBaseY',g==='bounce'?Math.max(0,Math.sin(phase*4))*6:0);
 setp('ParamBrowLX',e==='concerned'?-.3:0);setp('ParamBrowRX',e==='concerned'?.3:0);
 setp('ParamBrowLAngle',e==='sad'?-.65:e==='proud'?.35:0);setp('ParamBrowRAngle',e==='sad'?-.65:e==='proud'?.35:0);
 setp('ParamBrowLForm',e==='curious'?.6:0);setp('ParamBrowRForm',e==='curious'?.2:0);
 setp('ParamTale',Math.sin(t*1.6)*3);
 const emotionPose={
  neutral:{ParamMouthForm:0},
  happy:{ParamMouthForm:1,ParamBrowLY:.25,ParamBrowRY:.25},
  amused:{ParamMouthForm:1,ParamEyeLOpen:eye*.45,ParamEyeROpen:eye*.45,ParamCheek:.25,ParamMouthOpenY:.45+Math.abs(Math.sin(t*7))*.25},
  curious:{ParamBrowLY:.85,ParamBrowRY:.2,ParamBrowLForm:.8,ParamMouthForm:.1},
  surprised:{ParamBrowLY:1,ParamBrowRY:1,ParamMouthOpenY:.8,ParamMouthForm:-.2,ParamWiskersL:8,ParamWhiskersR:8},
  concerned:{ParamBrowLAngle:-.7,ParamBrowRAngle:-.7,ParamBrowLY:.3,ParamBrowRY:.3,ParamMouthForm:-.35},
  sad:{ParamEyeLOpen:eye*.65,ParamEyeROpen:eye*.65,ParamMouthForm:-1,ParamBrowLY:-.7,ParamBrowRY:-.7,ParamBrowLAngle:-.9,ParamBrowRAngle:-.9},
  proud:{ParamMouthForm:.7,ParamBrowLAngle:.8,ParamBrowRAngle:.8,ParamBrowLY:-.2,ParamBrowRY:-.2,ParamEyeLOpen:eye*.8,ParamEyeROpen:eye*.8},
  shy:{ParamCheek:1,ParamMouthForm:.55,ParamEyeBallY:-.7,ParamBrowLY:.4,ParamBrowRY:.4,ParamEyeLOpen:eye*.75,ParamEyeROpen:eye*.75}
 }[e]||{};
 for(const [id,value] of Object.entries(emotionPose))setp(id,value);
 for(const [id,value] of Object.entries(locomotion.values))setp(id,value);
 if(b?.gaze){let gx=({speaker:0,chat:-.65,game:.65,away:-.9,center:0})[b.gaze];setp('ParamEyeBallX',gx||0);setp('ParamEyeBallY',b.gaze==='away'?.3:0);}
 const fatigue=state?.affect?.values?.fatigue||0;if(!b&&fatigue>.35){setp('ParamEyeLOpen',eye*(1-fatigue*.45));setp('ParamEyeROpen',eye*(1-fatigue*.45));}
 if(state?.layout.pose_manual){for(const [id,value] of Object.entries(state.layout.pose||{}))setp(id,value);}
 const now=performance.now(),dt=Math.min(.1,(now-poseClock)/1000);poseClock=now;const core=model.internalModel.coreModel,pp=core._model.parameters;
 for(const [id,target] of Object.entries(poseTargets)){
  const i=params.indexOf(id),manual=state?.layout.pose_manual;let value=target;
  if(!manual){let intensity=b?.intensity??state?.affect?.intensity??.5;if(!id.startsWith('ParamEye')&&!id.startsWith('ParamMouth'))value=pp.defaultValues[i]+(target-pp.defaultValues[i])*(.5+.5*intensity);}
  rigSmooth[id]=manual?value:(rigSmooth[id]??pp.defaultValues[i])+(value-(rigSmooth[id]??pp.defaultValues[i]))*(1-Math.exp(-dt*12));
  core.setParameterValueById(id,clamp(rigSmooth[id],pp.minimumValues[i],pp.maximumValues[i]));
 }
 window.hamsterRigApplied={tick:(window.hamsterRigApplied?.tick||0)+1,values:Object.fromEntries(params.map((id,i)=>[id,model.internalModel.coreModel._model.parameters.values[i]]))};
}
async function poll(){try{let r=await fetch('/state',{cache:'no-store'});if(!r.ok)throw Error('state '+r.status);window.__CONTROL_TOKEN=r.headers.get('X-Control-Token')||window.__CONTROL_TOKEN;state=await r.json();await loadModel(state.model);window.hamsterState=state;}catch(e){state=null;bubble.classList.remove('show');debug.textContent='연결 끊김 · 화면 재연결 중';}setTimeout(poll,220)}poll();
function frame(now){
 let dt=Math.min(.1,(now-lastTime)/1000);lastTime=now;
 if(state){
  let l=state.layout,size=l.size*W;stageEl.style.visibility=l.visible?'visible':'hidden';
  missing.style.display=!model&&qs.has('preview')?'block':'none';
  let layoutKey=[l.x,l.y,l.size].join('/');if(layoutKey!==lastLayout){moveTarget(l.x,l.y);lastLayout=layoutKey;nextRoam=now+9000;}
  if(l.roam&&!dragging&&now>nextRoam){
   const cells=[[.13,.1],[.5,.1],[.87,.1],[.87,.5],[.87,.9],[.5,.9],[.13,.9],[.13,.5],[.5,.5]];
   let c=cells[roamCell++%cells.length];moveTarget(c[0],c[1]);nextRoam=Infinity;
  }
  let beat=beatNow(),visual=visualBeat(),key=visual?(beat?state.id+'/'+beat.offset:state.presence?.listening?'listening':'r'+state.reaction.id):'';
  if(key!==lastBeat){lastBeat=key;beatStarted=now/1000;
   if(beat){textEl.textContent=beat.text;
    const expressions=state.model.expressions||[];let match=expressions.find(n=>new RegExp(({happy:'smile|happy|笑',amused:'smile|happy|笑',sad:'sad|悲',surprised:'surpris|驚',shy:'shy|照'})[beat.emotion]||'^$','i').test(n));
    if(model&&match)model.expression(match).catch(()=>{});
   }
  }
  bubble.classList.toggle('show',!!beat);
  const phase=now/1000-beatStarted,g=visual?.gesture;
  locomotion.update(dt,now/1000,pos,target,{...l,auto_actions:l.auto_actions!==false&&!state.presence?.listening},visual,size);
  if(l.roam&&nextRoam===Infinity&&Math.hypot(target.x-pos.x,target.y-pos.y)<2)nextRoam=now+9500;
  let hop=locomotion.jump;
  // The creator's ParamBaseY is declared but has no mesh keyforms in this asset.
  // Apply its jump value as a viewport translation without changing the model.
  if(state.layout.pose_manual)hop=-clamp(Number(state.layout.pose?.ParamBaseY||0),0,10)/10*size*.35;
  hop=Math.max(hop,size*.58+12-pos.y);
  let rot=locomotion.roll+(g==='shake'?Math.sin(phase*7)*.05:g==='lean'?-.08:0);
  const smooth=1-Math.exp(-dt*16),manual=l.pose_manual;
  for(const [k,v] of Object.entries({hop,roll:rot,sx:locomotion.sx,sy:locomotion.sy}))renderShape[k]=manual?v:renderShape[k]+(v-renderShape[k])*smooth;
  if(model){let ratio=size/Math.max(model._naturalW,model._naturalH);model.scale.set(ratio*renderShape.sx,ratio*renderShape.sy);model.position.set(pos.x+locomotion.offsetX,pos.y+renderShape.hop);model.rotation=renderShape.roll;}
  missing.style.left=(pos.x-size/2)+'px';missing.style.top=(pos.y-size/2+hop)+'px';missing.style.width=size+'px';missing.style.height=size+'px';missing.style.transform=`rotate(${rot}rad)`;
  const icons={happy:'✦',amused:'♪',curious:'?',surprised:'!',concerned:'♡',sad:'·',proud:'✧',shy:'♡',neutral:''};spark.textContent=beat?icons[beat.emotion]||'':'';spark.style.left=clamp(pos.x+size*.35,12,W-50)+'px';spark.style.top=clamp(pos.y-size*.55+hop,12,H-55)+'px';
  let bw=clamp(W-size*.4,280,450);bubble.style.width=bw+'px';let bh=bubble.offsetHeight;
  let bx=clamp(pos.x-bw/2,18,W-bw-18),above=pos.y-size*.58-bh-18;
  let by=above>20?above:pos.y+size*.58+18;by=clamp(by,18,H-bh-18);bubble.style.left=bx+'px';bubble.style.top=by+'px';
  debug.textContent=(model?'외부 Live2D 연결됨':'원본 햄스터 연결 대기')+' · '+(beat?beat.emotion+' / '+beat.gesture:'대기')+(rendererError?' · '+rendererError:'');
  window.hamsterDebug={pos:{...pos},target:{...target},renderPos:model?{x:model.x,y:model.y}:null,jumpOffset:hop,size,bubble:{x:bx,y:by,w:bw,h:bh},modelReady:!!model,params:[...params],rendererError,beat,motion:{action:locomotion.currentAction,phase:locomotion.phase,walk:locomotion.walk,speed:locomotion.speed,feet:locomotion.lastFoot}};
 }
 requestAnimationFrame(frame);
}requestAnimationFrame(frame);
stageEl.addEventListener('pointerdown',e=>{if(!qs.has('edit'))return;dragging=true;stageEl.setPointerCapture(e.pointerId);});
stageEl.addEventListener('pointermove',e=>{if(!dragging)return;let r=stageEl.getBoundingClientRect(),x=clamp((e.clientX-r.left)/r.width,0,1),y=clamp((e.clientY-r.top)/r.height,0,1);moveTarget(x,y);parent.postMessage({type:'hamster-drag',x,y},location.origin);});
stageEl.addEventListener('pointerup',()=>{dragging=false});stageEl.addEventListener('pointercancel',()=>{dragging=false});
setInterval(()=>{const d=window.hamsterDebug;if(!d)return;fetch('/api/renderer',{method:'POST',headers:{'Content-Type':'application/json','X-Control-Token':window.__CONTROL_TOKEN},body:JSON.stringify({client:qs.get('client')||'preview',build:'human-v4',ready:d.modelReady,error:d.rendererError,action:d.motion.action,emotion:d.beat?.emotion||state?.affect?.label||'neutral',bubble_text:d.beat?.text||'',visible_bubble:bubble.classList.contains('show')&&Number(getComputedStyle(bubble).opacity)>.5,turn:state?.id,pos:d.pos,feet:d.motion.feet,arms:locomotion.armPose,values:window.hamsterRigApplied?.values||{},shape:{jump:locomotion.jump,roll:locomotion.roll,sx:locomotion.sx,sy:locomotion.sy},reaction:state?.reaction,listening:state?.presence?.listening,model:modelUrl})}).catch(()=>{});},700);

'use strict';
// Runtime animation only. Original moc3/textures remain untouched.
class HamsterMotion {
 constructor(){this.phase=0;this.speed=0;this.walk=0;this.footBlend=0;this.dir={x:1,y:0};this.action='';this.actionStart=0;this.actionUntil=0;this.nextIdle=0;this.idleIndex=0;this.jump=0;this.roll=0;this.sx=1;this.sy=1;this.offsetX=0;this.values={};this.feet=[];this.arms=[];this.armPose=[];this.lastFoot=[];}
 install(model){
  const im=model.internalModel,d=im.coreModel._model.drawables;
  // Identify separated paws geometrically: below body, paired either side of centre.
  this.feet=Array.from(d.ids).map((id,i)=>{let v=im.getDrawableVertices(i),xs=[],ys=[];for(let j=0;j<v.length;j+=2){xs.push(v[j]);ys.push(v[j+1]);}return {i,id,x:(Math.min(...xs)+Math.max(...xs))/2,y:(Math.min(...ys)+Math.max(...ys))/2,w:Math.max(...xs)-Math.min(...xs),h:Math.max(...ys)-Math.min(...ys)};})
   .filter(f=>f.y>im.originalHeight*.79&&f.h<im.originalHeight*.09&&f.w>im.originalWidth*.08).sort((a,b)=>a.x-b.x);
  if(this.feet.length!==2){this.feet=[];console.warn('Paired foot meshes unavailable; gait disabled');}
  this.arms=Array.from(d.ids).map((id,i)=>{let v=im.getDrawableVertices(i),xs=[],ys=[];for(let j=0;j<v.length;j+=2){xs.push(v[j]);ys.push(v[j+1]);}return {i,id,x:(Math.min(...xs)+Math.max(...xs))/2,y:(Math.min(...ys)+Math.max(...ys))/2,w:Math.max(...xs)-Math.min(...xs),h:Math.max(...ys)-Math.min(...ys)};})
   .filter(f=>f.y>im.originalHeight*.55&&f.y<im.originalHeight*.65&&f.h<im.originalHeight*.12&&f.w<im.originalWidth*.15&&f.w>im.originalWidth*.08).sort((a,b)=>a.x-b.x);
  if(this.arms.length!==2)this.arms=[];
  const update=im.update.bind(im);let saved=[],orders=d.renderOrders.slice(),armCurrent=[null,null];
  im.update=(dt,now)=>{
   for(const s of saved)d.vertexPositions[s.i].set(s.vertices);
   d.renderOrders.set(orders);
   update(dt,now);saved=[];this.lastFoot=[];
   orders=d.renderOrders.slice();
   for(let n=0;n<this.feet.length;n++){
    const f=this.feet[n],v=d.vertexPositions[f.i];saved.push({i:f.i,vertices:v.slice()});
    const cycle=((this.phase/(Math.PI*2)+n*.5)%1+1)%1,stance=cycle<.56,u=stance?cycle/.56:(cycle-.56)/.44;
    const stride=(stance?.5-u:-.5+u*u*(3-2*u))*.0952*im.originalWidth*this.footBlend;
    const lift=stance?0:Math.sin(u*Math.PI)*im.originalHeight*.044*this.footBlend;
    const dx=stride*this.dir.x,dy=-stride*this.dir.y*.35-lift;
    const angle=(stance?-.05:Math.sin(u*Math.PI)*.30)*this.footBlend*(n?1:-1);
    let cx=0,cy=0;for(let j=0;j<v.length;j+=2){cx+=v[j];cy+=v[j+1];}cx/=v.length/2;cy/=v.length/2;
    const c=Math.cos(angle),s=Math.sin(angle);
    for(let j=0;j<v.length;j+=2){let x=v[j]-cx,y=v[j+1]-cy;v[j]=cx+x*c-y*s+dx/im.pixelsPerUnit;v[j+1]=cy+x*s+y*c-dy/im.pixelsPerUnit;}
    this.lastFoot.push({id:f.id,cycle,stance,dx,dy,lift});
   }
   for(let n=0;n<this.arms.length;n++){
    const desired=this.armPose[n]||{x:0,y:0,rotate:0};const alpha=1-Math.exp(-Math.min(.1,dt/1000)*16);
    const prev=armCurrent[n]||{x:0,y:0,rotate:0};const a=armCurrent[n]={x:prev.x+(desired.x-prev.x)*alpha,y:prev.y+(desired.y-prev.y)*alpha,rotate:prev.rotate+(desired.rotate-prev.rotate)*alpha};
    if(Math.abs(a.x)+Math.abs(a.y)+Math.abs(a.rotate)<.05)continue;
    const f=this.arms[n],v=d.vertexPositions[f.i];saved.push({i:f.i,vertices:v.slice()});
    let cx=0,cy=0;for(let j=0;j<v.length;j+=2){cx+=v[j];cy+=v[j+1];}cx/=v.length/2;cy/=v.length/2;
    const c=Math.cos(a.rotate||0),s=Math.sin(a.rotate||0);
    for(let j=0;j<v.length;j+=2){let x=v[j]-cx,y=v[j+1]-cy;v[j]=cx+x*c-y*s+a.x/im.pixelsPerUnit;v[j+1]=cy+x*s+y*c-a.y/im.pixelsPerUnit;}
   }
   // Raised paws pass in front of the face instead of vanishing behind it.
   const front=this.arms.filter((f,n)=>armCurrent[n]?.y< -150).map(f=>f.i);
   const lifted=this.feet.filter((f,n)=>this.lastFoot[n]?.lift>25).map(f=>f.i);
   if(front.length||lifted.length){const raised=new Set([...lifted,...front]);const sequence=Array.from(d.ids,(_,i)=>i).sort((a,b)=>orders[a]-orders[b]);const sorted=[...sequence.filter(i=>!raised.has(i)),...lifted,...front];sorted.forEach((index,order)=>d.renderOrders[index]=order);}
  };
 }
 update(dt,t,pos,target,l,beat,size){
  // Reactions must finish even when the roaming target is far away.
  let action='',elapsed=0;
  if(beat){action=beat.gesture;elapsed=t-beatStarted;this.nextIdle=t+2;this.actionUntil=0;}
  else if(l.auto_actions!==false&&!l.pose_manual){
   if(t>=this.nextIdle&&t>=this.actionUntil){
    const catalog=[['sniff',3.2],['wave',3.4],['groom',4],['nod',3.2],['stretch',3.5],['tilt',3.2],['dance',4.5],['look',3.5],['cheer',3.4],['lean',3.2],['sleep',4.5],['shake',3.2],['peek',3.5],['sway',3.5],['bow',3.2],['think',3.5],['bounce',3.4]];
    const item=catalog[this.idleIndex++%catalog.length];this.action=item[0];this.actionStart=t;this.actionUntil=t+item[1];this.nextIdle=this.actionUntil+3.5;
   }
   if(t<this.actionUntil){action=this.action;elapsed=t-this.actionStart;}
  }
  const reacting=!!action&&!l.pose_manual;
  const manual=!!l.pose_manual,dx=target.x-pos.x,dy=target.y-pos.y,dist=Math.hypot(dx,dy);
  const maxSpeed=size*.24*l.speed,desired=manual||reacting||dist<1?0:Math.min(maxSpeed,Math.sqrt(dist*maxSpeed*2));
  this.speed+=(desired-this.speed)*Math.min(1,dt*5);
  let travel=Math.min(dist,this.speed*dt);
  if(dist>1&&!manual&&!reacting){this.dir={x:dx/dist,y:dy/dist};pos.x+=this.dir.x*travel;pos.y+=this.dir.y*travel;}
  else {travel=0;this.speed=0;}
  this.walk+=(clamp(this.speed/(maxSpeed*.55),0,1)-this.walk)*Math.min(1,dt*10);
  this.phase+=travel/(size*.17)*Math.PI*2;
  this.currentAction=manual?'manual':action|| (this.walk>.2?'walk':'breathe');
  const p=this.phase,s=Math.sin(p),stride=Math.sin(p*2),w=manual?0:this.walk;
  this.footBlend=w;
  this.jump=-Math.abs(stride)*size*.021*w;
  this.offsetX=s*size*.012*w;this.roll=s*.045*w;this.sx=1;this.sy=1;
  this.values={};this.armPose=[];const v=this.values;
  if(w>.01){Object.assign(v,{ParamBodyAngleX:this.dir.x*7*w,ParamBodyAngleY:this.dir.y*-5*w,ParamBodyAngleZ:s*6*w,ParamAngleX:this.dir.x*12*w,ParamAngleY:3*w+stride*3*w,ParamAngleZ:-s*4*w,ParamArmLA:s*26*w,ParamArmRA:-s*26*w,ParamEarL:-stride*7*w,ParamEarR:stride*7*w,ParamTale:-s*8*w});}
  if(!manual&&action&&w<.65){
   const a=Math.sin(elapsed*5),slow=Math.sin(elapsed*2.5),envelope=Math.min(1,elapsed*3),put=x=>Object.assign(v,x);
   if(action==='nod')put({ParamAngleY:Math.sin(elapsed*4)*25,ParamBodyAngleY:Math.sin(elapsed*4)*7,ParamAngleZ:3,ParamEarL:-Math.sin(elapsed*4)*6,ParamEarR:-Math.sin(elapsed*4)*6});
   if(action==='tilt'){this.roll=slow*.06;put({ParamAngleZ:slow*27,ParamBodyAngleZ:slow*7,ParamEyeBallX:-slow*.7,ParamBrowLY:.7,ParamBrowRY:-.1,ParamEarL:slow*9,ParamEarR:-slow*9});this.armPose=[{x:100,y:-180,rotate:-.3},null];}
   if(action==='sway'){this.roll=slow*.09;this.phase+=dt*3;this.footBlend=.3;put({ParamAngleZ:-slow*20,ParamBodyAngleZ:slow*10,ParamArmLA:slow*28,ParamArmRA:-slow*28,ParamEarL:a*7,ParamEarR:-a*7});}
   if(action==='lean'){this.roll=-.11+slow*.015;put({ParamAngleX:-20,ParamAngleZ:-18+slow*4,ParamBodyAngleY:8,ParamBodyAngleX:-8,ParamEyeBallX:-.7,ParamEarL:8+slow*2,ParamEarR:-5,ParamBrowLY:.6});this.armPose=[{x:-160,y:-430+slow*25,rotate:-.8},null];}
   if(action==='shake'){let no=Math.sin(elapsed*6);put({ParamAngleX:no*28,ParamBodyAngleX:-no*7,ParamAngleZ:4,ParamEyeBallX:no*.8,ParamEarL:no*8,ParamEarR:-no*8,ParamBrowLY:-.3,ParamBrowRY:-.3});this.armPose=[{x:-180,y:-100,rotate:-.5},{x:180,y:-100,rotate:.5}];}
   if(action==='look')put({ParamAngleX:slow*30,ParamAngleY:Math.sin(elapsed*1.8)*12,ParamBodyAngleX:slow*10,ParamEyeBallX:slow,ParamEyeBallY:Math.sin(elapsed*1.8)*.5,ParamEarL:8,ParamEarR:8});
   if(action==='sniff')put({ParamAngleY:-9+Math.sin(elapsed*11)*3,ParamEyeBallY:-.65,ParamWiskersL:Math.sin(elapsed*13)*9,ParamWhiskersR:-Math.sin(elapsed*13)*9,ParamMouthOpenY:.08,ParamEarL:6,ParamEarR:6});
   if(action==='groom'){this.armPose=[{x:180,y:-470-Math.sin(elapsed*9)*100,rotate:-.5},{x:-180,y:-470-Math.sin(elapsed*9+1)*100,rotate:.5}];put({ParamArmLA:-24+Math.sin(elapsed*9)*6,ParamArmRA:24-Math.sin(elapsed*9+1)*6,ParamAngleY:-14,ParamEyeLOpen:.35,ParamEyeROpen:.35,ParamAngleZ:a*6,ParamMouthForm:1});}
   if(action==='stretch'){this.sx=1-.045*Math.sin(Math.min(elapsed/3.5,1)*Math.PI);this.sy=1+.09*Math.sin(Math.min(elapsed/3.5,1)*Math.PI);put({ParamArmLA:-30*envelope,ParamArmRA:30*envelope,ParamAngleY:18*envelope,ParamBodyAngleY:-7,ParamEyeLOpen:.2,ParamEyeROpen:.2,ParamMouthOpenY:.6});}
   if(action==='dance'){this.footBlend=.8;this.phase+=dt*9;this.roll=slow*.12;this.jump=-Math.abs(a)*size*.035;put({ParamBodyAngleZ:slow*10,ParamArmLA:a*30,ParamArmRA:Math.sin(elapsed*5+1.2)*30,ParamAngleZ:-slow*18,ParamMouthForm:1,ParamEyeLSmile:1,ParamEyeRSmile:1,ParamEarL:a*8,ParamEarR:-a*8});}
   if(action==='cheer'){this.jump=-Math.abs(Math.sin(elapsed*5))*size*.13;put({ParamArmLA:-30,ParamArmRA:30,ParamMouthForm:1,ParamMouthOpenY:.45,ParamEyeLSmile:1,ParamEyeRSmile:1,ParamEarL:a*8,ParamEarR:-a*8});}
   if(action==='bounce'){let hop=Math.abs(Math.sin(elapsed*4));this.jump=-hop*size*.15;this.sx=1+.07*(1-hop);this.sy=1-.07*(1-hop);put({ParamAngleY:hop*12,ParamBodyAngleY:(1-hop)*8,ParamArmLA:-hop*20,ParamArmRA:hop*20,ParamEarL:-a*9,ParamEarR:-a*9});}
   if(action==='sleep'){let e=Math.min(1,elapsed);this.sy=1-.055*e;this.sx=1+.035*e;this.roll=slow*.025;put({ParamEyeLOpen:.05,ParamEyeROpen:.05,ParamAngleY:-16,ParamBodyAngleY:6,ParamArmLA:8,ParamArmRA:-8,ParamBreath:(Math.sin(elapsed*2)+1)/2});}
   if(action==='peek')put({ParamAngleX:slow*28,ParamBodyAngleX:slow*10,ParamEyeBallX:slow,ParamEyeBallY:.3,ParamEarL:9,ParamEarR:-4,ParamBrowLY:.6,ParamBrowRY:.6});
   if(action==='bow'){let bend=Math.sin(Math.min(elapsed/3,1)*Math.PI);put({ParamAngleY:-30*bend,ParamBodyAngleY:10*bend,ParamArmLA:12*bend,ParamArmRA:-12*bend,ParamEyeLOpen:1-bend*.85,ParamEyeROpen:1-bend*.85});this.sy=1-bend*.08;}
   if(action==='wave')put({ParamArmLA:-25,ParamArmRA:Math.sin(elapsed*8)*30,ParamAngleZ:8,ParamEarR:a*8,ParamMouthForm:1});
   if(action==='think')put({ParamArmLA:-25,ParamArmRA:10,ParamAngleZ:18+slow*3,ParamEyeBallX:.6+slow*.2,ParamEyeBallY:.5,ParamBrowLY:.8,ParamBrowRY:-.3});
   if(action==='think')this.armPose=[{x:210,y:-510+Math.sin(elapsed*3)*35,rotate:-.65+Math.sin(elapsed*4)*.1},null];
   if(action==='wave')this.armPose=[null,{x:230+Math.sin(elapsed*8)*100,y:-500,rotate:Math.sin(elapsed*8)*.55}];
   if(action==='cheer')this.armPose=[{x:-180,y:-540,rotate:-1},{x:180,y:-540,rotate:1}];
   if(action==='bounce')this.armPose=[{x:-120,y:-180,rotate:-.4},{x:120,y:-180,rotate:.4}];
   if(action==='stretch')this.armPose=[{x:-200*envelope,y:-350*envelope,rotate:-.8*envelope},{x:200*envelope,y:-350*envelope,rotate:.8*envelope}];
   if(action==='dance')this.armPose=[{x:-180,y:-260-a*200,rotate:-.7-a*.3},{x:180,y:-260+a*200,rotate:.7-a*.3}];
   for(const arm of this.armPose)if(arm){arm.x*=envelope;arm.y*=envelope;arm.rotate*=envelope;}
  }
  if(manual){this.values={};this.walk=0;this.jump=-clamp(Number(l.pose?.ParamBaseY||0),0,10)/10*size*.35;this.roll=0;this.sx=this.sy=1;}
 }
}

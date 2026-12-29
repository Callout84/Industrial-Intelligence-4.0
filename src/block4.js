/* Titanium Industrial — original procedural Three.js r160 factory model.
   No external meshes, textures, network requests or simulated live telemetry. */
(function(global){
"use strict";
const T=global.THREE;
const COLORS={normal:0x10b981,attention:0xf59e0b,critical:0xef4444,unavailable:0x627184,selected:0x38bdf8};
const CSSCOLORS={normal:'#10b981',attention:'#f59e0b',critical:'#ef4444',unavailable:'#94a3b8',selected:'#38bdf8'};
const STATUS={normal:'Normal',attention:'Atenção',critical:'Crítico',unavailable:'Sem recorte'};
class FactoryTwin {
 constructor(machines,onSelect,onSector){
  this.machines=machines; this.onSelect=onSelect;this.onSector=onSector;this.sector='all';this.sectorGroups={};this.forklift=null;this.geometryCache=new Map();this.materialCache=new Map();this.el=document.querySelector('#factory3d');this.two=document.querySelector('#factory2d');this.stage=document.querySelector('#factory-stage');this.objects={};this.states={};this.selected=null;this.mode='history';this.is2D=false;this.view='iso';this.pointer=new Map();this.az=0.63;this.elev=0.74;this.distance=97;this.target=new T.Vector3(0,-3,1);this.actors=[];this.supportWorkers={maintenance:[],quality:[],logistics:[]};this.belts=[];this.simFrame=null;this.motion=false;this.lastTick=0;this.clock=0;this.lastFrameAt=0;this.diagnostics={renderCount:0,animationCount:0};
  this.tryRender();this.create2D();
  this.observer=new ResizeObserver(()=>{if(!this.is2D)this.render()});this.observer.observe(this.stage);
  const tick=(now)=>{requestAnimationFrame(tick);const f=this.simFrame;if(!this.renderer||this.is2D||!this.motion||!f?.playing||this.mode!=='scenario'||!f.on||!this.stage.getClientRects().length||document.hidden)return;if(now-this.lastTick<42)return;this.lastTick=now;if(now-this.lastShadowUpdate>800){this.renderer.shadowMap.needsUpdate=true;this.lastShadowUpdate=now;}
   // The visualization interpolates at most one temporal update. A single clock drives all motion.
   const v=Math.min(10080,Number(f.virtualMinute||0)+Math.min(120,Math.max(0,now-this.lastFrameAt))*.12*(Number(f.speed)||1));
   this.animate(v/60);this.render();
  };requestAnimationFrame(tick);
 }
 tryRender(){
  try{
    this.renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power',preserveDrawingBuffer:true});
    this.renderer.setPixelRatio(Math.min(1.5,devicePixelRatio||1));this.renderer.outputColorSpace=T.SRGBColorSpace;this.renderer.toneMapping=T.ACESFilmicToneMapping;this.renderer.toneMappingExposure=1.3;this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=T.PCFSoftShadowMap;this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;this.lastShadowUpdate=0;
    this.renderer.domElement.setAttribute('aria-label','Maquete 3D; arraste para girar e use os controles para navegar.');this.renderer.domElement.setAttribute('tabindex','0');this.el.appendChild(this.renderer.domElement);
    this.scene=new T.Scene();this.scene.fog=new T.FogExp2(0x0b1723,0.0055);this.camera=new T.PerspectiveCamera(37,1,0.1,250);
    this.ray=new T.Raycaster();this.setupScene();this.bind();this.render();return true;
  }catch(err){this.renderError=String(err);this.renderer=null;this.set2D(true);return false;}
 }
 mat(c,metal=0.3,rough=.55){let k=[c,metal,rough].join('|');if(!this.materialCache.has(k))this.materialCache.set(k,new T.MeshStandardMaterial({color:c,metalness:metal,roughness:rough}));return this.materialCache.get(k)}
 geometry(key,make){if(!this.geometryCache.has(key))this.geometryCache.set(key,make());return this.geometryCache.get(key)}
 box(parent,w,h,d,x,y,z,material,shade=true){let o=new T.Mesh(this.geometry('b|'+w+'|'+h+'|'+d,()=>new T.BoxGeometry(w,h,d)),material);o.position.set(x,y,z);o.castShadow=shade;o.receiveShadow=true;parent.add(o);return o}
 cyl(parent,r1,r2,h,x,y,z,material,rot=0){let o=new T.Mesh(this.geometry('c|'+r1+'|'+r2+'|'+h,()=>new T.CylinderGeometry(r1,r2,h,12)),material);o.position.set(x,y,z);o.rotation.z=rot;o.castShadow=true;o.receiveShadow=true;parent.add(o);return o;}
 label(text,{color='#b6d0e4',bg='#0a1d2cdd',size=44,scale=1}={}){
   const c=document.createElement('canvas'),ctx=c.getContext('2d');ctx.font='700 '+size+'px Arial';c.width=Math.ceil(ctx.measureText(text).width+34);c.height=size+26;ctx.fillStyle=bg;ctx.fillRect(0,0,c.width,c.height);ctx.strokeStyle='#4b6b82';ctx.lineWidth=2;ctx.strokeRect(1,1,c.width-2,c.height-2);ctx.fillStyle=color;ctx.font='700 '+size+'px Arial';ctx.textBaseline='middle';ctx.fillText(text,17,c.height/2);
   let tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;let sprite=new T.Sprite(new T.SpriteMaterial({map:tex,depthTest:false,transparent:true}));sprite.scale.set(c.width/100*scale,c.height/100*scale,1);sprite.renderOrder=20;return sprite;
 }
 setupScene(){
   const s=this.scene;let ambient=new T.HemisphereLight(0xe8f5ff,0x516678,2.45);s.add(ambient);let key=new T.DirectionalLight(0xffead5,3.9);key.position.set(-25,50,26);key.castShadow=true;key.shadow.mapSize.set(1024,1024);Object.assign(key.shadow.camera,{left:-45,right:45,top:45,bottom:-45,near:1,far:130});key.shadow.bias=-.0006;s.add(key);let rim=new T.DirectionalLight(0x79c8ff,1.4);rim.position.set(45,30,-35);s.add(rim);
   this.matMetal=this.mat(0x8ca4b7,.68,.38);this.matSteel=this.mat(0x425b70,.58,.52);this.matDark=this.mat(0x223543,.25,.66);this.matMachine=this.mat(0xadc0c9,.45,.42);this.matBlue=this.mat(0x2272a3,.5,.42);this.matAmber=this.mat(0xd9a744,.22,.5);this.matBlack=this.mat(0x101d27,.2,.7);this.matConcrete=this.mat(0x3b4953,.1,.95);this.matGlass=new T.MeshStandardMaterial({color:0x44789a,metalness:.4,roughness:.16,transparent:true,opacity:.55});this.matFloor=this.mat(0x33485a,.12,.9);this.matHiVis=this.mat(0xeac34e,.05,.65);this.matBoot=this.mat(0x131d28,.05,.9);this.matSkin=this.mat(0xc3a38b,.04,.87);this.matCardboard=this.mat(0xbea177,.02,.9);this.matRaw=this.mat(0x6ea7b8,.72,.35);
   this.box(s,59,.6,46,0,-.42,0,this.matSteel);this.box(s,57,.12,44,0,-.05,0,this.matConcrete,false);
   const grid=new T.GridHelper(56,28,0x526577,0x425362);grid.position.y=.02;grid.scale.z=44/56;s.add(grid);
   const zoneMat=[this.mat(0x405869,.1,.8),this.mat(0x354e5e,.1,.8),this.mat(0x324f55,.1,.8)];const zoneNames=['01  USINAGEM','02  MONTAGEM','03  EMBALAGEM'];[-9,2,13].forEach((z,i)=>{this.box(s,50,.05,9.2,0,.03,z,zoneMat[i],false);let l=this.label(zoneNames[i],{size:42,scale:1.45});l.position.set(-22,2.1,z+4.3);s.add(l);});
   // Perimeter walkways / safety marks.
   [-26,26].forEach(x=>{this.box(s,.2,.04,42,x,.08,0,this.matAmber,false);for(let z=-20;z<21;z+=3.3)this.box(s,.6,.04,1.7,x+(x<0?1:-1),.09,z,this.matAmber,false)});
   [-14.25,-3.5,7.5,18.8].forEach(z=>{this.box(s,51,.035,.18,0,.08,z,this.matAmber,false);for(let x=-24;x<25;x+=3.4)this.box(s,2,.04,.45,x,.09,z+.6,this.matDark,false)});
   // Back wall, open cutaway. Windows and roof trusses delineate building.
   this.box(s,57,2.8,.5,0,1.4,-22,this.matSteel);this.box(s,.5,2.8,43,-28.5,1.4,-.3,this.matSteel);
   for(let x=-26;x<28;x+=8.7){this.box(s,.42,8,.5,x,4,-22,this.matMetal);this.box(s,5.8,2,.16,x+2.5,4,-21.7,this.matGlass,false);this.box(s,5.8,.16,.25,x+2.5,3,-21.5,this.matMetal,false);}
   for(let z=-20;z<22;z+=9)this.box(s,.45,5.5,.45,-28.5,2.75,z,this.matMetal);
   this.box(s,56,.45,.55,0,8,-22,this.matMetal);this.box(s,.45,.5,42,-28.5,5.3,0,this.matMetal);
   // Distinct support areas, fixtures, crates and dock.
   this.supportArea('MANUTENÇÃO',-19,-18,12,5,'maint','Manutenção');
   this.supportArea('QUALIDADE',-5,-18,12,5,'quality','Qualidade');
   this.supportArea('ALMOXARIFADO',10,-18,14,5,'rack','Almoxarifado');
   this.supportArea('ESTOQUE',22,-18,9,5,'rack','Estoque');
   this.supportArea('DOCA DE EXPEDIÇÃO',8,20.5,22,3.6,'dock','Doca de expedição');
   this.supportArea('RECEPÇÃO / INSUMOS',-17,20.5,15,3.6,'rack','Recepção');
   // Equipment groups/icons; connecting conveyors are conceptual handling lanes.
   for(const m of this.machines) this.makeMachine(m);
   this.conveyor(-.8,17.35,43,.9,'finished');this.conveyor(-.8,-13.55,43,.75,'raw');
   // Separate aisle, outside the workstation footprints. Forklift route is a conceptual material-flow icon, not a counted employee.
   this.box(s,.12,.035,33.8,23.7,.09,2.2,this.matAmber,false);this.box(s,.12,.035,33.8,26.1,.09,2.2,this.matAmber,false);
   this.forklift=this.makeForklift();
   // Small staging pallets beside the ends of the conveyor; outside all machine footprints.
   for(const [z,material] of [[-13.55,this.matRaw],[17.35,this.matCardboard]]){
      this.box(s,1.9,.14,1.35,-23.3,.15,z,this.matSteel,false);this.box(s,.85,.55,.85,-23.3,.5,z,material);
      this.box(s,1.9,.14,1.35,22,.15,z,this.matSteel,false);this.box(s,.85,.55,.85,22,.5,z,material);
   }
   for(let k of ['maintenance','quality','logistics']){
      const positions=k==='maintenance'?[[-23,-16],[-19,-16],[-15,-16]]:k==='quality'?[[-9,-16],[-5,-16],[-1,-16]]:[[7,-16],[12,-16],[20,-16],[3,19.4],[9,19.4],[15,19.4]];
      for(let [x,z] of positions)this.supportWorkers[k].push(this.worker(x,z,s,k));
   }
 }
 supportArea(name,x,z,w,d,kind,sector){
   let g=new T.Group();g.position.set(x,0,z);g.userData.sector=sector;this.sectorGroups[sector]={group:g,x,z};this.scene.add(g);const mat=this.mat(0x415565,.1,.9);this.box(g,w,.09,d,0,.06,0,mat,false);this.box(g,w,.14,.12,0,.12,-d/2,this.matAmber,false);this.box(g,.12,.14,d,-w/2,.12,0,this.matAmber,false);this.box(g,.12,.14,d,w/2,.12,0,this.matAmber,false);
   if(kind==='maint'||kind==='quality'){
     for(let p of [-w*.23,w*.23]){this.box(g,3.6,.16,1.35,p,1.55,-.35,this.matMetal);for(let a of [-1.5,1.5])this.box(g,.17,1.5,.17,p+a,.77,-.35,this.matSteel);this.box(g,1.3,1.45,.3,p,2.5,-.8,this.matDark);this.box(g,1.12,.78,.1,p,2.62,-.6,this.matBlue);for(let a of [-.4,.4])this.box(g,.55,.35,.6,p+a,1.85,.1,this.matAmber);}
   }else if(kind==='rack'){
     for(let p of [-w*.25,w*.25]){for(let i of [-1,1])for(let j of [-1,1])this.box(g,.14,3.1,.14,p+i*1.5,1.55,j*.75,this.matSteel);for(let h of [.4,1.6,2.8]){this.box(g,3.3,.14,1.75,p,h,0,this.matMetal);for(let q of [-.9,0,.9])this.box(g,.72,.72,1.05,p+q,h+.43,0,this.mat(0xa68b65,.02,.9));}}
   }else{this.box(g,9,.3,1.3,0,.2,-.8,this.matSteel);for(let p of [-6,-4,6,4])this.box(g,1.4,.95,1.35,p,.53,.45,this.mat(0xb09668,.1,.8));this.box(g,4.7,1.3,1.8,0,1.05,.5,this.matBlue);}
   let l=this.label(name,{size:40,scale:1.5,color:'#c9dce9'});l.position.set(0,4.0,0);g.add(l);
 }
 conveyor(x,z,len,depth,kind){
   let g=new T.Group();g.position.set(x,.25,z);this.scene.add(g);
   this.box(g,len,.16,depth,0,.75,0,this.matSteel);this.box(g,len,.13,.08,0,1.08,-depth/2,this.matDark,false);this.box(g,len,.13,.08,0,1.08,depth/2,this.matDark,false);
   for(let i=-len/2+.3;i<len/2-.3;i+=1.05){let c=this.cyl(g,.19,.19,depth*.92,i,.89,0,this.matMetal,0);c.rotation.x=Math.PI/2;}
   for(let p=-len/2+1;p<len/2;p+=5){this.box(g,.18,.85,.18,p,.35,-depth*.3,this.matDark);this.box(g,.18,.85,.18,p,.35,depth*.3,this.matDark);}
   const items=[];for(let i=0;i<10;i++){
      const item=new T.Group();g.add(item);item.position.set(-len/2+1+i*(len-2)/10,1.12,0);
      if(kind==='raw'){this.box(item,.64,.11,.52,0,.04,0,this.matSteel,false);let cylinder=this.cyl(item,.21,.21,.23,0,.2,0,this.matRaw);cylinder.castShadow=false;}
      else{this.box(item,.62,.44,.57,0,.22,0,this.matCardboard,false);this.box(item,.21,.012,.57,0,.449,0,this.matDark,false);}
      items.push(item);
   }this.belts.push({items,len,kind});
 }
 makeForklift(){
   const g=new T.Group();this.scene.add(g);g.position.set(25,0,-13.3);
   // Two axle pairs, dense body, protective operator cage, mast, forks and visibly loaded pallet.
   this.box(g,1.12,.47,1.8,0,.48,0,this.matAmber);this.box(g,1.03,.54,.72,0,.87,-.5,this.matAmber);
   this.box(g,.7,.28,.5,0,.84,.24,this.matDark);this.box(g,.86,.12,.78,0,1.94,-.08,this.matSteel);
   for(const x of [-.39,.39])for(const z of [-.4,.39])this.box(g,.085,1.13,.085,x,1.35,z,this.matSteel,false);
   const wheels=[];for(const x of [-.53,.53])for(const z of [-.62,.62]){const w=new T.Group();w.position.set(x,.25,z);g.add(w);let tyre=this.cyl(w,.27,.27,.19,0,0,0,this.matBoot,Math.PI/2);tyre.castShadow=false;this.cyl(w,.13,.13,.205,0,0,0,this.matSteel,Math.PI/2).castShadow=false;wheels.push(w);}
   for(const x of [-.35,.35])this.box(g,.12,1.72,.11,x,1.0,.93,this.matSteel);
   this.box(g,.8,.12,.12,0,1.86,.93,this.matMetal);const carriage=new T.Group();g.add(carriage);carriage.position.set(0,.28,1.0);
   this.box(carriage,.8,.12,.18,0,0,0,this.matDark);for(const x of [-.27,.27])this.box(carriage,.14,.09,.92,x,-.02,.49,this.matSteel);
   const payload=new T.Group();carriage.add(payload);this.box(payload,.78,.10,.72,0,.05,.48,this.matDark,false);this.box(payload,.70,.43,.62,0,.32,.48,this.matCardboard);
   this.box(payload,.12,.012,.62,0,.542,.48,this.matSteel,false);
   const light=this.cyl(g,.09,.09,.18,0,2.13,-.1,this.matHiVis);light.castShadow=false;
   g.visible=false;return {group:g,wheels,carriage,payload};
 }
 worker(x,z,parent=this.scene,role='production'){
   const group=new T.Group();group.position.set(x,.1,z);parent.add(group);
   const shirt=this.mat(({production:0xd99a37,maintenance:0x38bdf8,quality:0x10b981,logistics:0xa78bfa})[role],.05,.68);
   const pants=this.mat(0x253849,.04,.85),arms=[],legs=[];
   const pelvis=this.box(group,.38,.21,.28,0,.75,0,pants,false);
   this.box(group,.48,.55,.30,0,1.12,0,shirt);this.box(group,.40,.065,.014,0,1.12,.158,this.matHiVis,false);
   this.box(group,.39,.06,.014,0,1.29,.158,this.matHiVis,false);
   this.cyl(group,.073,.075,.16,0,1.43,0,this.matSkin).castShadow=false;
   const head=new T.Mesh(this.geometry('head',()=>new T.SphereGeometry(.15,10,8)),this.matSkin);head.position.set(0,1.56,0);group.add(head);
   let helmet=new T.Mesh(this.geometry('helmet',()=>new T.SphereGeometry(.174,12,6,0,Math.PI*2,0,Math.PI/2)),this.matHiVis);helmet.position.set(0,1.64,0);group.add(helmet);
   this.cyl(group,.188,.188,.032,0,1.64,0,this.matHiVis).castShadow=false;this.box(group,.25,.025,.11,0,1.64,.16,this.matHiVis,false);
   for(let side of [-1,1]){
      const shoulder=new T.Group();shoulder.position.set(side*.29,1.31,0);group.add(shoulder);
      this.box(shoulder,.13,.26,.14,0,-.13,0,shirt,false);
      const elbow=new T.Group();elbow.position.set(0,-.25,0);shoulder.add(elbow);this.box(elbow,.105,.23,.12,0,-.115,0,shirt,false);this.box(elbow,.105,.105,.12,0,-.27,0,this.matSkin,false);
      arms.push({shoulder,elbow});
      const hip=new T.Group();hip.position.set(side*.115,.75,0);group.add(hip);this.box(hip,.145,.34,.17,0,-.17,0,pants,false);
      const knee=new T.Group();knee.position.y=-.33;hip.add(knee);this.box(knee,.125,.32,.15,0,-.16,0,pants,false);this.box(knee,.16,.12,.27,0,-.34,.055,this.matBoot,false);legs.push({hip,knee});
   }
   // Equipment carried by support technicians only. No worker IDs or asserted measurements.
   if(role==='quality')this.box(arms[0].elbow,.16,.205,.045,0,-.28,.08,this.matDark,false);
   if(role==='maintenance')this.box(arms[1].elbow,.095,.24,.09,0,-.3,.035,this.matMetal,false);
   group.userData={...group.userData,arms,legs,baseX:x,baseZ:z,baseY:.1,phase:this.actors.length*.72,role};
   this.actors.push(group);return group;
 }
 poseWorker(w,walk,phase,operating){
   const u=w.userData,action=walk?Math.sin(phase*7):0;w.position.y=u.baseY+(walk?.035*Math.abs(action):0);
   for(let i=0;i<2;i++){
      let sign=i?1:-1, a=u.arms[i],l=u.legs[i];
      a.shoulder.rotation.x=walk?sign*.55*action:operating?-.64+Math.sin(phase*3+i*1.3)*.22:0;
      a.elbow.rotation.x=walk?-.20:operating?-0.85-Math.sin(phase*3+i)*.18:0;
      l.hip.rotation.x=walk?-sign*.57*action:0;
      l.knee.rotation.x=walk?Math.max(0,sign*action)*.65:0;
   }
 }
 makeMachine(m){
   const g=new T.Group();g.position.set(m.x,0,m.z);g.userData.machine=m.machine_id;this.scene.add(g);
   const idx=Number(m.machine_id.replace(/[^0-9]/g,''))||1,type=(idx-1)%4;let mechanism=null,cartons=[],spindle=null;
   const floor=this.box(g,8,.12,7.4,0,.1,0,this.matDark);floor.userData.machine=m.machine_id;
   const outlineMat=new T.MeshStandardMaterial({color:COLORS.unavailable,emissive:COLORS.unavailable,emissiveIntensity:.45,roughness:.35});
   const rimParts=[this.box(g,8,.1,.12,0,.16,-3.7,outlineMat),this.box(g,8,.1,.12,0,.16,3.7,outlineMat),this.box(g,.12,.1,7.4,-4,.16,0,outlineMat),this.box(g,.12,.1,7.4,4,.16,0,outlineMat)];
   // Metal base, enclosed working cell, panels and access gates.
   this.box(g,5.8,.65,3.75,-.2,.5,-.35,this.matSteel);
   if(m.line==='Montagem'){
     this.box(g,4.7,.65,3,-.1,1.05,-.4,this.matMachine);this.box(g,2,.25,2,1,1.6,-.2,this.matSteel);this.cyl(g,.6,.7,.5,-1.25,1.73,.3,this.matAmber);
     // Articulated robotic cell: base, shoulder, elbow, wrist/gripper and a symbolic handled part.
     mechanism=new T.Group();mechanism.position.set(-1.25,1.77,.3);g.add(mechanism);
     this.cyl(mechanism,.48,.56,.27,0,.1,0,this.matSteel);const shoulder=new T.Group();shoulder.position.y=.24;mechanism.add(shoulder);
     this.cyl(shoulder,.30,.35,1.20,0,.60,0,this.matAmber);this.cyl(shoulder,.32,.32,.42,0,1.17,0,this.matDark,Math.PI/2);
     const elbow=new T.Group();elbow.position.y=1.17;shoulder.add(elbow);this.cyl(elbow,.23,.28,1.10,0,.55,0,this.matAmber);
     const wrist=new T.Group();wrist.position.y=1.07;elbow.add(wrist);
     this.box(wrist,.38,.23,.36,0,.09,0,this.matDark);for(const x of [-.17,.17])this.box(wrist,.09,.26,.1,x,.29,0,this.matSteel,false);
     const held=this.box(wrist,.22,.20,.22,0,.37,0,this.matRaw,false);
     const feed=this.box(g,.45,.16,.45,1.0,1.77,-.1,this.matRaw,false),finished=this.box(g,.40,.15,.40,.7,1.77,-.65,this.matRaw,false);
     mechanism.userData={shoulder,elbow,wrist,held,feed,finished};
     for(let p of [-2.5,2.5]){this.box(g,.14,2.7,.14,p,2.2,-2,this.matMetal);this.box(g,.14,2.7,.14,p,2.2,1.7,this.matMetal);}this.box(g,5.2,.14,.14,0,3.55,-2,this.matMetal);
   }else if(m.line==='Embalagem'){
     this.box(g,4.8,2.8,2.5,-.15,2,-.55,this.matMachine);this.box(g,3.65,1.45,.14,-.25,2.2,.78,this.matDark);this.box(g,3.2,1.1,.12,-.25,2.2,.88,this.matGlass,false);this.box(g,6.6,.22,1.6,0,1.1,1.85,this.matSteel);for(let a=-2.9;a<3;a+=.7){let c=this.cyl(g,.16,.16,1.4,a,1.28,1.85,this.matMetal);c.rotation.x=Math.PI/2;}for(let a of [-1.8,.4])cartons.push(this.box(g,.85,.72,.85,a,1.75,1.85,this.mat(0xbca781,.1,.8)));
   }else{
     const h=type===2?3.9:3.4;this.box(g,5.2,h,3.55,-.3,.85+h/2,-.65,this.matMachine);this.box(g,3.8,h*.63,.18,-.45,.87+h*.47,1.2,this.matBlue);this.box(g,2.2,h*.45,.21,-.5,.85+h*.5,1.32,this.matDark);this.box(g,1.93,h*.38,.19,-.5,.85+h*.5,1.45,this.matGlass,false);spindle=new T.Group();spindle.position.set(-.5,.85+h*.5,1.61);g.add(spindle);this.cyl(spindle,.34,.34,.17,0,0,0,this.matMetal,Math.PI/2).rotation.set(Math.PI/2,0,0);for(let i=0;i<3;i++){let v=this.box(spindle,.09,.23,.12,.23*Math.cos(i*2*Math.PI/3),.23*Math.sin(i*2*Math.PI/3),.14,this.matAmber);v.rotation.z=i*2*Math.PI/3-Math.PI/2;}this.box(g,.16,1.1,.25,.8,2.5,1.55,this.matMetal);this.box(g,3.9,.12,.24,-.35,.97+h*.77,1.36,this.matSteel);for(let i=0;i<5;i++)this.box(g,.07,.45,.1,1.5+i*.2,1.1,1.36,this.matDark);
   }
   // Control tower, emergency stop, static material feed bin, conceptual operator.
   this.box(g,.18,2.0,.18,2.95,1.2,1.35,this.matSteel);this.box(g,.9,.85,.55,2.95,2.35,1.35,this.matDark);this.box(g,.65,.45,.06,2.95,2.47,1.66,this.matBlue);this.cyl(g,.12,.12,.08,2.97,2.04,1.65,this.mat(0xcc442d,.1,.6),Math.PI/2);this.box(g,1.15,.8,1.15,-2.8,.66,2.55,this.matSteel);this.box(g,.94,.15,.94,-2.8,1.1,2.55,this.matAmber);
   this.cyl(g,.09,.09,1,2.0,4.2,-1.8,this.matSteel);let beacon=this.cyl(g,.22,.22,.42,2.0,4.8,-1.8,outlineMat);let workers=[this.worker(2.35,3.18,g),this.worker(.4,3.18,g)];
   let name=this.label(m.machine_id,{size:43,scale:1.75});name.position.set(0,5.45,0);name.userData.machine=m.machine_id;g.add(name);
   const selection=new T.BoxHelper(floor,COLORS.selected);selection.visible=false;selection.material.depthTest=false;selection.renderOrder=50;this.scene.add(selection);
   this.objects[m.machine_id]={group:g,rimParts,outlineMat,beacon,selection,name,mechanism,cartons,spindle,workers,idx};
 }
 create2D(){
   this.two.innerHTML='<div class="factory2d-map"></div>';let map=this.two.querySelector('.factory2d-map');
   const sectorTile=(name,label)=>{const b=document.createElement('button');b.type='button';b.className='support-zone';b.dataset.sector=name;b.style.whiteSpace='normal';b.style.overflowWrap='anywhere';b.style.minHeight='28px';if(['Manutenção','Qualidade','Almoxarifado','Estoque'].includes(name)){b.style.gridColumn='span 1';b.style.padding='3px 1px';}b.textContent=label||name;b.addEventListener('click',()=>{this.focusSector(name);this.onSector?.(name)});map.appendChild(b)};
   sectorTile('Manutenção','MANUTENÇÃO');sectorTile('Qualidade','QUALIDADE');sectorTile('Almoxarifado','ALMOXARIFADO');sectorTile('Estoque','ESTOQUE');
   for(let line of [...new Set(this.machines.map(m=>m.line))]){
      let title=document.createElement('button');title.type='button';title.className='zone-label';title.style.minHeight='24px';title.style.textAlign='left';title.textContent=line.toUpperCase();title.addEventListener('click',()=>{this.focusSector(line);this.onSector?.(line)});map.appendChild(title);
      for(let m of this.machines.filter(x=>x.line===line)){let t=document.createElement('button');t.type='button';t.className='machine-tile';t.dataset.machine=m.machine_id;t.setAttribute('aria-pressed','false');t.innerHTML='<strong><i></i>'+m.machine_id+'</strong><small>'+m.name+'</small>';t.addEventListener('click',()=>this.onSelect(m.machine_id));map.appendChild(t);}
   }
   sectorTile('Recepção','RECEPÇÃO · INSUMOS');sectorTile('Doca de expedição','DOCA · EXPEDIÇÃO');
 }
 set2D(show){
   show=show||!this.renderer;this.is2D=show;this.el.hidden=show;this.two.hidden=!show;let t=document.querySelector('#toggle-2d');t.textContent=show?'Voltar ao 3D':'Alternar 2D';t.setAttribute('aria-pressed',String(show));t.disabled=!this.renderer;document.querySelector('#stage-info').textContent=show?'Selecione um equipamento no esquema 2D · Sem escala': 'Arraste para girar · Roda/pinça para zoom · Toque/clique para selecionar';for(let id of ['cam-top','cam-orbit','cam-detail'])document.getElementById(id).disabled=show;
   if(!show)this.render();
 }
 update(states,selected,mode='history'){
   const stateKey=JSON.stringify(states)+'|'+selected+'|'+mode;if(this.lastStateKey===stateKey)return;this.lastStateKey=stateKey;this.states=states;this.selected=selected;this.mode=mode;
   for(const m of this.machines){let id=m.machine_id,st=states[id]||'unavailable',on=id===selected, obj=this.objects[id];if(obj){obj.outlineMat.color.setHex(COLORS[st]||COLORS.unavailable);obj.outlineMat.emissive.setHex(COLORS[st]||COLORS.unavailable);obj.selection.visible=on;obj.selection.update();obj.group.userData.state=st;}
     let b=this.two.querySelector('[data-machine="'+id+'"]');if(b){b.style.setProperty('--state',CSSCOLORS[st]||CSSCOLORS.unavailable);b.setAttribute('aria-pressed',String(on));b.title=m.name+' · '+STATUS[st];b.setAttribute('aria-label',m.name+' '+STATUS[st]);}
   }
   this.render();
 }
 setSimulation(frame){
   const previous=this.simFrame;this.simFrame=frame;this.lastFrameAt=performance.now();this.motion=!!frame?.playing;const enabled=this.mode==='scenario'&&frame;
   if(!enabled||!frame.on) {
      // In rest/history all actors, mechanisms and throughput are static; no invented breakdowns.
      for(const obj of Object.values(this.objects)){
         obj.workers.forEach(w=>{w.visible=!enabled;w.position.set(w.userData.baseX,.1,w.userData.baseZ);w.rotation.y=Math.PI;this.poseWorker(w,false,0,false);});
         if(obj.mechanism)this.poseRobot(obj.mechanism,0,false);
      }
      for(const workers of Object.values(this.supportWorkers))workers.forEach(w=>{w.visible=!enabled;w.position.set(w.userData.baseX,.1,w.userData.baseZ);w.rotation.y=Math.PI;this.poseWorker(w,false,0,false);});
   }
   const key=enabled?Object.entries(frame.cells).map(([id,v])=>id+':'+v.running+':'+v.workers).join('|')+JSON.stringify(frame.support):'history';
   if(key!==this.lastSimKey){this.lastSimKey=key;if(this.renderer)this.renderer.shadowMap.needsUpdate=true;
     for(const [id,obj] of Object.entries(this.objects)){const sample=enabled?frame.cells[id]:null;obj.workers.forEach((w,i)=>{w.visible=enabled?i<(sample?.workers||0):true;});}
     for(const [role,workers] of Object.entries(this.supportWorkers))workers.forEach((w,i)=>{w.visible=enabled?i<(frame.support[role]||0):true;});
     for(const b of this.two.querySelectorAll('.machine-tile')){const v=enabled?frame.cells[b.dataset.machine]:null;let small=b.querySelector('small'),name=this.machines.find(m=>m.machine_id===b.dataset.machine)?.name||'';if(v){let desc=v.running?'Operando':v.workers?'Posto ocupado · aguardando':'Parado / sem posto no quadro';b.title=desc+' · '+v.workers+' operadores conceituais';b.setAttribute('aria-label',b.dataset.machine+' · '+b.title);if(small)small.textContent=name+' · '+desc;}else if(small)small.textContent=name;}
   }
   let flowing=!!(enabled&&frame.on&&frame.running&&frame.flow?.active!==false);const count=flowing?Math.max(1,Math.ceil(10*frame.running/this.machines.length)):0;
   for(const belt of this.belts)belt.items.forEach((item,i)=>{item.visible=i<count;});
   if(this.forklift)this.forklift.group.visible=flowing;
   if(enabled&&frame.on)this.animate(Number(frame.virtualMinute||0)/60);
   if(!frame?.playing||!frame.on&&previous?.on||!previous||previous.on!==frame.on||previous.mode!==frame.mode||previous.playing!==frame.playing||previous.phase!==frame.phase)this.render();
 }
 poseRobot(robot,t,run){
   const a=robot.userData;if(!a.shoulder)return;
   // A bounded pick-and-place arc, with the gripper carrying one symbolic part.
   const u=run?((t*.42)%1+1)%1:0, sweep=(1-Math.cos(u*Math.PI*2))*.5;
   robot.rotation.y=run?-.23+.46*sweep:0;
   a.shoulder.rotation.z=-.74-.32*sweep;
   a.elbow.rotation.z=-.95+.41*sweep;
   a.wrist.rotation.z=-.12+.22*Math.sin(u*Math.PI*2);
   a.held.visible=!!run&&u>.15&&u<.67;a.feed.visible=!run||u<=.15;a.finished.visible=run&&u>=.67;
 }
 animate(t){
   const f=this.simFrame;if(!f?.on)return;this.clock=t;this.diagnostics.animationCount++;
   const entry=f.phase==='entry',exit=f.phase==='exit',pc=Number(f.progress??f.shiftProgress??.5);
   const gate=entry?Math.min(1,Number(f.phaseProgress??pc/.045)):exit?Math.max(0,1-Number(f.phaseProgress??(pc-.955)/.045)):1;
   for(const [id,obj] of Object.entries(this.objects)){
     const c=f.cells[id],run=!!c?.running,phase=t+obj.idx*.31;
     if(obj.mechanism)this.poseRobot(obj.mechanism,phase,run);
     if(obj.spindle&&run)obj.spindle.rotation.z=t*8+obj.idx;
     obj.cartons.forEach((b,i)=>{if(run)b.position.x=-2.5+((t*1.55+i*2.5+obj.idx*.5)%5);});
     obj.workers.forEach((w,i)=>{if(!w.visible)return;let u=w.userData;
       if(entry||exit){ // Workers approach from opposing sides of the local front aisle, never through equipment.
         const outside=i===0?3.65:-3.65;w.position.x=outside+(u.baseX-outside)*gate;w.position.z=u.baseZ;w.rotation.y=i===0?(-Math.PI/2):(Math.PI/2);if(exit)w.rotation.y+=Math.PI;
         this.poseWorker(w,gate<.995,phase,run&&gate>=.995);
       }else{
         // Secondary operator checks a nearby station on a bounded lane; primary stays at the console.
         const patrol=i===1?Math.max(0,Math.sin(phase*.65))*.7:0;w.position.x=u.baseX-patrol;w.position.z=u.baseZ;const walking=patrol>.1&&Math.abs(Math.cos(phase*.65))>.2;
         w.rotation.y=walking?(Math.cos(phase*.65)>0?-Math.PI/2:Math.PI/2):Math.PI;this.poseWorker(w,walking,phase,run&&!walking);
       }
     });
   }
   for(const [role,workers] of Object.entries(this.supportWorkers))for(let w of workers){if(!w.visible)continue;let u=w.userData,phase=t+u.phase,go=entry||exit;
      // Compact lanes in the maintenance/inspection benches and supply staging areas; no crossings into the forklift aisle.
      const offset=go?(1-gate)*.8:(Math.sin(phase*.60)*.38);w.position.x=u.baseX+offset;w.position.z=u.baseZ;w.rotation.y=go?Math.PI/2:Math.PI;this.poseWorker(w,go||Math.abs(offset)>.23,phase,role!=='logistics'||!!f.running);
   }
   const vehicle=this.forklift;
   if(vehicle?.group.visible){ // Single shared corridor; no collisions and no teleportation through doors.
      const p=((t*.075)%1+1)%1, outbound=p<.5;
      // Translate along the reserved aisle, then turn in the clear end bays. Both end turns are continuous.
      let move,yaw;
      if(p<.4){move=p/.4;yaw=0;}else if(p<.5){move=1;yaw=(p-.4)/.1*Math.PI;}
      else if(p<.9){move=1-(p-.5)/.4;yaw=Math.PI;}else{move=0;yaw=Math.PI+(p-.9)/.1*Math.PI;}
      vehicle.group.position.z=-13.3+move*31.0;vehicle.group.rotation.y=yaw;
      vehicle.carriage.position.y=.26+((p>=.4&&p<.5)? .22*Math.sin(Math.PI*(p-.4)/.1):0);
      vehicle.payload.visible=p<.45;vehicle.wheels.forEach(w=>w.rotation.x=(outbound?1:-1)*t*5);
   }
   for(const b of this.belts)b.items.forEach((item,i)=>{if(item.visible){let u=(t*2.4+i*(b.len-2)/b.items.length)%(b.len-2);item.position.x=(b.kind==='raw'?-1:1)*(-b.len/2+1+u);}});
 }
 focusSector(name){
   this.sector=name||'all';if(this.sector==='all'){this.cameraPreset('iso');return;}
   const area=this.sectorGroups?.[this.sector],cells=this.machines.filter(m=>m.line===this.sector);
   if(area){this.view='sector';this.target.set(area.x,1.2,area.z);this.elev=.73;this.az=.55;this.distance=29;}
   else if(cells.length){this.view='sector';this.target.set(cells.reduce((a,m)=>a+m.x,0)/cells.length,.5,cells[0].z);this.elev=.70;this.az=.26;this.distance=54;}
   this.render();
 }
 cameraPreset(name){
   this.view=name;this.target.set(0,-3,1);
   if(name==='top'){this.elev=Math.PI/2-.01;this.az=0;this.distance=97;}
   else if(name==='detail'){let m=this.machines.find(x=>x.machine_id===this.selected);if(m)this.target.set(m.x,1.4,m.z);this.elev=.48;this.az=.55;this.distance=24;}
   else{this.elev=.74;this.az=.63;this.distance=97;}
   this.render();
 }
 bind(){
   const canvas=this.renderer.domElement;
   let last=null,down=null,moved=false,pinch=null;
   canvas.addEventListener('pointerdown',e=>{this.pointer.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);last={x:e.clientX,y:e.clientY};down=last;moved=false;if(this.pointer.size===2){let a=[...this.pointer.values()];pinch=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y);moved=true;}});
   canvas.addEventListener('pointermove',e=>{
     if(!this.pointer.has(e.pointerId))return;
     let previous=this.pointer.get(e.pointerId);this.pointer.set(e.pointerId,{x:e.clientX,y:e.clientY});
     if(this.pointer.size>1){let a=[...this.pointer.values()];let d=Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y);if(pinch&&d>0)this.distance=Math.max(18,Math.min(140,this.distance*pinch/d));pinch=d;moved=true;this.render();return;}
     if(down&&Math.hypot(e.clientX-down.x,e.clientY-down.y)>4)moved=true;
     if(moved){this.az-= (e.clientX-previous.x)*.006;this.elev=Math.max(.22,Math.min(1.55,this.elev+(e.clientY-previous.y)*.005));this.view='custom';this.render();}
   });
   const release=e=>{const was=this.pointer.size;this.pointer.delete(e.pointerId);if(was===1&&!moved&&down&&e.type==='pointerup')this.pick(e);if(this.pointer.size===0){last=null;down=null;pinch=null;}};
   canvas.addEventListener('pointerup',release);canvas.addEventListener('pointercancel',release);
   canvas.addEventListener('wheel',e=>{e.preventDefault();this.distance=Math.max(18,Math.min(140,this.distance*Math.exp(e.deltaY*.001)));this.render();},{passive:false});
   canvas.addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-'].includes(e.key)){e.preventDefault();if(e.key==='ArrowLeft')this.az-=.1;if(e.key==='ArrowRight')this.az+=.1;if(e.key==='ArrowUp')this.elev=Math.min(1.55,this.elev+.08);if(e.key==='ArrowDown')this.elev=Math.max(.22,this.elev-.08);if(e.key==='+')this.distance=Math.max(18,this.distance*.9);if(e.key==='-')this.distance=Math.min(140,this.distance*1.1);this.render();}});
 }
 pick(e){let bounds=this.renderer.domElement.getBoundingClientRect();let p=new T.Vector2((e.clientX-bounds.left)/bounds.width*2-1,-(e.clientY-bounds.top)/bounds.height*2+1);this.ray.setFromCamera(p,this.camera);let hits=this.ray.intersectObjects([...Object.values(this.objects).map(o=>o.group),...Object.values(this.sectorGroups).map(o=>o.group)],true);for(let h of hits){let o=h.object;while(o&&!o.userData.machine&&!o.userData.sector)o=o.parent;if(!o)continue;if(o.userData.machine){this.onSelect(o.userData.machine);break;}if(o.userData.sector){this.focusSector(o.userData.sector);this.onSector?.(o.userData.sector);break;}}}
 render(){
   if(!this.renderer||this.is2D||this.el.hidden)return;
   let w=this.el.clientWidth,h=this.el.clientHeight;if(!w||!h)return;
   if(this.lastW!==w||this.lastH!==h){this.renderer.setSize(w,h,false);this.lastW=w;this.lastH=h;this.camera.aspect=w/h;this.camera.updateProjectionMatrix();}
   let dist=this.distance;if(this.view!=='detail'&&this.view!=='sector'&&w/h<1.55)dist*=Math.max(1,1.55/(w/h));
   this.camera.position.set(this.target.x+dist*Math.cos(this.elev)*Math.sin(this.az),this.target.y+dist*Math.sin(this.elev),this.target.z+dist*Math.cos(this.elev)*Math.cos(this.az));this.camera.lookAt(this.target);this.renderer.render(this.scene,this.camera);this.diagnostics.renderCount++;
 }
 getState(){return {sector:this.sector,clock:this.clock,virtualMinute:this.simFrame?.virtualMinute??null,animationCount:this.diagnostics.animationCount,renderCount:this.diagnostics.renderCount,actors:{visible:this.actors.filter(a=>a.visible).length,rendered:this.actors.length,forklift:!!this.forklift?.group.visible,belts:this.belts.map(b=>b.items.filter(i=>i.visible).length)},motionSample:this.renderer?{forkliftZ:this.forklift?.group.position.z,worker:(this.actors.find(a=>a.visible)?.userData.arms[0].shoulder.rotation.x??0),walkingWorker:(this.actors.find(a=>a.visible&&Math.abs(a.userData.legs[0].hip.rotation.x)>0.001)?.userData.legs[0].hip.rotation.x??0),robot:Object.values(this.objects).find(o=>o.mechanism)?.mechanism.rotation.y,conveyor:this.belts[0]?.items[0]?.position.x}:null,webgl:!!this.renderer,is2D:this.is2D,view:this.view,selected:this.selected,mode:this.mode,states:{...this.states},machineCount:this.machines.length,camera:this.renderer?{azimuth:this.az,elevation:this.elev,distance:this.distance}:null};}
}
global.FactoryTwin=FactoryTwin;
})(globalThis);

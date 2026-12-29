/* Titanium Industrial — original procedural Three.js r160 factory model.
   No external meshes, textures, network requests or simulated live telemetry. */
(function(global){
"use strict";
const T=global.THREE;
const COLORS={normal:0x10b981,attention:0xf59e0b,critical:0xef4444,unavailable:0x627184,selected:0x38bdf8};
const CSSCOLORS={normal:'#10b981',attention:'#f59e0b',critical:'#ef4444',unavailable:'#94a3b8',selected:'#38bdf8'};
const STATUS={normal:'Normal',attention:'Atenção',critical:'Crítico',unavailable:'Sem recorte'};
class FactoryTwin {
 constructor(machines,onSelect){
  this.machines=machines; this.onSelect=onSelect;this.el=document.querySelector('#factory3d');this.two=document.querySelector('#factory2d');this.stage=document.querySelector('#factory-stage');this.objects={};this.states={};this.selected=null;this.mode='history';this.is2D=false;this.view='iso';this.pointer=new Map();this.az=0.63;this.elev=0.74;this.distance=97;this.target=new T.Vector3(0,-3,1);
  this.tryRender();this.create2D();
  this.observer=new ResizeObserver(()=>{if(!this.is2D)this.render()});this.observer.observe(this.stage);
 }
 tryRender(){
  try{
    this.renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power',preserveDrawingBuffer:true});
    this.renderer.setPixelRatio(Math.min(1.5,devicePixelRatio||1));this.renderer.outputColorSpace=T.SRGBColorSpace;this.renderer.toneMapping=T.ACESFilmicToneMapping;this.renderer.toneMappingExposure=1.3;this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=T.PCFSoftShadowMap;
    this.renderer.domElement.setAttribute('aria-label','Maquete 3D; arraste para girar e use os controles para navegar.');this.renderer.domElement.setAttribute('tabindex','0');this.el.appendChild(this.renderer.domElement);
    this.scene=new T.Scene();this.scene.fog=new T.FogExp2(0x0b1723,0.0055);this.camera=new T.PerspectiveCamera(37,1,0.1,250);
    this.ray=new T.Raycaster();this.setupScene();this.bind();this.render();return true;
  }catch(err){this.renderError=String(err);this.renderer=null;this.set2D(true);return false;}
 }
 mat(c,metal=0.3,rough=.55){return new T.MeshStandardMaterial({color:c,metalness:metal,roughness:rough})}
 box(parent,w,h,d,x,y,z,material,shade=true){let o=new T.Mesh(new T.BoxGeometry(w,h,d),material);o.position.set(x,y,z);o.castShadow=shade;o.receiveShadow=true;parent.add(o);return o}
 cyl(parent,r1,r2,h,x,y,z,material,rot=0){let o=new T.Mesh(new T.CylinderGeometry(r1,r2,h,12),material);o.position.set(x,y,z);o.rotation.z=rot;o.castShadow=true;o.receiveShadow=true;parent.add(o);return o;}
 label(text,{color='#b6d0e4',bg='#0a1d2cdd',size=44,scale=1}={}){
   const c=document.createElement('canvas'),ctx=c.getContext('2d');ctx.font='700 '+size+'px Arial';c.width=Math.ceil(ctx.measureText(text).width+34);c.height=size+26;ctx.fillStyle=bg;ctx.fillRect(0,0,c.width,c.height);ctx.strokeStyle='#4b6b82';ctx.lineWidth=2;ctx.strokeRect(1,1,c.width-2,c.height-2);ctx.fillStyle=color;ctx.font='700 '+size+'px Arial';ctx.textBaseline='middle';ctx.fillText(text,17,c.height/2);
   let tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;let sprite=new T.Sprite(new T.SpriteMaterial({map:tex,depthTest:false,transparent:true}));sprite.scale.set(c.width/100*scale,c.height/100*scale,1);sprite.renderOrder=20;return sprite;
 }
 setupScene(){
   const s=this.scene;let ambient=new T.HemisphereLight(0xe8f5ff,0x516678,2.45);s.add(ambient);let key=new T.DirectionalLight(0xffead5,3.9);key.position.set(-25,50,26);key.castShadow=true;key.shadow.mapSize.set(1024,1024);Object.assign(key.shadow.camera,{left:-45,right:45,top:45,bottom:-45,near:1,far:130});key.shadow.bias=-.0006;s.add(key);let rim=new T.DirectionalLight(0x79c8ff,1.4);rim.position.set(45,30,-35);s.add(rim);
   this.matMetal=this.mat(0x8ca4b7,.68,.38);this.matSteel=this.mat(0x425b70,.58,.52);this.matDark=this.mat(0x223543,.25,.66);this.matMachine=this.mat(0xadc0c9,.45,.42);this.matBlue=this.mat(0x2272a3,.5,.42);this.matAmber=this.mat(0xd9a744,.22,.5);this.matBlack=this.mat(0x101d27,.2,.7);this.matConcrete=this.mat(0x3b4953,.1,.95);this.matGlass=new T.MeshStandardMaterial({color:0x44789a,metalness:.4,roughness:.16,transparent:true,opacity:.55});this.matFloor=this.mat(0x33485a,.12,.9);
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
   this.supportArea('MANUTENÇÃO',-19,-18,12,5,'maint');
   this.supportArea('QUALIDADE',-5,-18,12,5,'quality');
   this.supportArea('ALMOXARIFADO',10,-18,14,5,'rack');
   this.supportArea('ESTOQUE',22,-18,9,5,'rack');
   this.supportArea('DOCA DE EXPEDIÇÃO',8,20.5,22,3.6,'dock');
   this.supportArea('RECEPÇÃO / INSUMOS',-17,20.5,15,3.6,'rack');
   // Equipment groups/icons; connecting conveyors are conceptual handling lanes.
   for(const m of this.machines) this.makeMachine(m);
   this.conveyor(-.8,17.35,43,.9);this.conveyor(-.8,-13.55,43,.75);
   for(let z of [-9,2,13]){this.worker(-24,z+1.4);this.worker(23.8,z+1.4);}
 }
 supportArea(name,x,z,w,d,kind){
   let g=new T.Group();g.position.set(x,0,z);this.scene.add(g);const mat=this.mat(0x415565,.1,.9);this.box(g,w,.09,d,0,.06,0,mat,false);this.box(g,w,.14,.12,0,.12,-d/2,this.matAmber,false);this.box(g,.12,.14,d,-w/2,.12,0,this.matAmber,false);this.box(g,.12,.14,d,w/2,.12,0,this.matAmber,false);
   if(kind==='maint'||kind==='quality'){
     for(let p of [-w*.23,w*.23]){this.box(g,3.6,.16,1.35,p,1.55,-.35,this.matMetal);for(let a of [-1.5,1.5])this.box(g,.17,1.5,.17,p+a,.77,-.35,this.matSteel);this.box(g,1.3,1.45,.3,p,2.5,-.8,this.matDark);this.box(g,1.12,.78,.1,p,2.62,-.6,this.matBlue);for(let a of [-.4,.4])this.box(g,.55,.35,.6,p+a,1.85,.1,this.matAmber);}
   }else if(kind==='rack'){
     for(let p of [-w*.25,w*.25]){for(let i of [-1,1])for(let j of [-1,1])this.box(g,.14,3.1,.14,p+i*1.5,1.55,j*.75,this.matSteel);for(let h of [.4,1.6,2.8]){this.box(g,3.3,.14,1.75,p,h,0,this.matMetal);for(let q of [-.9,0,.9])this.box(g,.72,.72,1.05,p+q,h+.43,0,this.mat(0xa68b65,.02,.9));}}
   }else{this.box(g,9,.3,1.3,0,.2,-.8,this.matSteel);for(let p of [-6,-4,6,4])this.box(g,1.4,.95,1.35,p,.53,.45,this.mat(0xb09668,.1,.8));this.box(g,4.7,1.3,1.8,0,1.05,.5,this.matBlue);}
   let l=this.label(name,{size:40,scale:1.5,color:'#c9dce9'});l.position.set(0,4.0,0);g.add(l);
 }
 conveyor(x,z,len,depth){
   let g=new T.Group();g.position.set(x,.25,z);this.scene.add(g);this.box(g,len,.16,depth,0,.75,0,this.matSteel);for(let i=-len/2+.3;i<len/2-.3;i+=1.05){let c=this.cyl(g,.19,.19,depth*.92,i,.89,0,this.matMetal,0);c.rotation.x=Math.PI/2;}for(let p=-len/2+1;p<len/2;p+=5){this.box(g,.18,.85,.18,p,.35,-depth*.3,this.matDark);this.box(g,.18,.85,.18,p,.35,depth*.3,this.matDark);}
 }
 worker(x,z,parent=this.scene){
   let group=new T.Group();group.position.set(x,0,z);parent.add(group);let shirt=this.mat(0xd99a37,.05,.65);this.cyl(group,.24,.22,.65,0,1.03,0,shirt);for(let p of [-.1,.1])this.box(group,.14,.58,.15,p,.38,0,this.matDark);let head=new T.Mesh(new T.SphereGeometry(.16,12,8),this.mat(0xc7b39c,0,.9));head.position.set(0,1.55,0);group.add(head);this.cyl(group,.21,.23,.14,0,1.7,0,this.matAmber);for(let p of [-.29,.29])this.box(group,.13,.55,.14,p,1.08,0,shirt);return group;
 }
 makeMachine(m){
   const g=new T.Group();g.position.set(m.x,0,m.z);g.userData.machine=m.machine_id;this.scene.add(g);
   const idx=Number(m.machine_id.replace(/[^0-9]/g,''))||1,type=(idx-1)%4;
   const floor=this.box(g,8,.12,7.4,0,.1,0,this.matDark);floor.userData.machine=m.machine_id;
   const outlineMat=new T.MeshStandardMaterial({color:COLORS.unavailable,emissive:COLORS.unavailable,emissiveIntensity:.45,roughness:.35});
   const rimParts=[this.box(g,8,.1,.12,0,.16,-3.7,outlineMat),this.box(g,8,.1,.12,0,.16,3.7,outlineMat),this.box(g,.12,.1,7.4,-4,.16,0,outlineMat),this.box(g,.12,.1,7.4,4,.16,0,outlineMat)];
   // Metal base, enclosed working cell, panels and access gates.
   this.box(g,5.8,.65,3.75,-.2,.5,-.35,this.matSteel);
   if(m.line==='Montagem'){
     this.box(g,4.7,.65,3,-.1,1.05,-.4,this.matMachine);this.box(g,2,.25,2,1,1.6,-.2,this.matSteel);this.cyl(g,.6,.7,.5,-1.25,1.73,.3,this.matAmber);
     let shoulder=this.cyl(g,.33,.34,1.5,-1.25,2.4,.3,this.matAmber);shoulder.rotation.z=-.34;let upper=this.cyl(g,.28,.3,2.15,-.25,3.25,.3,this.matAmber);upper.rotation.z=-1.1;this.cyl(g,.23,.23,1.3,.68,3.13,.3,this.matAmber,.8);this.box(g,.45,.4,.7,1.0,2.7,.3,this.matDark);
     for(let p of [-2.5,2.5]){this.box(g,.14,2.7,.14,p,2.2,-2,this.matMetal);this.box(g,.14,2.7,.14,p,2.2,1.7,this.matMetal);}this.box(g,5.2,.14,.14,0,3.55,-2,this.matMetal);
   }else if(m.line==='Embalagem'){
     this.box(g,4.8,2.8,2.5,-.15,2,-.55,this.matMachine);this.box(g,3.65,1.45,.14,-.25,2.2,.78,this.matDark);this.box(g,3.2,1.1,.12,-.25,2.2,.88,this.matGlass,false);this.box(g,6.6,.22,1.6,0,1.1,1.85,this.matSteel);for(let a=-2.9;a<3;a+=.7){let c=this.cyl(g,.16,.16,1.4,a,1.28,1.85,this.matMetal);c.rotation.x=Math.PI/2;}for(let a of [-1.8,.4])this.box(g,.85,.72,.85,a,1.75,1.85,this.mat(0xbca781,.1,.8));
   }else{
     const h=type===2?3.9:3.4;this.box(g,5.2,h,3.55,-.3,.85+h/2,-.65,this.matMachine);this.box(g,3.8,h*.63,.18,-.45,.87+h*.47,1.2,this.matBlue);this.box(g,2.2,h*.45,.21,-.5,.85+h*.5,1.32,this.matDark);this.box(g,1.93,h*.38,.19,-.5,.85+h*.5,1.45,this.matGlass,false);this.box(g,.16,1.1,.25,.8,2.5,1.55,this.matMetal);this.box(g,3.9,.12,.24,-.35,.97+h*.77,1.36,this.matSteel);for(let i=0;i<5;i++)this.box(g,.07,.45,.1,1.5+i*.2,1.1,1.36,this.matDark);
   }
   // Control tower, emergency stop, static material feed bin, conceptual operator.
   this.box(g,.18,2.0,.18,2.95,1.2,1.35,this.matSteel);this.box(g,.9,.85,.55,2.95,2.35,1.35,this.matDark);this.box(g,.65,.45,.06,2.95,2.47,1.66,this.matBlue);this.cyl(g,.12,.12,.08,2.97,2.04,1.65,this.mat(0xcc442d,.1,.6),Math.PI/2);this.box(g,1.15,.8,1.15,-2.8,.66,2.55,this.matSteel);this.box(g,.94,.15,.94,-2.8,1.1,2.55,this.matAmber);
   this.cyl(g,.09,.09,1,2.0,4.2,-1.8,this.matSteel);let beacon=this.cyl(g,.22,.22,.42,2.0,4.8,-1.8,outlineMat);this.worker(2.7,2.65,g);
   let name=this.label(m.machine_id,{size:43,scale:1.75});name.position.set(0,5.45,0);name.userData.machine=m.machine_id;g.add(name);
   const selection=new T.BoxHelper(floor,COLORS.selected);selection.visible=false;selection.material.depthTest=false;selection.renderOrder=50;this.scene.add(selection);
   this.objects[m.machine_id]={group:g,rimParts,outlineMat,beacon,selection,name};
 }
 create2D(){
   this.two.innerHTML='<div class="factory2d-map"><div class="support-zone">MANUTENÇÃO · QUALIDADE</div><div class="support-zone">ALMOXARIFADO · ESTOQUE</div></div>';let map=this.two.querySelector('.factory2d-map');
   for(let line of [...new Set(this.machines.map(m=>m.line))]){
      let title=document.createElement('div');title.className='zone-label';title.textContent=line.toUpperCase();map.appendChild(title);
      for(let m of this.machines.filter(x=>x.line===line)){let t=document.createElement('button');t.type='button';t.className='machine-tile';t.dataset.machine=m.machine_id;t.setAttribute('aria-pressed','false');t.innerHTML='<strong><i></i>'+m.machine_id+'</strong><small>'+m.name+'</small>';t.addEventListener('click',()=>this.onSelect(m.machine_id));map.appendChild(t);}
   }
   for(let name of ['RECEPÇÃO · INSUMOS','DOCA · EXPEDIÇÃO']){let l=document.createElement('div');l.className='support-zone';l.textContent=name;map.appendChild(l);}
 }
 set2D(show){
   show=show||!this.renderer;this.is2D=show;this.el.hidden=show;this.two.hidden=!show;let t=document.querySelector('#toggle-2d');t.textContent=show?'Voltar ao 3D':'Alternar 2D';t.setAttribute('aria-pressed',String(show));t.disabled=!this.renderer;document.querySelector('#stage-info').textContent=show?'Selecione um equipamento no esquema 2D · Sem escala': 'Arraste para girar · Roda/pinça para zoom · Toque/clique para selecionar';for(let id of ['cam-top','cam-orbit','cam-detail'])document.getElementById(id).disabled=show;
   if(!show)this.render();
 }
 update(states,selected,mode='history'){
   this.states=states;this.selected=selected;this.mode=mode;
   for(const m of this.machines){let id=m.machine_id,st=states[id]||'unavailable',on=id===selected, obj=this.objects[id];if(obj){obj.outlineMat.color.setHex(COLORS[st]||COLORS.unavailable);obj.outlineMat.emissive.setHex(COLORS[st]||COLORS.unavailable);obj.selection.visible=on;obj.selection.update();obj.group.userData.state=st;}
     let b=this.two.querySelector('[data-machine="'+id+'"]');if(b){b.style.setProperty('--state',CSSCOLORS[st]||CSSCOLORS.unavailable);b.setAttribute('aria-pressed',String(on));b.title=m.name+' · '+STATUS[st];b.setAttribute('aria-label',m.name+' '+STATUS[st]);}
   }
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
 pick(e){let bounds=this.renderer.domElement.getBoundingClientRect();let p=new T.Vector2((e.clientX-bounds.left)/bounds.width*2-1,-(e.clientY-bounds.top)/bounds.height*2+1);this.ray.setFromCamera(p,this.camera);let hits=this.ray.intersectObjects(Object.values(this.objects).map(o=>o.group),true);for(let h of hits){let o=h.object;while(o&&!o.userData.machine)o=o.parent;if(o){this.onSelect(o.userData.machine);break;}}}
 render(){
   if(!this.renderer||this.is2D||this.el.hidden)return;
   let w=this.el.clientWidth,h=this.el.clientHeight;if(!w||!h)return;
   this.renderer.setSize(w,h,false);this.camera.aspect=w/h;this.camera.updateProjectionMatrix();
   let dist=this.distance;if(this.view!=='detail'&&w/h<1.55)dist*=Math.max(1,1.55/(w/h));
   this.camera.position.set(this.target.x+dist*Math.cos(this.elev)*Math.sin(this.az),this.target.y+dist*Math.sin(this.elev),this.target.z+dist*Math.cos(this.elev)*Math.cos(this.az));this.camera.lookAt(this.target);this.renderer.render(this.scene,this.camera);
 }
 getState(){return {webgl:!!this.renderer,is2D:this.is2D,view:this.view,selected:this.selected,mode:this.mode,states:{...this.states},machineCount:this.machines.length,camera:this.renderer?{azimuth:this.az,elevation:this.elev,distance:this.distance}:null};}
}
global.FactoryTwin=FactoryTwin;
})(globalThis);

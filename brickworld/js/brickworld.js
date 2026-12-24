import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {H, C, FLIGHT, IDLE_AFTER, Cells, FIGURES, SITES, TRACK, LAND, SEA} from './figures.js';

/* =====================================================================
   3. BRICKS  - merge cells into real brick sizes, alternating the bond
   ===================================================================== */
function toBricks(draw){
  const f=new Cells();draw(f);const m=f.m,out=[],used=new Set();
  const at=(x,y,z)=>m.get(x+','+y+','+z);
  const cells=[...m].map(([k,c])=>[...k.split(',').map(Number),c]).filter(([x,y,z])=>   // skip bricks nobody can see
    !(at(x+1,y,z)&&at(x-1,y,z)&&at(x,y+1,z)&&at(x,y-1,z)&&at(x,y,z+1)&&at(x,y,z-1)))
    .sort((a,b)=>a[1]-b[1]||a[2]-b[2]||a[0]-b[0]);
  const free=new Map(cells.map(([x,y,z,c])=>[x+','+y+','+z,c]));
  for(const[x,y,z,c]of cells){
    if(used.has(x+','+y+','+z))continue;
    const ok=(i,k)=>{const q=(x+i)+','+y+','+(z+k);return free.get(q)===c&&!used.has(q)};
    let best=[1,1];
    for(const[w,d]of y%2?[[2,4],[2,3],[1,4],[2,2],[1,3],[1,2],[2,1]]:[[4,2],[3,2],[4,1],[2,2],[3,1],[2,1],[1,2]]){
      let fit=true;for(let i=0;i<w&&fit;i++)for(let k=0;k<d&&fit;k++)fit=ok(i,k);
      if(fit){best=[w,d];break}
    }
    const[w,d]=best;for(let i=0;i<w;i++)for(let k=0;k<d;k++)used.add((x+i)+','+y+','+(z+k));
    out.push({x:x+(w-1)/2,y:y*H,z:z+(d-1)/2,w,d,c,row:y});
  }
  return out;
}
const geos={};
function brickGeo(w,d,h=H){            // origin: centre of the underside
  return geos[[w,d,h]]??=(()=>{
    const body=new RoundedBoxGeometry(w-.03,h-.02,d-.03,1,.06).translate(0,h/2,0),parts=[body];
    for(let i=0;i<w;i++)for(let k=0;k<d;k++){
      const X=i-(w-1)/2,Z=k-(d-1)/2;
      parts.push(new THREE.CylinderGeometry(.3,.3,.2,12,1,true).toNonIndexed().translate(X,h+.09,Z),
                 new THREE.CircleGeometry(.3,12).toNonIndexed().rotateX(-Math.PI/2).translate(X,h+.19,Z));
    }
    return mergeGeometries(parts);
  })();
}
function solid(draw,mat){              // one plain mesh, for things that move as a whole
  const col=new THREE.Color();
  const g=mergeGeometries(toBricks(draw).map(b=>{
    const q=brickGeo(b.w,b.d).clone().translate(b.x,b.y,b.z),n=q.attributes.position.count,a=new Float32Array(n*3);
    col.set(C[b.c]);for(let i=0;i<n;i++)col.toArray(a,i*3);
    return q.setAttribute('color',new THREE.BufferAttribute(a,3));
  }));
  const mesh=new THREE.Mesh(g,mat);mesh.castShadow=mesh.receiveShadow=true;return mesh;
}

/* =====================================================================
   4. WORLD
   createBrickworld(canvas,{onHover,onBuild}) returns
   {rebuild(i), names(), setLook('light'|'dark'), step(dt), project(i), destroy()}
   ===================================================================== */
export function createBrickworld(canvas,{onHover=()=>{},onBuild=()=>{},autoplay=true}={}){
  const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  renderer.toneMapping=THREE.NeutralToneMapping;
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(28,1,1,400);
  const pm=new THREE.PMREMGenerator(renderer);scene.environment=pm.fromScene(new RoomEnvironment(),.04).texture;pm.dispose();
  const sun=new THREE.DirectionalLight('#fff',3);sun.position.set(-26,46,30);sun.castShadow=true;
  sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.06;sun.shadow.bias=-.0004;
  Object.assign(sun.shadow.camera,{left:-38,right:38,top:38,bottom:-38,near:5,far:120});
  const fill=new THREE.HemisphereLight('#cfeaff','#6aa06a',.6);scene.add(sun,fill);

  const plastic=new THREE.MeshStandardMaterial({roughness:.3});
  const painted=new THREE.MeshStandardMaterial({roughness:.3,vertexColors:true});
  const glow=new THREE.MeshStandardMaterial({roughness:.3});
  glow.onBeforeCompile=s=>{                 // let a brick's own colour light up
    s.uniforms.uGlow=glow.userData.g;
    s.fragmentShader='uniform float uGlow;\n'+s.fragmentShader.replace('#include <emissivemap_fragment>','totalEmissiveRadiance+=diffuseColor.rgb*uGlow;');
  };
  glow.userData.g={value:.25};

  /* ----- baseplate: 2x2 tiles that lift under the pointer ----- */
  const tiles=[],col=new THREE.Color(),mat4=new THREE.Matrix4();
  for(let x=-SEA;x<=SEA;x+=2)for(let z=-SEA;z<=SEA;z+=2){
    const r=Math.hypot(x,z);if(r>SEA)continue;
    const bay=SITES.some(s=>s.water&&Math.hypot(x-s.at[0],z-s.at[1])<7.5);
    const edge=LAND+Math.sin(Math.atan2(z,x)*5)*1.3-(z>14?(z-14)*.5:0),land=r<edge&&!bay;
    const busy=SITES.some(s=>Math.abs(x-s.at[0])<s.size[0]/2+.6&&Math.abs(z-s.at[1])<s.size[0]/2+.6)||Math.abs(r-TRACK)<2.4;
    const path=land&&Math.abs(x)<1.5&&z>8;
    const n=Math.abs(Math.sin(x*12.9+z*78.2)*43758)%1;
    tiles.push({x,z,land,busy,lift:0,c:!land?(r>31?'#1a62b8':n>.5?'#2f8fe0':'#2784d6'):path?C.t:r>edge-2.4||Math.min(...SITES.filter(s=>s.water).map(s=>Math.hypot(x-s.at[0],z-s.at[1])))<10?C.t:n>.82?C.l:n>.4?'#57b947':'#4aae42'});
  }
  const ground=new THREE.InstancedMesh(brickGeo(2,2,3),plastic,tiles.length);ground.receiveShadow=true;ground.frustumCulled=false;
  const baseY=t=>(t.land?-3.2:-4);
  tiles.forEach((t,i)=>{ground.setMatrixAt(i,mat4.makeTranslation(t.x,baseY(t),t.z));ground.setColorAt(i,col.set(t.c))});
  scene.add(ground);

  /* ----- railway ----- */
  const steel=new THREE.MeshStandardMaterial({color:'#8d959c',roughness:.35,metalness:.4});
  for(const r of[TRACK-.8,TRACK+.8]){const m=new THREE.Mesh(new THREE.TorusGeometry(r,.13,6,120).rotateX(Math.PI/2),steel);m.position.y=.32;m.castShadow=true;scene.add(m)}
  const ties=new THREE.InstancedMesh(new THREE.BoxGeometry(2.8,.25,.7),new THREE.MeshStandardMaterial({color:C.m,roughness:.5}),52);
  for(let i=0;i<52;i++){const a=i/52*Math.PI*2;ties.setMatrixAt(i,mat4.makeRotationY(-a).setPosition(Math.cos(a)*TRACK,.13,Math.sin(a)*TRACK))}
  ties.receiveShadow=true;scene.add(ties);
  const wheels=f=>{for(const x of[-1,1])for(const z of[-1,1])f.set(x,0,z,'k')};
  const train=[
    f=>{wheels(f);f.box(0,1,0,2,2,5,'r').box(0,3,-1,2,2,2,'b').box(0,5,-1,3,1,3,'y').box(0,3,2,1,2,1,'k').box(0,0,0,2,1,4,'k')},
    f=>{wheels(f);f.box(0,1,0,3,1,4,'y').box(0,2,0,2,1,3,'p').set(0,3,0,'l')},
    f=>{wheels(f);f.box(0,1,0,3,1,4,'g').box(0,2,0,2,1,3,'o').set(0,3,1,'r')},
    f=>{wheels(f);f.box(0,1,0,3,1,4,'v').box(0,2,0,2,2,2,'w')}
  ].map(d=>{const m=solid(d,painted);m.scale.setScalar(.82);scene.add(m);return m});

  /* ----- clouds and flowers ----- */
  const clouds=[[-30,20,-14,1],[8,31,-26,1.1],[34,17,-16,.8]].map(([x,y,z,s],i)=>{
    const m=solid(f=>f.box(0,0,0,9,1,4,'w').box(-1,1,0,5,1,3,'w').box(2,1,0,3,1,2,'w').box(-1,2,0,2,1,2,'w'),painted);
    m.position.set(x,y,z);m.scale.setScalar(s);m.userData={x,i};m.receiveShadow=false;scene.add(m);return m});
  const garden=solid(f=>{
    [[-7,17,'r'],[-4,19,'y'],[5,18,'p'],[8,16,'w'],[-19,-3,'y'],[19,-3,'r'],[-6,-19,'p'],[4,-21,'y'],[8,-18,'w'],[-9,-21,'r'],[24,-1,'y'],[-23,-4,'w']].forEach(([x,z,c])=>f.set(x,0,z,'d').set(x,1,z,c));
    [[0,-19],[-2,-22],[22,-5],[-13,-22],[24,14],[-25,-5]].forEach(([x,z])=>f.box(x,0,z,1,1,1,'m').box(x,1,z,3,2,3,'d').box(x,3,z,1,2,1,'g'));
  },painted);scene.add(garden);

  /* ----- builds: every figure's bricks live in shared instanced pools ----- */
  const rand=(a,b)=>a+Math.random()*(b-a),pools={};
  const sites=SITES.map((s,i)=>{
    const y0=s.water?-.8:0;
    const figs=s.figures.map(n=>({name:n,bricks:toBricks(FIGURES[n]).map(b=>{
      const lit=b.c==='L'||b.c==='F',key=b.w+'x'+b.d+(lit?'*':'');
      const pool=pools[key]??={geo:brickGeo(b.w,b.d),lit,list:[]};
      const B={...b,x:b.x+s.at[0],y:b.y+y0,z:b.z+s.at[1],pool,id:pool.list.length};pool.list.push(B);return B})}));
    const hit=new THREE.Mesh(new THREE.BoxGeometry(s.size[0],s.size[1]*H,s.size[0]));
    hit.position.set(s.at[0],s.size[1]*H/2+y0,s.at[1]);hit.updateMatrixWorld();hit.userData.i=i;
    return{...s,figs,now:0,hit,moving:[],top:y0+s.size[1]*H};
  });
  for(const p of Object.values(pools)){
    p.mesh=new THREE.InstancedMesh(p.geo,p.lit?glow:plastic,p.list.length);
    p.mesh.castShadow=p.mesh.receiveShadow=true;p.mesh.frustumCulled=false;
    p.list.forEach((b,i)=>p.mesh.setColorAt(i,col.set(C[b.c])));scene.add(p.mesh);
  }
  const P=new THREE.Vector3(),Q=new THREE.Quaternion(),S=new THREE.Vector3(),I=new THREE.Quaternion();
  const put=(b,x,y,z,s,q=I)=>{b.pool.mesh.setMatrixAt(b.id,mat4.compose(P.set(x,y,z),q,S.setScalar(s)));b.pool.mesh.instanceMatrix.needsUpdate=true};
  const show=(fig,on)=>fig.bricks.forEach(b=>put(b,b.x,b.y,b.z,on?1:0));

  let time=0;
  const spin=()=>new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(-3,3),rand(-3,3),rand(-3,3)));
  function fly(site,fig,arriving,wait){
    const[cx,cz]=site.at;
    for(const b of fig.bricks){
      const a=Math.atan2(b.z-cz,b.x-cx)+rand(-.6,.6),r=rand(5,11);
      const t0=time+wait+(arriving?b.row*FLIGHT.layer+rand(0,FLIGHT.jitter):(fig.bricks.at(-1).row-b.row)*.015+rand(0,.12));
      site.moving.push({b,arriving,t0,dx:Math.cos(a)*r,dz:Math.sin(a)*r,up:rand(4,10),q:spin()});
      if(arriving)put(b,b.x,b.y,b.z,0);
    }
  }
  function rebuild(i){
    const s=sites[i];if(s.moving.length)return false;
    const old=s.figs[s.now];s.now=(s.now+1)%s.figs.length;const next=s.figs[s.now];
    if(calm){show(old,false);show(next,true)}else{fly(s,old,false,0);fly(s,next,true,.4)}
    onBuild(i,next.name);return true;
  }
  const smooth=k=>k*k*(3-2*k);
  function moveBricks(){
    for(const s of sites){
      if(!s.moving.length)continue;
      s.moving=s.moving.filter(m=>{
        const b=m.b,k=(time-m.t0)/(m.arriving?FLIGHT.in:FLIGHT.out);
        if(k<0)return true;
        if(k>=1){put(b,b.x,b.y,b.z,m.arriving?1:0);return false}
        if(m.arriving){                     // glide in above the spot, then click down
          const e=smooth(Math.min(1,k/.78)),f=1-e,drop=k<.78?1:1-((k-.78)/.22)**2;
          put(b,b.x+m.dx*f,b.y+m.up*f+Math.sin(e*Math.PI)*2+drop*1.1,b.z+m.dz*f,Math.min(1,k*6),Q.copy(m.q).slerp(I,e));
        }else{                              // pop up, tumble out, shrink away
          const e=1-(1-k)**2;
          put(b,b.x+m.dx*e,b.y+m.up*Math.sin(k*Math.PI*.75)*1.1,b.z+m.dz*e,k<.6?1:(1-k)/.4,Q.copy(I).slerp(m.q,e));
        }
        return true;
      });
    }
  }

  /* ----- camera: gentle parallax, drag to turn ----- */
  let W=1,Hh=1,yaw=.5,yawTo=.5,px=0,py=0,parX=0,parY=0;
  function resize(){
    W=canvas.clientWidth||1;Hh=canvas.clientHeight||1;
    renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.setSize(W,Hh,false);camera.aspect=W/Hh;
    const wide=camera.aspect>1.4;
    camera.setViewOffset(W,Hh,wide?-W*.07:0,wide?Hh*.012:-Hh*.05,W,Hh);
  }
  function aim(){
    const a=yaw+parX*.09,dist=Math.max(134,150/camera.aspect),pitch=.6-parY*.05;
    camera.position.set(Math.sin(a)*Math.cos(pitch)*dist,Math.sin(pitch)*dist+4,Math.cos(a)*Math.cos(pitch)*dist);
    camera.lookAt(0,4,0);
  }

  /* ----- pointer ----- */
  const ray=new THREE.Raycaster(),ndc=new THREE.Vector2(),floor=new THREE.Plane(new THREE.Vector3(0,1,0),0);
  const spot=new THREE.Vector3(0,0,99),spotTo=new THREE.Vector3(0,0,99);
  let hover=-1,inside=false,lastTouch=-99,drag=null,dirty=false;
  function pick(){
    ray.setFromCamera(ndc,camera);
    const h=ray.intersectObjects(sites.map(s=>s.hit))[0];return h?h.object.userData.i:-1;
  }
  const locate=e=>{const r=canvas.getBoundingClientRect();px=(e.clientX-r.left)/r.width*2-1;py=1-(e.clientY-r.top)/r.height*2;ndc.set(px,py);lastTouch=time};
  const on={
    pointermove(e){
      locate(e);
      if(drag){const dx=e.clientX-drag.x;if(Math.abs(dx)>6)drag.moved=true;if(drag.moved){yawTo=drag.yaw-dx*.006;canvas.classList.add('drag');return}}
      if(e.pointerType==='mouse'){inside=true;dirty=true}
    },
    pointerdown(e){locate(e);drag={x:e.clientX,yaw:yawTo,moved:false};if(e.pointerType==='mouse')canvas.setPointerCapture(e.pointerId)},
    pointerup(e){locate(e);if(drag&&!drag.moved){const i=pick();if(i>=0)rebuild(i);setHover(i)}drag=null;canvas.classList.remove('drag')},
    pointercancel(){drag=null;canvas.classList.remove('drag')},
    pointerleave(){inside=false;setHover(-1)}
  };
  for(const k in on)canvas.addEventListener(k,on[k]);
  function setHover(i){
    if(i===hover)return;hover=i;canvas.classList.toggle('hot',i>=0);
    if(i>=0)rebuild(i);onHover(i);
  }

  /* ----- one frame ----- */
  let ripple=0;
  function step(dt){
    time+=dt;
    if(dirty&&!drag){dirty=false;setHover(pick());ray.ray.intersectPlane(floor,spotTo)}
    ripple+=((inside&&hover<0?1:0)-ripple)*Math.min(1,dt*6);
    if(spot.z>90)spot.copy(spotTo);spot.lerp(spotTo,Math.min(1,dt*10));
    if(!calm){
      const a=ground.instanceMatrix.array;
      tiles.forEach((t,i)=>{
        const d=(t.x-spot.x)**2+(t.z-spot.z)**2;
        const want=t.busy?0:ripple*2*Math.exp(-d/13);t.lift+=(want-t.lift)*Math.min(1,dt*9);
        a[i*16+13]=baseY(t)+t.lift+(t.land?0:Math.sin(time*1.3+t.x*.35+t.z*.22)*.17);
      });
      ground.instanceMatrix.needsUpdate=true;
      for(const s of sites)if(s.water)s.bob=Math.sin(time*1.3+s.at[0])*.1;
      clouds.forEach(c=>c.position.x=c.userData.x+Math.sin(time*.12+c.userData.i*2)*5);
      parX+=(px-parX)*Math.min(1,dt*3);parY+=(py-parY)*Math.min(1,dt*3);
      if(autoplay&&time-lastTouch>IDLE_AFTER&&!drag){lastTouch=time-IDLE_AFTER+3.2;rebuild(Math.floor(Math.random()*sites.length))}
    }
    train.forEach((m,i)=>{const a=(calm?1:time*.22)-i*.335+1.1;m.position.set(Math.cos(a)*TRACK,.42,Math.sin(a)*TRACK);m.rotation.y=-a});
    yaw+=(yawTo-yaw)*Math.min(1,dt*7);
    moveBricks();aim();renderer.render(scene,camera);
  }

  function setLook(look){
    const n=look==='dark';
    sun.color.set(n?'#8f9dff':'#fff4de');sun.intensity=n?1.1:2.9;
    fill.intensity=n?.35:.5;scene.environmentIntensity=n?.16:.5;glow.userData.g.value=n?1.7:.25;
    renderer.toneMappingExposure=n?1.15:1;
  }

  /* ----- start: first figures assemble themselves ----- */
  sites.forEach((s,i)=>{s.figs.forEach(f=>show(f,false));if(calm)show(s.figs[0],true);else fly(s,s.figs[0],true,.1+i*.12)});
  resize();setLook('light');
  const ro=new ResizeObserver(resize);ro.observe(canvas);
  let visible=true,last=performance.now(),raf=0;
  const io=new IntersectionObserver(e=>{visible=e[0].isIntersecting});io.observe(canvas);
  const loop=now=>{raf=requestAnimationFrame(loop);const dt=Math.min(.05,(now-last)/1000);last=now;if(visible)step(dt)};
  raf=requestAnimationFrame(loop);

  return{
    rebuild,setLook,step,names:()=>sites.map(s=>s.figs[s.now].name),total:sites.reduce((n,s)=>n+s.figs.length,0),
    touch(){lastTouch=time},turn(a){yawTo=a},
    project(i){const s=sites[i],v=new THREE.Vector3(s.at[0],s.top,s.at[1]).project(camera);return[(v.x+1)/2*W,(1-v.y)/2*Hh]},
    stats:()=>({...renderer.info.render}),
    pause(){cancelAnimationFrame(raf)},
    destroy(){cancelAnimationFrame(raf);ro.disconnect();io.disconnect();for(const k in on)canvas.removeEventListener(k,on[k]);
      scene.traverse(o=>{o.geometry?.dispose();o.material?.dispose?.()});renderer.dispose()}
  };
}

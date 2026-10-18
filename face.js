import * as T from '/vendor/three.module.js';
import {GLTFLoader} from '/vendor/GLTFLoader.js';

const stage=document.querySelector('.stage');
const oldCanvas=document.getElementById('avatar');
if(oldCanvas) oldCanvas.style.display='none';
const canvas=document.createElement('canvas');
canvas.id='face-canvas';
canvas.setAttribute('aria-label','ELIA expressive digital face');
stage.prepend(canvas);

const scene=new T.Scene();
scene.background=new T.Color(0x070b16);
const camera=new T.PerspectiveCamera(31,1,.01,100);
const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:false});
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
renderer.outputColorSpace=T.SRGBColorSpace;
renderer.toneMapping=T.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.08;
renderer.setClearColor(0x070b16,0);

scene.add(new T.HemisphereLight(0xc8d8ff,0x11152a,1.65));
const key=new T.DirectionalLight(0xffe5cf,2.15); key.position.set(2.5,3.8,4.5); scene.add(key);
const fill=new T.DirectionalLight(0x6d9dff,.72); fill.position.set(-3,2,1); scene.add(fill);
const rim=new T.PointLight(0x65ddff,2.0,7); rim.position.set(-2,2.7,-1.5); scene.add(rim);

const root=new T.Group(); scene.add(root);
let faceMeshes=[], yaw=.06, pitch=.015, distance=5.6, focusY=1.65, drag=false, lx=0, ly=0, paused=false;
const clock=new T.Clock();

function styleMaterial(mesh){
  const n=(mesh.name||'').toLowerCase();
  const materials=Array.isArray(mesh.material)?mesh.material:[mesh.material];
  for(const mat of materials){
    if(!mat) continue;
    if(n.includes('eyeocclusion')||n.includes('tearline')){mat.color?.set(0x171b2d);mat.roughness=.28;mat.metalness=.05;}
    else if(n.includes('eye')){mat.color?.set(0x202b45);mat.roughness=.18;mat.metalness=.08;}
    else if(n.includes('teeth')){mat.color?.set(0xe8edf2);mat.roughness=.38;}
    else if(n.includes('tongue')){mat.color?.set(0xa76576);mat.roughness=.5;}
    else {mat.color?.set(0xc89f91);mat.roughness=.48;mat.metalness=.02;}
    mat.needsUpdate=true;
  }
}
function pose(name,v){for(const m of faceMeshes){const d=m.morphTargetDictionary;if(d&&d[name]!==undefined&&m.morphTargetInfluences)m.morphTargetInfluences[d[name]]=v;}}
function resize(){const r=stage.getBoundingClientRect();renderer.setSize(r.width,r.height,false);camera.aspect=Math.max(.1,r.width/r.height);camera.updateProjectionMatrix();}
function animate(){requestAnimationFrame(animate);if(!paused){const t=clock.getElapsedTime();pose('blink',Math.pow(Math.max(0,Math.sin(t*.42)),34));pose('jaw_open',Math.max(0,Math.sin(t*.55))*.018);pose('smile',.035+Math.sin(t*.3)*.012);root.rotation.y+=(yaw-root.rotation.y)*.08;root.rotation.x+=(pitch-root.rotation.x)*.08;camera.position.set(Math.sin(yaw)*distance,.15+focusY+Math.sin(pitch)*distance,Math.cos(yaw)*distance);camera.lookAt(0,focusY,0);}renderer.render(scene,camera);}

new GLTFLoader().load('/assets/elia/elia_face_rig.glb',g=>{
  root.add(g.scene);
  // The Blender asset is already normalized around the origin; keep a stable portrait camera.
  // Avoid deriving framing from pre-update bounds, which can produce a zero-height target.
  root.position.set(0,0,0);
  g.scene.traverse(o=>{if(o.isMesh){faceMeshes.push(o);styleMaterial(o);o.frustumCulled=false;}});
  resize(); animate();
},undefined,(error)=>{console.error('ELIA face asset failed to load',error);const detail=document.getElementById('state-detail');if(detail)detail.textContent='Face renderer error — reload to retry.';const banner=document.createElement('div');banner.textContent='ELIA face renderer unavailable';banner.style.cssText='position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);padding:14px 18px;border:1px solid #75e7ff66;border-radius:12px;background:#081020dd;color:#bfefff;font:13px system-ui;z-index:5';stage.appendChild(banner);});

canvas.style.cssText='position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:auto';
canvas.addEventListener('pointerdown',e=>{drag=true;lx=e.clientX;ly=e.clientY;canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!drag)return;yaw-=(e.clientX-lx)*.004;pitch=Math.max(-.18,Math.min(.22,pitch-(e.clientY-ly)*.0025));lx=e.clientX;ly=e.clientY;});
canvas.addEventListener('pointerup',()=>drag=false);canvas.addEventListener('pointercancel',()=>drag=false);
canvas.addEventListener('wheel',e=>{e.preventDefault();distance=Math.max(3.2,Math.min(8,distance+e.deltaY*.007));},{passive:false});
window.addEventListener('resize',resize);
const pause=document.getElementById('pause'); if(pause) pause.addEventListener('click',()=>{paused=!paused;pause.setAttribute('aria-pressed',String(paused));pause.textContent=paused?'Resume motion':'Pause motion';});

import React,{useEffect,useRef} from 'react';
import * as THREE from 'three';

export default function CatScene({state='idle',onFallback}){
 const mount=useRef(null),mood=useRef(state);mood.current=state;
 useEffect(()=>{
  const host=mount.current;if(!host)return;
  let renderer;
  try{renderer=new THREE.WebGLRenderer({alpha:true,antialias:(navigator.deviceMemory||8)>4,powerPreference:'low-power'})}catch{onFallback?.();return}
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setSize(144,166);renderer.setClearColor(0x000000,0);host.appendChild(renderer.domElement);
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(35,144/166,.1,100);camera.position.set(0,1.5,7);camera.lookAt(0,.85,0);
  scene.add(new THREE.HemisphereLight(0xfff2d4,0x32594a,2.3));const light=new THREE.DirectionalLight(0xffffff,3);light.position.set(-3,5,5);scene.add(light);
  const cat=new THREE.Group();scene.add(cat);const fur=new THREE.MeshStandardMaterial({color:0xd68949,roughness:.73}),cream=new THREE.MeshStandardMaterial({color:0xffdbab,roughness:.9}),hood=new THREE.MeshStandardMaterial({color:0x21473b,roughness:.85}),black=new THREE.MeshStandardMaterial({color:0x142018,roughness:.35}),mint=new THREE.MeshStandardMaterial({color:0xace2b8,roughness:.3});
  function sphere(parent,x,y,z,rx,ry,rz,mat){const mesh=new THREE.Mesh(new THREE.SphereGeometry(1,24,16),mat);mesh.position.set(x,y,z);mesh.scale.set(rx,ry,rz);parent.add(mesh);return mesh}
  sphere(cat,0,.35,0,.63,.78,.5,hood);const head=new THREE.Group();head.position.y=1.2;cat.add(head);sphere(head,0,0,0,.8,.65,.55,fur);
  for(const x of [-.54,.54]){const ear=new THREE.Mesh(new THREE.ConeGeometry(.3,.63,3),fur);ear.position.set(x,.51,0);ear.rotation.z=x<0?.2:-.2;head.add(ear);sphere(head,x*.55,-.15,.48,.26,.22,.14,cream)}
  const eyes=[];for(const x of [-.32,.32]){sphere(head,x,.08,.47,.17,.21,.09,black);eyes.push(sphere(head,x,.08,.555,.07,.1,.035,mint));sphere(head,x-.026,.13,.58,.029,.035,.02,cream)}
  sphere(head,0,-.16,.62,.085,.055,.055,black);const arm=sphere(cat,.65,.4,.05,.18,.48,.2,hood);arm.rotation.z=-.35;sphere(cat,-.65,.4,.05,.18,.48,.2,hood);for(const x of [-.28,.28])sphere(cat,x,-.35,.25,.27,.18,.38,fur);
  const tail=new THREE.Mesh(new THREE.TorusGeometry(.5,.12,12,24,Math.PI*1.3),fur);tail.position.set(.58,-.05,-.25);tail.rotation.z=-1.1;cat.add(tail);
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');let pointer={x:0,y:0},frame=0,last=0;
  const move=e=>{if(!reduced.matches)pointer={x:(e.clientX/innerWidth-.5)*.35,y:(e.clientY/innerHeight-.5)*.15}};
  function render(t=0){if(document.hidden)return;if(t-last>30||reduced.matches){last=t;head.rotation.y=pointer.x;head.rotation.x=pointer.y;cat.position.y=reduced.matches?0:Math.sin(t/1300)*.035;arm.rotation.z=mood.current==='pointing'?-1.7:-.35;tail.rotation.y=reduced.matches?0:Math.sin(t/650)*.15;eyes.forEach(e=>e.scale.y=mood.current==='thinking'?.055:.1);renderer.render(scene,camera)}if(!reduced.matches)frame=requestAnimationFrame(render)}
  const visibility=()=>{cancelAnimationFrame(frame);if(!document.hidden)render()};document.addEventListener('visibilitychange',visibility);window.addEventListener('pointermove',move,{passive:true});reduced.addEventListener('change',visibility);render();
  return()=>{cancelAnimationFrame(frame);document.removeEventListener('visibilitychange',visibility);window.removeEventListener('pointermove',move);reduced.removeEventListener('change',visibility);scene.traverse(o=>{o.geometry?.dispose()});[fur,cream,hood,black,mint].forEach(m=>m.dispose());renderer.dispose();renderer.domElement.remove()};
 },[onFallback]);
 return <div ref={mount} className="croix-webgl-cat" aria-hidden="true"/>;
}

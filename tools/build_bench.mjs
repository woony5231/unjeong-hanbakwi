/* Poly Haven modular_street_seating(CC0)에서 등받이 벤치 하나를 뽑아 가볍게 줄임.
   필요한 것: npm i meshoptimizer (MIT)
   쓰는 법:   node tools/build_bench.mjs 받은폴더/modular_street_seating.gltf assets/props/bench.bin
   파일 모양: [글 길이 u32][JSON {part:{v,i}}][부품마다 위치 i16x3(1/8192 m), 방향 i8x3, 무늬자리 u16x2(1/16384), 번호 u16] */
import fs from 'node:fs';import path from 'node:path';import {MeshoptSimplifier as S} from 'meshoptimizer';
await S.ready;
const [,,src,out]=process.argv,g=JSON.parse(fs.readFileSync(src)),bufs=g.buffers.map(b=>fs.readFileSync(path.join(path.dirname(src),b.uri)));
const N={VEC3:3,VEC2:2,SCALAR:1,VEC4:4},T={5126:Float32Array,5123:Uint16Array,5125:Uint32Array};
function acc(i){const a=g.accessors[i],v=g.bufferViews[a.bufferView],n=N[a.type],C=T[a.componentType],b=bufs[v.buffer],o=(v.byteOffset||0)+(a.byteOffset||0),st=v.byteStride||n*C.BYTES_PER_ELEMENT,r=new Float64Array(a.count*n);
  for(let k=0;k<a.count;k++){const w=new C(b.buffer.slice(b.byteOffset+o+k*st,b.byteOffset+o+k*st+n*C.BYTES_PER_ELEMENT));for(let j=0;j<n;j++)r[k*n+j]=w[j];}return r;}
const rot=(q,v)=>{const [x,y,z,w]=q,[a,b,c]=v,tx=2*(y*c-z*b),ty=2*(z*a-x*c),tz=2*(x*b-y*a);return [a+w*tx+y*tz-z*ty,b+w*ty+z*tx-x*tz,c+w*tz+x*ty-y*tx];};
function part(name,at,mir){const n=g.nodes.find(q=>q.name===name),p=g.meshes[n.mesh].primitives[0],P=acc(p.attributes.POSITION),M=acc(p.attributes.NORMAL),U=acc(p.attributes.TEXCOORD_0),I=[...acc(p.indices)],t=at||n.translation||[0,0,0],q=n.rotation||[0,0,0,1],m=mir?-1:1,r={p:[],n:[],u:[],i:[]};
  for(let k=0;k<P.length/3;k++){const a=rot(q,[P[3*k],P[3*k+1],P[3*k+2]]),b=rot(q,[M[3*k],M[3*k+1],M[3*k+2]]);r.p.push(m*a[0]+t[0],a[1]+t[1],a[2]+t[2]);r.n.push(m*b[0],b[1],b[2]);r.u.push(U[2*k],U[2*k+1]);}
  for(let k=0;k<I.length;k+=3)r.i.push(I[k],mir?I[k+2]:I[k+1],mir?I[k+1]:I[k+2]);return r;}
function join(L){const r={p:[],n:[],u:[],i:[]};for(const a of L){const o=r.p.length/3;r.p.push(...a.p);r.n.push(...a.n);r.u.push(...a.u);r.i.push(...a.i.map(x=>x+o));}return r;}
/* 가운데를 0에 맞춤: 원본 좌판 가운데가 x=-1.16 */
const off=1.16,mv=(n,mir)=>{const t=(g.nodes.find(q=>q.name===n).translation||[0,0,0]);return [mir?-(t[0]+off):t[0]+off,t[1],t[2]];};
const wood=join([part('seat',mv('seat')),part('seat_back',mv('seat_back'))]);
/* 다리와 팔걸이는 원본에서 옆 좌판과 이어지게 떨어져 있어, 벤치 하나로 서도록 좌판 끝에 붙임 */
const X={legs_single:0.99,back_support_r:0.885,arm_rest_01:0.99};
let iron=join(Object.keys(X).flatMap(n=>[0,1].map(k=>{const t=mv(n);return part(n,[k?X[n]:-X[n],t[1],t[2]],k);})).concat([-0.2,0.2].map(z=>part('crossbar',[0,0.405,z]))));
{ /* 철 부품: 같은 자리 점을 합친 뒤 삼각형 줄이기, 방향은 다시 계산 */
  const key=new Map(),mp=[],pos=[];for(let k=0;k<iron.p.length/3;k++){const s=iron.p.slice(3*k,3*k+3),h=s.map(x=>Math.round(x*5000)).join();if(!key.has(h)){key.set(h,pos.length/3);pos.push(...s);}mp.push(key.get(h));}
  const idx=new Uint32Array(iron.i.map(x=>mp[x])),want=+(process.argv[4]||900)*3,[res,err]=S.simplify(idx,new Float32Array(pos),3,want,0.02,['Prune']);
  console.log('철 삼각형',idx.length/3,'→',res.length/3,'오차',err.toFixed(4));
  const r={p:[],n:[],u:[],i:[]},F=[];for(let k=0;k<res.length;k+=3){const [a,b,c]=[0,1,2].map(j=>pos.slice(3*res[k+j],3*res[k+j]+3)),e=b.map((x,j)=>x-a[j]),f=c.map((x,j)=>x-a[j]),n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]];F.push(n);}
  const at=new Map();res.forEach((v,k)=>{if(!at.has(v))at.set(v,[]);at.get(v).push(k/3|0);});const un=n=>{const l=Math.hypot(...n)||1;return n.map(x=>x/l);},dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],seen=new Map();
  res.forEach((v,k)=>{const f=un(F[k/3|0]);let s=[0,0,0];for(const t of at.get(v))if(dot(f,un(F[t]))>0.75)s=s.map((x,j)=>x+F[t][j]);s=un(s);const h=v+'|'+s.map(x=>Math.round(x*40)).join();if(!seen.has(h)){seen.set(h,r.p.length/3);r.p.push(...pos.slice(3*v,3*v+3));r.n.push(...s);r.u.push(0,0);}r.i.push(seen.get(h));});iron=r;}
const head={},body=[];const pad=b=>{const r=Buffer.alloc(Math.ceil(b.length/4)*4);b.copy(r);return r;},B=a=>pad(Buffer.from(a.buffer));
for(const [k,m] of [['wood',wood],['iron',iron]]){const u0=Math.floor(Math.min(...m.u)),q=m.u.map(x=>Math.round((x-u0)*16384));if(Math.max(...q)>65535||Math.min(...q)<0)throw 'uv 범위';head[k]={v:m.p.length/3,i:m.i.length};
  body.push(B(new Int16Array(m.p.map(x=>Math.round(x*8192)))),B(new Int8Array(m.n.map(x=>Math.round(x*127)))),B(new Uint16Array(q)),B(new Uint16Array(m.i)));}
let j=Buffer.from(JSON.stringify(head));j=Buffer.concat([j,Buffer.alloc((4-j.length%4)%4,32)]);const l=Buffer.alloc(4);l.writeUInt32LE(j.length);
fs.writeFileSync(out,Buffer.concat([l,j,...body]));console.log(head,fs.statSync(out).size,'바이트');

/* 운정 한바퀴: 홈 화면에 설치하고 인터넷 없이도 켜기 위한 파일 (서비스 워커)
   - 게임 화면은 늘 인터넷의 새 것을 먼저 받고, 안 되거나 4초 넘게 답이 없을 때만 저장해 둔 것을 씀
   - 그림과 아이콘은 저장해 둔 것을 바로 쓰고, 뒤에서 새 것으로 바꿔 둠
   - 이 게임의 파일만 다룸. 날씨(open-meteo) 같은 다른 주소는 건드리지 않음
   assets 에 파일을 더하거나 빼면 FILES 도 고치고 V 의 숫자를 올릴 것 */
var V='unjeong-2',PAGE='./',WAIT=4000;
var FILES=[PAGE,'manifest.webmanifest',
  'assets/icon/icon.svg','assets/icon/icon-192.png',
  'assets/props/bench.bin','assets/props/bench_wood.webp','assets/props/bench_wood_n.webp',
  'assets/tx/brick.webp','assets/tx/brick_n.jpg','assets/tx/deck_a.webp','assets/tx/deck_n.jpg','assets/tx/grass_a.webp','assets/tx/grass_n.jpg',
  'assets/tx/pave_a.webp','assets/tx/pave_n.jpg','assets/tx/road_a.webp','assets/tx/road_n.jpg',
  'assets/load/l_hill_day.webp','assets/load/l_hill_ngt.webp','assets/load/l_hill_sun.webp',
  'assets/load/l_lake_day.webp','assets/load/l_lake_ngt.webp','assets/load/l_lake_sun.webp',
  'assets/load/l_shop_day.webp','assets/load/l_shop_ngt.webp','assets/load/l_shop_sun.webp',
  'assets/load/p_hill_day.webp','assets/load/p_hill_ngt.webp','assets/load/p_hill_sun.webp',
  'assets/load/p_lake_day.webp','assets/load/p_lake_ngt.webp','assets/load/p_lake_sun.webp',
  'assets/load/p_shop_day.webp','assets/load/p_shop_ngt.webp','assets/load/p_shop_sun.webp'];
var BASE=new URL('./',self.location).pathname;

self.addEventListener('install',function(e){
  e.waitUntil(caches.open(V).then(function(c){return c.addAll(FILES);}).then(function(){return self.skipWaiting();}));
});
self.addEventListener('activate',function(e){
  e.waitUntil(caches.keys().then(function(k){
    return Promise.all(k.filter(function(n){return /^unjeong-\d+$/.test(n)&&n!==V;}).map(function(n){return caches.delete(n);}));
  }).then(function(){return self.clients.claim();}));
});

/* 새로 받은 것이 저장할 만하면 저장. 로그인 화면 같은 곳으로 돌려진 답은 저장하지 않음 */
function keep(e,c,key,old,res){
  var tag=res.headers.get('etag');
  if(res.status===200&&res.type==='basic'&&!res.redirected&&!(old&&tag&&tag===old.headers.get('etag')))
    e.waitUntil(c.put(key,res.clone()).catch(function(){}));
  return res;
}
function page(e){
  return caches.open(V).then(function(c){return c.match(PAGE).then(function(old){
    var net=fetch(e.request).then(function(r){return old&&r.status>=500?old:keep(e,c,PAGE,old,r);});
    if(!old)return net;
    var safe=net.catch(function(){return old;});
    e.waitUntil(safe);
    return Promise.race([safe,new Promise(function(ok){setTimeout(function(){ok(old);},WAIT);})]);
  });});
}
function file(e){
  return caches.open(V).then(function(c){return c.match(e.request,{ignoreSearch:true}).then(function(old){
    var net=fetch(e.request).then(function(r){return keep(e,c,e.request,old,r);});
    if(!old)return net;
    e.waitUntil(net.catch(function(){}));
    return old;
  });});
}
self.addEventListener('fetch',function(e){
  var r=e.request,u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==self.location.origin||u.pathname.indexOf(BASE)!==0)return;
  var p=u.pathname.slice(BASE.length);
  if(r.mode==='navigate'){if(p===''||p==='index.html')e.respondWith(page(e));}
  else if(/^assets\//.test(p)||p==='manifest.webmanifest')e.respondWith(file(e));
});

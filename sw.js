// ÉlecRoute – fonctionnement hors ligne
const APP='elecroute-app-v8';      // application + bibliothèques
const DATA='elecroute-data-v1';    // bornes, zones de danger, carte de France (changer en cas de mise à jour des fichiers)
const TILES='elecroute-tiles-v1';  // fond de carte détaillé déjà consulté
const MAX_TILES=6000;

const SHELL=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js',
  'https://unpkg.com/maplibre-gl@5.24.1/dist/maplibre-gl.css',
  'https://unpkg.com/maplibre-gl@5.24.1/dist/maplibre-gl.js',
  'https://unpkg.com/@maplibre/maplibre-gl-leaflet@0.1.4/leaflet-maplibre-gl.js'];
const DATAFILES=['./bornes.json','./radars.json','./carte-france.json'];

self.addEventListener('install',e=>{e.waitUntil((async()=>{
  const a=await caches.open(APP);await Promise.all(SHELL.map(u=>a.add(u).catch(()=>{})));
  const d=await caches.open(DATA);await Promise.all(DATAFILES.map(u=>d.add(u).catch(()=>{})));
  await self.skipWaiting();
})())});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>![APP,DATA,TILES].includes(x)).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});

async function trim(){const c=await caches.open(TILES);const keys=await c.keys();if(keys.length>MAX_TILES)for(const k of keys.slice(0,keys.length-MAX_TILES))await c.delete(k)}

self.addEventListener('fetch',e=>{
  const req=e.request;if(req.method!=='GET')return;
  const u=new URL(req.url);
  // Données : cache d'abord (disponibles hors ligne), mise à jour en arrière-plan
  if(u.origin===location.origin&&/\/(bornes|radars|carte-france)\.json$/.test(u.pathname)){
    e.respondWith(caches.open(DATA).then(async c=>{const hit=await c.match(req,{ignoreSearch:true});
      const net=fetch(req).then(r=>{if(r.ok)c.put(req,r.clone());return r}).catch(()=>null);
      return hit||(await net)||new Response('{}',{status:503})}));
    return;
  }
  // Application : réseau d'abord, cache en secours
  if(u.origin===location.origin||u.host==='cdnjs.cloudflare.com'||u.host==='unpkg.com'){
    e.respondWith(fetch(req).then(r=>{if(r.ok){const cp=r.clone();caches.open(APP).then(c=>c.put(req,cp))}return r}).catch(()=>caches.match(req)));
    return;
  }
  // Fond de carte OpenFreeMap : cache d'abord (zones déjà vues disponibles hors ligne)
  if(u.host==='tiles.openfreemap.org'&&(/^\/styles\//.test(u.pathname)||!/\.(pbf|png|webp|json)$/.test(u.pathname)||/^\/planet\/?$/.test(u.pathname))){
    // style et description des tuiles : réseau d'abord (versions qui changent), cache en secours
    e.respondWith(fetch(req).then(r=>{if(r.ok){const cp=r.clone();caches.open(TILES).then(c=>c.put(req,cp))}return r}).catch(()=>caches.match(req)));
    return;
  }
  if(u.host==='tiles.openfreemap.org'){
    e.respondWith(caches.open(TILES).then(async c=>{const hit=await c.match(req);if(hit)return hit;
      try{const r=await fetch(req);if(r.ok){c.put(req,r.clone());if(Math.random()<0.02)trim()}return r}catch(err){return new Response('',{status:504})}}));
  }
});

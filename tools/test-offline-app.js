/* DOM/API contract simulation. Tests the actual app.js without networking. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const ROOT=path.resolve(__dirname,'../site'),C=require('../site/catalogo.json'),E=require('../site/engine.js'),P=require('../site/player-config.js');
class El{
 constructor(id=''){this.id=id;this.attrs={};this.children=[];this.dataset={};this.value='';this.checked=false;this.hidden=false;this.textContent='';this._classes=new Set();this.classList={toggle:(k,b)=>{const on=b===undefined?!this._classes.has(k):b;on?this._classes.add(k):this._classes.delete(k);return on;},contains:k=>this._classes.has(k)};this.span={textContent:''};}
 append(...e){this.children.push(...e);}replaceChildren(...e){this.children=e;}setAttribute(k,v){this.attrs[k]=String(v);}getAttribute(k){return this.attrs[k];}querySelector(){return this.span;}closest(){return this;}showModal(){this.open=true;}close(){this.open=false;}
}
class Video extends El{
 constructor(){super();this.listeners={};this.duration=42;this.currentTime=0;this.ended=false;this.error=null;native.push(this);}
 addEventListener(k,f){(this.listeners[k]??=[]).push(f);}
 emit(k){for(const f of this.listeners[k]||[])f();}
 play(){this.emit('playing');return Promise.resolve();}
 pause(){this.emit('pause');}
 removeAttribute(k){delete this[k];}
 load(){if(this.src)setTimeout(()=>this.emit('loadedmetadata'),1);}
 end(){this.ended=true;this.emit('ended');}
}
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8'),ids={};for(const tag of html.matchAll(/<[^>]+\bid="([^"]+)"[^>]*>/g)){const el=new El(tag[1]);el.checked=/\bchecked\b/.test(tag[0]);el.hidden=/\bhidden\b/.test(tag[0]);ids[tag[1]]=el;}
const $=id=>{if(!ids[id])throw Error('Unknown DOM id '+id);return ids[id];};
const eras=[1990,2000].map(v=>{const e=new El();e.dataset.eraChoice=String(v);return e;});const modes=['classic','live','kids','music'].map(v=>{const e=new El();e.dataset.mode=v;return e;});
const data=new Map(),load=[],fx=[],native=[],document={body:new El(),head:new El(),getElementById:$,querySelectorAll:s=>s==='[data-era-choice]'?eras:modes,createElement:tag=>tag==='video'?new Video():new El(),addEventListener:()=>{}};let latest;
const YT={PlayerState:{PLAYING:1,PAUSED:2,BUFFERING:3,ENDED:0},Player:class{constructor(id,o){this.o=o;this.iframe=id;const u=new URL(id.src);this.id=u.pathname.split('/').pop();this.pos=Number(u.searchParams.get('start'));assert.equal(id.referrerPolicy,'strict-origin-when-cross-origin');assert.equal(u.origin,'https://www.youtube.com');assert.equal(u.searchParams.get('origin'),'http://localhost:8765');load.push(this);latest=this;setTimeout(()=>o.events.onReady({target:this}),10);}pauseVideo(){this.o.events.onStateChange({data:2,target:this});}getIframe(){return {getBoundingClientRect:()=>({top:0,left:0,bottom:300,right:400,width:400,height:300})};}setVolume(v){this.volume=v;}mute(){this.muted=true;}unMute(){this.muted=false;}playVideo(){this.o.events.onStateChange({data:1,target:this});}getCurrentTime(){return this.pos;}getDuration(){return 1320;}destroy(){this.destroyed=true;}end(){this.o.events.onStateChange({data:0,target:this});}error(code=150){this.o.events.onError({data:code,target:this});}}};
const window={TVPlayerConfig:P,TVEngine:E,TVEffects:{play:(kind,level)=>fx.push([kind,level]),ready(){}},YT};const context=vm.createContext({window,document,location:{protocol:'http:',origin:'http://localhost:8765'},localStorage:{getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v)},fetch:async url=>({ok:true,json:async()=>url==='catalogo.json'?C:url==='disponibilidade.json'?{version:1,checkedAt:new Date().toISOString(),videos:Object.fromEntries(C.map(v=>[v.id,'embeddable']))}:{version:1,videos:Object.fromEntries(C.map(v=>[v.id,{bytes:1000,duration:v.duration,height:360}]))}}),matchMedia:()=>({matches:false}),innerHeight:900,innerWidth:1400,setTimeout,clearTimeout,setInterval:()=>{},console,URL});
vm.runInContext(fs.readFileSync(path.join(ROOT,'app.js'),'utf8'),context);
const wait=(ms=0)=>new Promise(r=>setTimeout(r,ms));const run=code=>vm.runInContext(code,context);
(async()=>{
 await wait(15);assert.equal($('local-count').textContent,'52 de 52 vídeos locais');
 $('snow-enabled').checked=false;$('start').onclick();await wait(140);
 assert.equal(load.length,0);assert.equal(native.length,1);assert.equal($('signal-readout').textContent,'● NO AR · LOCAL');
 assert.equal($('original').hidden,true);assert($('program-meta').textContent.includes('Arquivo local'));
 $('vol-down').onclick();assert.equal(native[0].volume,.55);$('play-pause').onclick();assert.equal($('signal-readout').textContent,'Ⅱ PAUSADO');$('play-pause').onclick();
 eras[1].onclick();run("switchChannel('fox')");await wait(140);assert.equal(load.length,0);
 native.at(-1).end();await wait(140);assert.equal($('mode-badge').textContent,'INTERVALO');assert(native.at(-1).src.includes('Zr0WfYyDf5w'));
 native.at(-1).end();await wait(140);assert.equal($('mode-badge').textContent,'CLÁSSICO');
 // Actual local video path is preferred and the broadcast offset is preserved.
 run("tune(false,{video:listFor()[0],offset:12})");await wait(140);assert.equal(native.at(-1).currentTime,12);
 // Local playback error falls back to YouTube only in mixed mode.
 native.at(-1).emit('error');await wait(140);assert.equal(load.length,1);
 $('local-only').checked=true;$('local-only').onchange();await wait(140);assert.equal(load.length,1);assert.equal(run('currentSource'),'local');
 native.at(-1).emit('error');await wait(140);assert.equal(load.length,1);assert($('status').textContent.includes('arquivo local'));
 $('power').onclick();assert.equal($('signal-readout').textContent,'● STANDBY');
 console.log('PASS: local first, no YouTube requests in offline mode, volume/pause, local commercials, offsets, mixed fallback, strict offline error.');
})().catch(e=>{console.error(e);process.exitCode=1;});

/* Efeitos locais: ruído e cliques sintetizados, sem arquivos de áudio. */
(function(root){
'use strict';
let ctx=null,noise=null,lastClick=-Infinity;
function ready(){try{const Audio=root.AudioContext||root.webkitAudioContext;if(!Audio)return;if(!ctx)ctx=new Audio();if(ctx.state==='suspended')ctx.resume().catch(()=>{});}catch{}}
function play(kind,level){if(!ctx||ctx.state!=='running'||level<=0)return;const now=ctx.currentTime;if(kind==='click'&&now-lastClick<.045)return;if(kind==='click')lastClick=now;const gain=ctx.createGain(),strength=Math.min(1,Math.max(0,level));gain.connect(ctx.destination);if(kind==='static'){if(!noise){noise=ctx.createBuffer(1,Math.floor(ctx.sampleRate*.22),ctx.sampleRate);const d=noise.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=(Math.random()*2-1)*.55;}const src=ctx.createBufferSource(),filter=ctx.createBiquadFilter();src.buffer=noise;filter.type='bandpass';filter.frequency.value=1500;filter.Q.value=.65;src.connect(filter);filter.connect(gain);gain.gain.setValueAtTime(.0001,now);gain.gain.linearRampToValueAtTime(.105*strength,now+.012);gain.gain.exponentialRampToValueAtTime(.0001,now+.2);src.start();src.stop(now+.22);src.onended=()=>{src.disconnect();filter.disconnect();gain.disconnect();};return;}
const osc=ctx.createOscillator();osc.type=kind==='power'?'sine':'triangle';osc.frequency.setValueAtTime(kind==='power'?175:740,now);osc.frequency.exponentialRampToValueAtTime(kind==='power'?70:310,now+.045);osc.connect(gain);gain.gain.setValueAtTime(.0001,now);gain.gain.linearRampToValueAtTime(.09*strength,now+.003);gain.gain.exponentialRampToValueAtTime(.0001,now+.055);osc.start();osc.stop(now+.06);osc.onended=()=>{osc.disconnect();gain.disconnect();};}
root.TVEffects={ready,play};
})(window);

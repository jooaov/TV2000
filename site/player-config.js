/* Documented YouTube embed parameters, not a video proxy. */
(function(root){
'use strict';
function embedURL(id,origin,offset=0,controls=false){
 if(!/^[A-Za-z0-9_-]{11}$/.test(id))throw new Error('ID de vídeo inválido');
 const page=new URL(origin);if(!['http:','https:'].includes(page.protocol))throw new Error('Abra a TV por HTTP ou HTTPS.');
 const u=new URL('https://www.youtube.com/embed/'+id);
 // Retained to match the reference embed; YouTube currently ignores modestbranding.
 const p={enablejsapi:'1',origin:page.origin,autoplay:'0',controls:controls?'1':'0',modestbranding:'1',playsinline:'1',rel:'0',disablekb:controls?'0':'1',fs:controls?'1':'0',start:String(Math.max(0,Math.floor(offset)||0))};
 for(const [k,v] of Object.entries(p))u.searchParams.set(k,v);
 return u.toString();
}
function errorInfo(code){
 switch(Number(code)){
 case 2:return {title:'ID inválido',message:'O YouTube rejeitou o identificador ou os parâmetros do vídeo.',skip:true};
 case 100:return {title:'Vídeo indisponível',message:'Este vídeo foi removido, não existe ou está privado.',skip:true};
 case 101:case 150:return {title:'Incorporação não permitida',message:'O proprietário deste vídeo não permite reprodução incorporada. Veja o original ou sintonize outro programa.',skip:true};
 case 153:return {title:'Erro de identificação (153)',message:'O YouTube não recebeu o Referer ou a identificação do site. Abra pelo iniciador, teste o diagnóstico e confira bloqueadores/privacidade.',skip:false};
 case 5:return {title:'Falha de reprodução HTML5',message:'Não foi possível reproduzir neste navegador. Tente novamente ou use o diagnóstico.',skip:false};
 default:return {title:'Falha de sintonia',message:'Erro do player. Confira a conexão e teste o diagnóstico.',skip:false};
 }
}
function makeIframe(doc,id,origin,offset,controls){
 const f=doc.createElement('iframe');f.id='player';f.title='Vídeo incorporado do YouTube';f.referrerPolicy='strict-origin-when-cross-origin';f.allow='autoplay; encrypted-media; fullscreen; picture-in-picture';f.allowFullscreen=true;f.src=embedURL(id,origin,offset,controls);return f;
}
const api={embedURL,errorInfo,makeIframe};if(typeof module!=='undefined')module.exports=api;else root.TVPlayerConfig=api;
})(typeof window==='undefined'?globalThis:window);

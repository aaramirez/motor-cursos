(function(){
const $=s=>document.querySelector(s);
const root=document.documentElement;
const tok=n=>getComputedStyle(root).getPropertyValue(n).trim();
const fmt=(n,d=2)=>{const p=Math.pow(10,d);const r=Math.round(n*p)/p;return (Object.is(r,-0)?0:r).toFixed(d);};
const short=n=>{const r=Math.round(n*100)/100;return String(Object.is(r,-0)?0:r);};
const num=id=>parseFloat($(id).value);
const renders=[];

function canvasWidget(c,ratio,draw){
  const ctx=c.getContext('2d');
  const r=()=>{const w=c.clientWidth;if(!w)return;const rt=typeof ratio==='function'?ratio(w):ratio;const h=Math.round(w*rt);const d=window.devicePixelRatio||1;c.width=Math.round(w*d);c.height=Math.round(h*d);c.style.height=h+'px';ctx.setTransform(d,0,0,d,0,0);draw(ctx,w,h);};
  renders.push(r);new ResizeObserver(r).observe(c);r();return r;
}
const rerenderAll=()=>renders.forEach(r=>r());
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change',rerenderAll);
new MutationObserver(rerenderAll).observe(root,{attributes:true,attributeFilter:['data-theme']});
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(rerenderAll);

function niceStep(range){const raw=range/8;const m=Math.pow(10,Math.floor(Math.log10(raw)));const n=raw/m;return (n<1.5?1:n<3?2:n<7?5:10)*m;}
function frame(ctx,w,h,v){
  const p={l:34,r:10,t:10,b:22};
  // v.etiqueta: formato de las marcas de los ejes (coma decimal, múltiplos de π, potencias de 10…); sin ella, short
  const et=v.etiqueta||short;
  ctx.font='11px '+tok('--f-mono');
  // Si una marca vertical no cabe (10⁻¹², 0,00001), el margen izquierdo crece lo justo, hasta un cuarto del ancho
  if(!v.equal&&ctx.measureText){const s=v.sy||niceStep(v.y1-v.y0);let m=0;for(let y=Math.ceil(v.y0/s)*s;y<=v.y1+1e-9;y+=s)m=Math.max(m,(ctx.measureText(et(y))||{}).width||0);p.l=Math.max(p.l,Math.min(Math.ceil(m)+7,Math.round(w/4)));}
  const pw=w-p.l-p.r,ph=h-p.t-p.b;
  let x0=v.x0,x1=v.x1,y0=v.y0,y1=v.y1;
  if(v.equal){const s=(x1-x0)/pw;const half=ph*s/2;const cy=v.cy||0;y0=cy-half;y1=cy+half;}
  const X=x=>p.l+(x-x0)/(x1-x0)*pw,Y=y=>p.t+(y1-y)/(y1-y0)*ph;
  const IX=px=>x0+(px-p.l)/pw*(x1-x0),IY=py=>y1-(py-p.t)/ph*(y1-y0);
  ctx.clearRect(0,0,w,h);
  const sx=v.sx||niceStep(x1-x0),sy=v.sy||niceStep(y1-y0);
  ctx.lineWidth=1;ctx.strokeStyle=tok('--grid');
  for(let x=Math.ceil(x0/sx)*sx;x<=x1+1e-9;x+=sx){ctx.beginPath();ctx.moveTo(X(x),p.t);ctx.lineTo(X(x),p.t+ph);ctx.stroke();}
  for(let y=Math.ceil(y0/sy)*sy;y<=y1+1e-9;y+=sy){ctx.beginPath();ctx.moveTo(p.l,Y(y));ctx.lineTo(p.l+pw,Y(y));ctx.stroke();}
  ctx.strokeStyle=tok('--muted');ctx.lineWidth=1.2;
  if(y0<=0&&y1>=0){ctx.beginPath();ctx.moveTo(p.l,Y(0));ctx.lineTo(p.l+pw,Y(0));ctx.stroke();}
  if(x0<=0&&x1>=0){ctx.beginPath();ctx.moveTo(X(0),p.t);ctx.lineTo(X(0),p.t+ph);ctx.stroke();}
  ctx.fillStyle=tok('--muted');
  ctx.textAlign='center';ctx.textBaseline='top';
  for(let x=Math.ceil(x0/sx)*sx;x<=x1+1e-9;x+=sx)ctx.fillText(et(x),X(x),p.t+ph+5);
  ctx.textAlign='right';ctx.textBaseline='middle';
  for(let y=Math.ceil(y0/sy)*sy;y<=y1+1e-9;y+=sy)ctx.fillText(et(y),p.l-5,Y(y));
  return {X,Y,IX,IY,x0,x1,y0,y1,p,pw,ph,clip(){ctx.save();ctx.beginPath();ctx.rect(p.l,p.t,pw,ph);ctx.clip();}};
}
function curve(ctx,F,f,color,lw,dash){
  F.clip();ctx.strokeStyle=color;ctx.lineWidth=lw||2.5;ctx.setLineDash(dash||[]);ctx.beginPath();
  const N=500,span=F.y1-F.y0;let pen=false;
  for(let i=0;i<=N;i++){const x=F.x0+(F.x1-F.x0)*i/N;const y=f(x);if(!isFinite(y)||y>F.y1+span*3||y<F.y0-span*3){pen=false;continue;}const px=F.X(x),py=F.Y(y);pen?ctx.lineTo(px,py):ctx.moveTo(px,py);pen=true;}
  ctx.stroke();ctx.restore();
}
function dot(ctx,x,y,color,r){ctx.beginPath();ctx.arc(x,y,r||5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();}
function arrow(ctx,x0,y0,x1,y1,color,lw){
  const a=Math.atan2(y1-y0,x1-x0),L=Math.hypot(x1-x0,y1-y0),hd=Math.min(12,L*.4);
  ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=lw||3;ctx.setLineDash([]);
  ctx.beginPath();ctx.moveTo(x0,y0);ctx.lineTo(x1-hd*.7*Math.cos(a),y1-hd*.7*Math.sin(a));ctx.stroke();
  ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x1-hd*Math.cos(a-.4),y1-hd*Math.sin(a-.4));ctx.lineTo(x1-hd*Math.cos(a+.4),y1-hd*Math.sin(a+.4));ctx.closePath();ctx.fill();
}
function label(ctx,t,x,y,color,align){ctx.font='600 14px '+tok('--f-body');ctx.fillStyle=color;ctx.textAlign=align||'left';ctx.textBaseline='middle';ctx.fillText(t,x,y);}
function hexRgb(h){h=h.replace('#','');if(h.length===3)h=h.split('').map(c=>c+c).join('');const n=parseInt(h,16);return [n>>16&255,n>>8&255,n&255];}
function lerp(a,b,t){return a.map((v,i)=>Math.round(v+(b[i]-v)*t));}
function bindOut(id,f){const el=$(id),o=$(id+'-o');const u=()=>{o.textContent=f?f(parseFloat(el.value)):short(parseFloat(el.value));};el.addEventListener('input',u);u();}
const wide=w=>w<520?0.85:0.55;


function seg(ctx,F,f,xa,xb,color,lw,N){
  F.clip();ctx.strokeStyle=color;ctx.lineWidth=lw||2.5;ctx.setLineDash([]);ctx.beginPath();
  N=N||600;const span=F.y1-F.y0;let pen=false;
  for(let i=0;i<=N;i++){const x=xa+(xb-xa)*i/N,y=f(x);if(!isFinite(y)||y>F.y1+span*3||y<F.y0-span*3){pen=false;continue;}const px=F.X(x),py=F.Y(y);pen?ctx.lineTo(px,py):ctx.moveTo(px,py);pen=true;}
  ctx.stroke();ctx.restore();
}
function ring(ctx,x,y,color,fill){ctx.beginPath();ctx.arc(x,y,6,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=2.5;ctx.strokeStyle=color;ctx.stroke();}

/* ---------- Navegación entre páginas y avance ---------- */
// Datos del curso: los escribe el motor al generar el sitio
const CURSO={"prefijo":"curso-"};
const PAGES=[];
const ETAPAS=[];
const PREF=CURSO.prefijo;
const store={get(k){try{return localStorage.getItem(k);}catch(e){return null;}},set(k,v){try{localStorage.setItem(k,v);}catch(e){}}};
const holder=document.querySelector('[data-page]');
const page=holder?holder.getAttribute('data-page'):'';
const mods=PAGES.filter(p=>/^\d/.test(p[2])&&!p[4]);
const isDone=id=>store.get(PREF+id)==='1';
function sync(){
  let n=0;
  mods.forEach(([id])=>{const d=isDone(id);if(d)n++;document.querySelectorAll('[data-id="'+id+'"]').forEach(a=>a.classList.toggle('done',d));});
  const p=$('#prog'),b=$('#prog-bar');if(p)p.textContent=n+' de '+mods.length;if(b)b.style.width=(n/mods.length*100)+'%';
  document.querySelectorAll('[data-etapa-cuenta]').forEach(s=>{const k=s.getAttribute('data-etapa-cuenta'),ms=mods.filter(m=>String(m[5])===k);s.textContent=ms.filter(m=>isDone(m[0])).length+'/'+ms.length;});
}
(function(){
  const nav=$('#toc');
  if(nav){
    const item=([id,f,n,t,soon])=>soon?`<li><span class="soon" data-id="${id}" title="En preparación"><span class="n">${n}</span>${t}<span class="ck"></span></span></li>`:`<li><a href="${f}" data-id="${id}"${id===page?' aria-current="page" class="active"':''}><span class="n">${n||'·'}</span>${t}<span class="ck"${n?'':' style="visibility:hidden"'}></span></a></li>`;
    const actual=PAGES.find(p=>p[0]===page),aqui=actual&&actual[2]?actual[2]+' · '+actual[3]:'Inicio';
    const grupos=ETAPAS.map(([k,rot])=>{const ps=PAGES.filter(p=>p[5]===k),hay=ps.some(p=>/^\d/.test(p[2]));
      return `<details class="etapa"${actual&&actual[5]===k?' open':''}><summary><span>${rot}</span>${hay?`<span class="cuenta" data-etapa-cuenta="${k}"></span>`:''}</summary><ol>${ps.map(item).join('')}</ol></details>`;}).join('');
    const escritorio=matchMedia('(min-width:901px)');
    const plegada=store.get(PREF+'ruta')==='0';
    nav.innerHTML=`<details class="ruta"${escritorio.matches&&!plegada?' open':''}><summary><span class="eyebrow">Ruta</span><span class="aqui">${aqui}</span></summary>`+
      `<ol class="ini">${PAGES.filter(p=>p[5]===0).map(item).join('')}</ol>${grupos}`+
      '<div class="prog"><span>Tu avance: <b id="prog"></b></span><div class="bar"><i id="prog-bar"></i></div><span>Se guarda solo en este navegador.</span></div></details>';
    const ruta=nav.querySelector('.ruta');
    const capa=nav.closest('.layout');
    const marcar=()=>{if(capa)capa.classList.toggle('toc-cerrada',escritorio.matches&&!ruta.open);};
    escritorio.addEventListener('change',e=>{ruta.open=e.matches&&store.get(PREF+'ruta')!=='0';marcar();});
    ruta.addEventListener('toggle',()=>{if(escritorio.matches)store.set(PREF+'ruta',ruta.open?'1':'0');marcar();});
    marcar();
  }
  const pg=$('#pager');
  if(pg){
    const open=PAGES.filter(p=>!p[4]),i=open.findIndex(p=>p[0]===page),prev=open[i-1],next=open[i+1];
    const lab=p=>(p[2]?p[2]+' · ':'')+p[3];
    pg.innerHTML=(prev?`<a class="prev" href="${prev[1]}"><small>← Anterior</small>${lab(prev)}</a>`:'')+(next?`<a class="next" href="${next[1]}"><small>Siguiente →</small>${lab(next)}</a>`:'');
  }
  const cb=$('#got');
  if(cb){cb.checked=isDone(page);cb.addEventListener('change',()=>{store.set(PREF+page,cb.checked?'1':'0');sync();});}
  // Portada: un enlace a #parte-N abre su etapa plegada
  const etapaDe=h=>{const t=h&&h.length>1&&document.getElementById(decodeURIComponent(h.slice(1)));return t&&t.matches('details.stage')?t:null;};
  const abrirAncla=()=>{const t=etapaDe(location.hash);if(t){t.open=true;t.scrollIntoView();}};
  document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]'),t=a&&etapaDe(a.getAttribute('href'));if(t)t.open=true;});
  window.addEventListener('hashchange',abrirAncla);abrirAncla();
  // Comandos: una pestaña por sistema operativo (se recuerda) y «Copiar» en cada línea
  const soDetectado=(()=>{const p=((navigator.userAgentData&&navigator.userAgentData.platform)||navigator.platform||navigator.userAgent||'').toLowerCase();return /win/.test(p)?'win':/mac|iphone|ipad/.test(p)?'mac':/linux|android|cros|x11/.test(p)?'linux':'win';})();
  let so=store.get(PREF+'so')||soDetectado;
  const cajas=[...document.querySelectorAll('.cmds')];
  const elegir=caja=>{const tabs=[...caja.querySelectorAll('[role="tab"]')];if(!tabs.length)return;const t=tabs.find(b=>b.dataset.so.split(' ').includes(so))||tabs[0];
    tabs.forEach(b=>{const on=b===t;b.setAttribute('aria-selected',on?'true':'false');b.tabIndex=on?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=!on;});};
  cajas.forEach((caja,k)=>{const tabs=[...caja.querySelectorAll('[role="tab"]')],panels=[...caja.querySelectorAll('[role="tabpanel"]')];
    tabs.forEach((b,i)=>{b.id='so-'+k+'-'+i;panels[i].id='so-'+k+'-'+i+'-p';b.setAttribute('aria-controls',panels[i].id);panels[i].setAttribute('aria-labelledby',b.id);
      b.addEventListener('click',()=>{const lista=b.dataset.so.split(' ');if(!lista.includes(so))so=lista[0];store.set(PREF+'so',so);cajas.forEach(elegir);});
      b.addEventListener('keydown',ev=>{const d=ev.key==='ArrowRight'?1:ev.key==='ArrowLeft'?-1:0;if(!d)return;ev.preventDefault();const n=tabs[(i+d+tabs.length)%tabs.length];n.click();n.focus();});});
    elegir(caja);});
  const aviso=document.createElement('span');aviso.setAttribute('aria-live','polite');aviso.style.cssText='position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)';document.body.appendChild(aviso);
  document.querySelectorAll('.copiar').forEach(b=>{const c=b.parentElement.querySelector('code');if(c)b.setAttribute('aria-label','Copiar: '+c.textContent.slice(0,80));});
  /* Scripts largos: se ven 20 líneas con scroll; «Ver las N líneas» abre el bloque completo y lo vuelve a cerrar */
  document.addEventListener('click',ev=>{const b=ev.target.closest('.ver-todo');if(!b)return;const caja=b.closest('.code-lineas');
    if(!b.dataset.rotulo)b.dataset.rotulo=b.textContent;const abierto=caja.classList.toggle('abierto');
    b.setAttribute('aria-expanded',abierto?'true':'false');b.textContent=abierto?'Ver menos':b.dataset.rotulo;
    if(!abierto)caja.scrollIntoView({block:'nearest'});});
  const copiaVieja=t=>new Promise((ok,mal)=>{const a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:0;opacity:0';document.body.appendChild(a);a.select();let r=false;try{r=document.execCommand('copy');}catch(e){}a.remove();r?ok():mal();});
  const copiarTexto=t=>(navigator.clipboard&&window.isSecureContext)?navigator.clipboard.writeText(t).catch(()=>copiaVieja(t)):copiaVieja(t);
  document.addEventListener('click',ev=>{const b=ev.target.closest('.copiar');if(!b)return;const c=b.parentElement.querySelector('code');if(!c)return;
    copiarTexto(c.textContent).then(()=>{b.textContent='Copiado';b.classList.add('ok');aviso.textContent='Copiado';setTimeout(()=>{b.textContent='Copiar';b.classList.remove('ok');aviso.textContent='';},1500);},
      ()=>{b.textContent='Selecciónalo y copia';const r=document.createRange();r.selectNodeContents(c);const s=getSelection();s.removeAllRanges();s.addRange(r);});});
  sync();
})();

/* Figuras: si la letra más pequeña queda por debajo de 11 px, un botón la abre a pantalla completa con letra legible */
(function(){
  const LEGIBLE=11,COMODA=14;let visor=null,hoja,copia,vb,ancho;
  const letra=svg=>{const v=svg.viewBox.baseVal.width;if(!v)return null;
    let m=Infinity;svg.querySelectorAll('text').forEach(t=>{if(t.textContent.trim())m=Math.min(m,parseFloat(getComputedStyle(t).fontSize));});
    return m<Infinity?{v,m}:null;};
  const medir=()=>document.querySelectorAll('main .fig>.lienzo>svg').forEach(svg=>{
    const w=svg.getBoundingClientRect().width,l=letra(svg);if(!w||!l)return;
    const f=svg.closest('.fig');let b=f.querySelector('.ampliar');
    if(!b){if(l.m*w/l.v>=LEGIBLE)return;b=document.createElement('button');b.type='button';b.className='ampliar';b.textContent='Ampliar la figura';
      f.querySelector('.lienzo').after(b);b.addEventListener('click',()=>abrir(svg));}
    b.hidden=l.m*w/l.v>=LEGIBLE;});
  const poner=w=>{const cx=(hoja.scrollLeft+hoja.clientWidth/2)/hoja.scrollWidth,cy=(hoja.scrollTop+hoja.clientHeight/2)/hoja.scrollHeight;
    ancho=Math.max(200,Math.min(w,vb*4));copia.style.width=ancho+'px';
    hoja.scrollLeft=cx*hoja.scrollWidth-hoja.clientWidth/2;hoja.scrollTop=cy*hoja.scrollHeight-hoja.clientHeight/2;};
  const crear=()=>{visor=document.createElement('dialog');visor.className='visor';visor.setAttribute('aria-label','Figura ampliada');
    visor.innerHTML='<div class="barra"><button type="button" aria-label="Alejar">−</button><button type="button" aria-label="Acercar">+</button><button type="button">Ver entera</button><button type="button" class="cerrar">Cerrar</button></div><div class="fig" tabindex="0" role="group" aria-label="Desliza para recorrer la figura"></div>';
    const [menos,mas,toda,cerrar]=visor.querySelectorAll('button');hoja=visor.querySelector('.fig');
    menos.onclick=()=>poner(ancho/1.3);mas.onclick=()=>poner(ancho*1.3);
    toda.onclick=()=>{const v=copia.viewBox.baseVal;poner(Math.min(hoja.clientWidth-24,(hoja.clientHeight-24)*v.width/v.height));};
    cerrar.onclick=()=>visor.close();visor.addEventListener('close',()=>{hoja.textContent='';document.documentElement.style.overflow='';});
    document.body.appendChild(visor);};
  const abrir=svg=>{if(!visor)crear();const l=letra(svg);vb=l.v;copia=svg.cloneNode(true);hoja.replaceChildren(copia);
    visor.showModal();document.documentElement.style.overflow='hidden';
    poner(Math.max(hoja.clientWidth-24,vb*COMODA/l.m));hoja.scrollLeft=0;hoja.scrollTop=0;};
  if(!window.HTMLDialogElement)return;
  const iniciar=()=>{medir();let t;window.addEventListener('resize',()=>{clearTimeout(t);t=setTimeout(medir,150);});};
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',iniciar);else iniciar();
})();

/* Fórmulas: KaTeX dibuja cada .math (en línea) y .math-display (en bloque). Sin KaTeX queda el TeX legible.
   Un laboratorio que escribe fórmulas nuevas llama a Lab.renderMath(su_contenedor). */
function renderMath(raiz){
  if(!window.katex)return;
  (raiz||document).querySelectorAll('.math,.math-display').forEach(el=>{
    if(el.dataset.tex!==undefined)return;
    const tex=el.textContent;el.dataset.tex=tex;
    const display=el.classList.contains('math-display');
    // El número de una ecuación (	ag{3.1}) va en su propia columna: en el celular no tapa la fórmula
    const m=display&&tex.match(/\\tag\{([^{}]*)\}\s*$/);
    let destino=el;
    if(m){el.textContent='';el.classList.add('con-numero');
      destino=document.createElement('span');destino.className='formula';
      const n=document.createElement('span');n.className='eq-num';n.textContent='('+m[1]+')';
      el.append(destino,n);}
    const cuerpo=m?tex.slice(0,m.index):tex;
    try{pintar(destino,cuerpo,display);}
    catch(err){destino.textContent=tex;return;}
    if(display){destino._tex=cuerpo;if(ajuste)ajuste.observe(destino);}
  });
}
const pintar=(el,tex,display)=>katex.render(tex,el,{displayMode:display,throwOnError:false,output:'htmlAndMathml'});
/* Fórmula en bloque que no cabe (celular): 1) letra hasta un 15 % menor; 2) se parte en los \quad del primer nivel y,
   si hace falta, después de un signo de relación u operación; 3) letra hasta un 30 % menor. Una matriz que aún no quepa se desliza. */
const partes=tex=>{let n=0,izq=0,sal='';const R=/\\begin\b|\\end\b|\\left\b|\\right\b|\\q?quad\b|\\[^a-zA-Z]|\\[a-zA-Z]+|[{}]|[^\\{}]+/g;
  for(const [s] of tex.matchAll(R)){
    if(s==='{'||s==='\\begin')n++;else if(s==='}'||s==='\\end')n--;else if(s==='\\left')izq++;else if(s==='\\right')izq--;
    sal+=(s==='\\quad'||s==='\\qquad')&&!n&&!izq?'\\\\ ':s==='\\ '&&!n&&!izq?'\\ \\allowbreak ':s;}
  return sal.replace(/(\\\\\s*){2,}/g,'\\\\ ').replace(/^\s*\\\\\s*|\s*\\\\\s*$/g,'');};
/* Un bloque alineado (aligned) completo pasa a líneas sueltas: cada fila, y cada par de columnas, en su línea */
const filas=tex=>{const m=tex.match(/^\s*\\begin\{(aligned|gathered|split)\}([\s\S]*)\\end\{\1\}\s*([.,;]?)\s*$/);if(!m||/\\(begin|end)\{\1\}/.test(m[2]))return null;
  let n=0,col=0,sal='';
  for(const [s] of m[2].matchAll(/\\begin\b|\\end\b|\\\\(?:\[[^\]]*\])?|\\[^a-zA-Z]|\\[a-zA-Z]+|[{}&]|[^\\{}&]+/g)){
    if(s==='{'||s==='\\begin')n++;else if(s==='}'||s==='\\end')n--;
    if(!n&&s.startsWith('\\\\')){sal+='\\\\ ';col=0;}
    else if(!n&&s==='&'){col++;sal+=col%2?' ':'\\\\ ';}
    else sal+=s;}
  return partes(sal.replace(/\\\\\s*(?=\\\\)/g,'')+m[3]);};
const cabe=el=>el.scrollWidth<=el.clientWidth+1;
const encoger=(el,min)=>{const k=Math.floor(100*(el.clientWidth-3)/el.scrollWidth)/100;if(k<min&&min>.7)return false;el.style.fontSize=Math.max(k,min)+'em';return k>=min;};
function ajustar(el){
  const w=el.clientWidth;if(!w||el._ancho===w)return;el._ancho=w;
  el.style.fontSize='';
  if(el.classList.contains('partida')){el.classList.remove('partida');pintar(el,el._tex,true);}
  const f=filas(el._tex);
  if(cabe(el)||encoger(el,f?.7:.85)&&cabe(el))return;
  el.style.fontSize='';el.classList.add('partida');
  const t=f||partes(el._tex);if(t!==el._tex)pintar(el,t,true);
  if(!cabe(el))encoger(el,.7);
}
const ajuste=window.ResizeObserver?new ResizeObserver(es=>requestAnimationFrame(()=>es.forEach(e=>ajustar(e.target)))):null;
/* Las fuentes de KaTeX llegan después y cambian los anchos: se mide otra vez */
if(ajuste&&document.fonts){let t;document.fonts.addEventListener('loadingdone',()=>{clearTimeout(t);t=setTimeout(()=>document.querySelectorAll('.math-display[data-tex]').forEach(d=>{const el=d.querySelector(':scope>.formula')||d;el._ancho=0;if(el._tex)ajustar(el);}),60);});}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>renderMath());else renderMath();

window.Lab={$,tok,fmt,short,num,canvasWidget,frame,curve,seg,ring,dot,arrow,label,hexRgb,lerp,bindOut,wide,renderMath};
})();

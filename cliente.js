const $=id=>document.getElementById(id),messages=$('messages'),input=$('message-input'),form=$('chat-form'),send=$('send-button'),reset=$('history-new'),theme=$('theme');
const welcome=$('welcome').cloneNode(true);let active='ventas',busy=false;
function uid(){return crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,c=>{const n=crypto.getRandomValues(new Uint8Array(1))[0]%16;return (c==='x'?n:(n&3)|8).toString(16);});}
let state={threads:{ventas:[],almacen:[]},selected:{ventas:null,almacen:null}};
function persist(){} // Supabase es la fuente del historial.
let historyLoaded=false;
let historyLoading=false;
function current(){return state.threads[active].find(t=>t.id===state.selected[active]);}
function fresh(){const t={id:uid(),title:'Nueva conversación',messages:[],started:false,updated:Date.now()};state.threads[active].unshift(t);state.selected[active]=t.id;trim();return t;}
function trim(){}
function renderHistory(){
 const list=$('history-list');list.replaceChildren();$('history-agent').textContent=profiles[active].title;
 const items=state.threads[active].filter(t=>t.messages.length).sort((a,b)=>b.updated-a.updated);let group='';
 if(!items.length){const p=document.createElement('p');p.className='history-empty';p.textContent='Tus chats aparecerán aquí.';list.append(p);}
 for(const t of items){const d=new Date(t.updated), today=new Date(), yesterday=new Date();yesterday.setDate(today.getDate()-1);const label=d.toDateString()===today.toDateString()?'Hoy':d.toDateString()===yesterday.toDateString()?'Ayer':d.toLocaleDateString('es-PE',{month:'long',year:'numeric'});if(label!==group){group=label;const heading=document.createElement('div');heading.className='history-group';heading.textContent=label;list.append(heading);}
 const wrap=document.createElement('div');wrap.className='history-row';wrap.classList.toggle('selected',t.id===state.selected[active]);
 const b=document.createElement('button');b.className='history-item';b.disabled=busy;b.setAttribute('aria-current',String(t.id===state.selected[active]));const title=document.createElement('strong');title.textContent=t.title;const date=document.createElement('small');date.textContent=d.toLocaleString('es-PE',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});b.append(title,date);b.onclick=()=>{if(!busy){stopSpeech();state.selected[active]=t.id;persist();render();}};
 const edit=document.createElement('button');edit.className='history-action';edit.textContent='✎';edit.title='Renombrar';edit.setAttribute('aria-label','Renombrar conversación');edit.disabled=busy;edit.onclick=async()=>{if(busy)return;const name=prompt('Nombre de la conversación',t.title);if(name?.trim()){const title=name.trim().slice(0,80);if(!await historyAction('edit',t,{title}))return;t.title=title;persist();renderHistory();}};
 const del=document.createElement('button');del.className='history-action';del.textContent='×';del.title='Eliminar conversación';del.setAttribute('aria-label','Eliminar conversación');del.disabled=busy;del.onclick=async()=>{if(busy||!confirm('¿Eliminar este chat del historial de la aplicación?'))return;if(!await historyAction('delete',t))return;stopSpeech();state.threads[active]=state.threads[active].filter(x=>x.id!==t.id);if(state.selected[active]===t.id)state.selected[active]=null;persist();render();};wrap.append(b,edit,del);list.append(wrap);}
}

const profiles={ventas:{title:'Ventas y atención al cliente',edition:"D’LU STORE / 01",heading:'Tecnología.',second:'Sin complicaciones',desc:'Encuentra el equipo adecuado y resuelve tus dudas antes de comprar.',note:'Tu asistente de ventas',placeholder:'¿Qué tecnología estás buscando?',tiles:[['Cámaras y seguridad','Encuentra la opción adecuada','¿Qué cámaras de seguridad me recomiendas?','camera'],['Equipos y accesorios','Compara opciones para tu equipo','¿Qué accesorios tecnológicos comercializan?','box'],['Compras y envíos','Resuelve tus dudas comerciales','¿Cuáles son los métodos de pago y envío?','truck']]},almacen:{title:'Almacén e inventario',edition:"D’LU STORE / 02",heading:'Cada producto.',second:'Bajo control',desc:'Consulta procedimientos, identifica existencias y organiza las necesidades de reposición.',note:'Tu asistente de inventario',placeholder:'Consulta sobre almacén e inventario…',tiles:[['Identificación SKU','Organiza y reconoce productos','¿Qué es un código SKU?','box'],['Control de stock','Conoce los niveles de existencias','¿Cómo se clasifica el stock bajo?','chart'],['Reposición','Procedimientos de abastecimiento','¿Cómo se realiza la reposición de productos?','truck']]}};
const icons={camera:'<rect x="3" y="6" width="18" height="13" rx="3"/><circle cx="12" cy="12.5" r="3.5"/>',box:'<path d="m3 7 9-4 9 4v14H3V7Zm0 0 9 5 9-5M12 12v9"/>',truck:'<path d="M3 5h12v13H3V5Zm12 5h4l3 4v4h-7"/><circle cx="7" cy="19" r="2"/><circle cx="18" cy="19" r="2"/>',chart:'<path d="M4 3v17h17M8 16v-4m5 4V7m5 9v-7"/>'};
function resize(){input.style.height='auto';input.style.height=Math.min(input.scrollHeight,140)+'px';$('count').textContent=`${input.value.length}/3000`;}
function scroll(){messages.scrollTop=messages.scrollHeight;}
function render(){const p=profiles[active];document.body.dataset.agent=active;$('header-avatar').replaceChildren(makeRobot());$('agent-title').textContent=p.title;input.placeholder=p.placeholder;document.querySelectorAll('.agent-choice').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.agent===active)));messages.replaceChildren();if(current()?.messages.length){current().messages.forEach(m=>add(m.text,m.role));}else{const w=welcome.cloneNode(true);w.querySelector('.edition').textContent=p.edition;const dot=document.createElement('span');dot.className='accent';dot.textContent='.';w.querySelector('h1').replaceChildren(document.createTextNode(p.heading),document.createElement('br'),document.createTextNode(p.second),dot);w.querySelector('p').textContent=p.desc;w.querySelector('.hero-note').textContent=p.note;for(const [title,sub,prompt,icon] of p.tiles){const b=document.createElement('button');b.className='tile suggestion';b.dataset.prompt=prompt;const top=document.createElement('span');top.className='tile-top';top.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true">${icons[icon]}</svg><span>↗</span>`;const strong=document.createElement('strong');strong.textContent=title;const small=document.createElement('small');small.textContent=sub;b.append(top,strong,small);w.querySelector('.cards').append(b);}messages.append(w);}input.value='';resize();renderHistory();scroll();}
function lock(v){busy=v;send.disabled=v;reset.disabled=v;document.querySelectorAll('.agent-choice,.suggestion,.history-item,.history-action,#history-new').forEach(b=>b.disabled=v);}
function makeRobot(){const avatar=document.createElement('div');avatar.className='avatar robot-avatar';avatar.setAttribute('aria-hidden','true');avatar.innerHTML='<svg viewBox="0 0 64 64"><g class="robot-head"><path d="M32 13V6" stroke="currentColor" stroke-width="2.5"/><circle cx="32" cy="5" r="3.4" fill="currentColor" stroke="none"/><rect x="8" y="13" width="48" height="42" rx="14" fill="currentColor" fill-opacity=".28" stroke="currentColor" stroke-opacity=".65"/><rect x="13" y="19" width="38" height="29" rx="10" fill="#161b1c" stroke="#ffffff66"/><g class="robot-eyes" stroke="#fff" stroke-width="3.5"><path d="M20 30h6M38 30h6"/></g><path class="robot-smile" d="M28 39q4 4 8 0" stroke="#fff" stroke-width="1.8"/><ellipse class="robot-mouth" cx="32" cy="40" rx="4" ry="2.5" fill="#fff" stroke="none"/></g></svg>';return avatar;}
let speechButton=null,speechAvatar=null;
function stopSpeech(){if('speechSynthesis' in window)window.speechSynthesis.cancel();speechButton?.classList.remove('playing');if(speechButton)speechButton.textContent='▷ Escuchar';speechAvatar?.classList.remove('speaking');speechButton=null;speechAvatar=null;}
function listen(text,button,avatar){if(speechButton===button){stopSpeech();return;}stopSpeech();if(!('speechSynthesis' in window)){button.textContent='Audio no disponible';return;}const u=new SpeechSynthesisUtterance(text.replace(/[*#`|]/g,''));u.lang='es-PE';const voices=speechSynthesis.getVoices();const voice=voices.find(v=>v.lang==='es-PE')||voices.find(v=>v.lang.startsWith('es'));if(voice)u.voice=voice;u.rate=1; speechButton=button;speechAvatar=avatar;button.textContent='■ Detener';button.classList.add('playing');avatar.classList.add('speaking');u.onend=u.onerror=()=>{if(speechButton===button)stopSpeech();};speechSynthesis.speak(u);}
// Renderizado seguro: solo nodos de texto, nunca HTML recibido del modelo.

// ==========================================
// RENDERIZADO SEGURO DE IMAGENES Y TEXTO
// ==========================================

const IMAGE_HOST = 'qvfprngvzbbxmlvuorxe.supabase.co';

const IMAGE_PATH =
    '/storage/v1/object/public/catalog-images/products/';


// Validar que la imagen pertenezca al catalogo autorizado.

function isProductImage(value) {
    try {
        const url = new URL(value);

        return (
            url.protocol === 'https:' &&
            url.host === IMAGE_HOST &&
            url.username === '' &&
            url.password === '' &&
            url.pathname.startsWith(IMAGE_PATH) &&
            /\.(png|jpe?g|webp|gif|avif)$/i.test(url.pathname)
        );

    } catch {
        return false;
    }
}


// Crear una imagen de producto dentro del chat.

function createProductImage(url) {

    const container = document.createElement('span');

    container.className = 'product-image-card';

    const link = document.createElement('a');

    link.className = 'product-image-link';
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.title = 'Ampliar imagen del producto';

    const img = document.createElement('img');

    img.className = 'product-image';
    img.alt = 'Imagen del producto';
    img.loading = 'lazy';
    img.decoding = 'async';
    img.referrerPolicy = 'no-referrer';

    const caption = document.createElement('span');

    caption.className = 'product-image-caption';
    caption.textContent = '↗ Ver imagen completa';

    // Ocultar la tarjeta si la imagen no se puede cargar.

    img.addEventListener('error', () => {
        container.remove();
    }, { once: true });

    link.append(img, caption);
    container.append(link);

    img.src = url;

    return container;
}


// Detectar enlaces de imagen dentro del texto.

function appendTextWithImages(node, text) {

    const re = /!\[([^\]\n]*)\]\((https:\/\/[^\s)]+)\)|\[([^\]\n]*)\]\((https:\/\/[^\s)]+)\)|(https:\/\/[^\s<>"'`*]+)/g;

    let last = 0;

    for (const match of text.matchAll(re)) {

        node.append(
            document.createTextNode(
                text.slice(last, match.index)
            )
        );

        const originalUrl =
            match[2] || match[4] || match[5];

        const url = originalUrl.replace(/[.,;:!?)]+$/, '');

        if (isProductImage(url)) {

            node.append(createProductImage(url));

            if (match[5] && originalUrl.length > url.length) {
                node.append(
                    document.createTextNode(
                        originalUrl.slice(url.length)
                    )
                );
            }

        } else {

            // Los enlaces no autorizados permanecen como texto.

            node.append(
                document.createTextNode(match[0])
            );
        }

        last = match.index + match[0].length;
    }

    node.append(
        document.createTextNode(text.slice(last))
    );
}


// Renderizar Markdown sin ejecutar HTML del modelo.

function inline(node, text) {

    const re = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;

    let last = 0;

    for (const m of text.matchAll(re)) {

        appendTextWithImages(
            node,
            text.slice(last, m.index)
        );

        const tag = m[0].startsWith('**')
            ? 'strong'
            : m[0].startsWith('`')
                ? 'code'
                : 'em';

        const el = document.createElement(tag);

        const n = tag === 'strong' ? 2 : 1;

        const value = m[0].slice(n, -n);

        if (tag === 'code') {

            el.textContent = value;

        } else {

            appendTextWithImages(el, value);
        }

        node.append(el);

        last = m.index + m[0].length;
    }

    appendTextWithImages(
        node,
        text.slice(last)
    );
}

function markdown(node,text){node.replaceChildren();const lines=text.split(/\r?\n/);let i=0;const cells=l=>l.trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim());while(i<lines.length){const l=lines[i];if(!l.trim()){i++;continue;}if(l.includes('|')&&i+1<lines.length&&/^\s*\|?\s*:?-{3,}/.test(lines[i+1])&&cells(lines[i+1]).every(x=>/^:?-{3,}:?$/.test(x))){const wrap=document.createElement('div');wrap.className='table-wrap';const table=document.createElement('table');const head=document.createElement('thead');const r=document.createElement('tr');for(const c of cells(l)){const el=document.createElement('th');inline(el,c);r.append(el);}head.append(r);table.append(head);i+=2;const body=document.createElement('tbody');while(i<lines.length&&lines[i].includes('|')&&lines[i].trim()){const tr=document.createElement('tr');for(const c of cells(lines[i++])){const el=document.createElement('td');inline(el,c);tr.append(el);}body.append(tr);}table.append(body);wrap.append(table);node.append(wrap);continue;}const list=/^\s*(?:[-*] |\d+\. )/.exec(l);if(list){const ordered=/\d/.test(list[0]);const ul=document.createElement(ordered?'ol':'ul');const pat=ordered?/^\s*\d+\. /:/^\s*[-*] /;while(i<lines.length&&pat.test(lines[i])){const li=document.createElement('li');inline(li,lines[i++].replace(pat,''));ul.append(li);}node.append(ul);continue;}if(l.startsWith('```')){const pre=document.createElement('pre');let code=[];i++;while(i<lines.length&&!lines[i].startsWith('```'))code.push(lines[i++]);if(i<lines.length)i++;pre.textContent=code.join('\n');node.append(pre);continue;}const heading=/^(#{1,6})\s+/.exec(l);const el=document.createElement(heading?'h3':'p');inline(el,heading?l.slice(heading[0].length):l);node.append(el);i++;}}
function add(text,role,loading=false,speaking=false){const row=document.createElement('article');row.className='message '+role;const avatar=role==='user'?document.createElement('div'):makeRobot();if(role==='user'){avatar.className='avatar';avatar.textContent='TÚ';}if(loading)avatar.classList.add('thinking');const content=document.createElement('div');content.className='content';if(role==='assistant'){const label=document.createElement('div');label.className='assistant-name';label.textContent=active==='ventas'?'Asistente de ventas':'Asistente de inventario';content.append(label);}const bubble=document.createElement('div');bubble.className='bubble';if(loading){bubble.setAttribute('aria-label','Preparando respuesta');const dots=document.createElement('span');dots.className='dots';for(let i=0;i<3;i++)dots.append(document.createElement('i'));bubble.append(dots);}else if(role==='assistant'&&!speaking){markdown(bubble,text);}else if(!speaking){bubble.textContent=text;}content.append(bubble);if(role==='assistant'&&!loading){const actions=document.createElement('div');actions.className='message-actions';const copy=document.createElement('button');copy.className='copy';copy.textContent='⧉ Copiar';copy.onclick=async()=>{try{await navigator.clipboard.writeText(text);copy.textContent='✓ Copiado';}catch{copy.textContent='No se pudo copiar';}};const audio=document.createElement('button');audio.className='copy';audio.textContent='▷ Escuchar';audio.onclick=()=>listen(text,audio,avatar);audio.disabled=!('speechSynthesis' in window);actions.append(copy,audio);content.append(actions);}row.append(avatar,content);messages.append(row);if(speaking){if(matchMedia('(prefers-reduced-motion: reduce)').matches){markdown(bubble,text);}else{avatar.classList.add('speaking');let n=0;const step=Math.max(3,Math.ceil(text.length/90));const timer=setInterval(()=>{if(!row.isConnected){clearInterval(timer);return;}n+=step;bubble.textContent=text.slice(0,n);scroll();if(n>=text.length){clearInterval(timer);markdown(bubble,text);if(speechAvatar!==avatar)avatar.classList.remove('speaking');scroll();}},22);}}scroll();return row;}
async function ask(text){text=text.trim();if(!text||busy||text.length>3000)return;const t=current()||fresh();const resume=t.started;lock(true);$('welcome')?.remove();add(text,'user');t.messages.push({text,role:'user'});if(t.title==='Nueva conversación')t.title=text.slice(0,55);t.updated=Date.now();persist();renderHistory();input.value='';resize();const pending=add('','assistant',true);try{const res=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({agent:active,message:text,thread_id:t.id,resume})});const data=await res.json();if(!res.ok)throw Error(data.error||'Error de conexión');pending.remove();const reply=data.response||'No se recibió una respuesta.';t.started=true;add(reply,'assistant',false,true);t.messages.push({text:reply,role:'assistant'});}catch(e){pending.remove();t.messages.pop();add('No pude completar la consulta. '+e.message,'assistant');}finally{t.updated=Date.now();persist();lock(false);renderHistory();input.focus();if(t.started&&!historyLoaded)loadHistory();}}
document.querySelectorAll('.agent-choice').forEach(b=>b.onclick=()=>{if(!busy&&active!==b.dataset.agent){stopSpeech();active=b.dataset.agent;render();}});input.addEventListener('input',resize);form.addEventListener('submit',e=>{e.preventDefault();ask(input.value);});input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(input.value);}});document.addEventListener('click',e=>{const b=e.target.closest('.suggestion');if(b)ask(b.dataset.prompt);});function newChat(){if(busy)return;if(current()&&!current().messages.length)return;stopSpeech();fresh();persist();render();input.focus();}reset.onclick=newChat;$('history-toggle').onclick=()=>{const body=$('history-body');body.hidden=!body.hidden;$('history-toggle').setAttribute('aria-expanded',String(!body.hidden));};
function setTheme(dark){document.body.classList.toggle('dark',dark);theme.textContent=dark?'☀':'☾';theme.setAttribute('aria-pressed',String(dark));try{localStorage.setItem('dlu-assist-theme',dark?'dark':'light');}catch{}}try{setTheme(localStorage.getItem('dlu-assist-theme')==='dark');}catch{setTheme(false);}theme.onclick=()=>setTheme(!document.body.classList.contains('dark'));render();

async function historyAction(action,t,extra={}){if(busy)return false;lock(true);try{const r=await fetch('/api/history/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({agent:active,thread_id:t.id,...extra})});if(!r.ok)throw Error();return true;}catch{alert('No se pudo actualizar el historial en Supabase.');return false;}finally{lock(false);}}
async function loadHistory(){
 if(historyLoading)return;
 historyLoading=true; lock(true);
 const controller=new AbortController();
 const timeout=setTimeout(()=>controller.abort(),20000);
 try{
   const r=await fetch('/api/history',{cache:'no-store',signal:controller.signal});
   if(!r.ok)throw Error('HTTP '+r.status);
   const remote=await r.json();
   if(!Array.isArray(remote.ventas)||!Array.isArray(remote.almacen))throw Error('Historial inválido');
   for(const a of ['ventas','almacen']){
     const previous=state.selected[a];
     state.threads[a]=remote[a];
     state.selected[a]=remote[a].some(t=>t.id===previous)?previous:(remote[a][0]?.id||null);
   }
   historyLoaded=true;render();
   $('history-note').textContent='Historial guardado en Supabase.';
 }catch(e){
   historyLoaded=false;
   console.error('No se pudo cargar el historial:',e);
   const note=$('history-note');note.textContent='No se pudo cargar el historial. ';
   const retry=document.createElement('button');retry.type='button';retry.className='history-action';retry.textContent='Reintentar';retry.onclick=()=>{if(!busy)loadHistory();};note.append(retry);
 }finally{
   clearTimeout(timeout);historyLoading=false;lock(false);
 }
}
loadHistory();

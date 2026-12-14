/* Parte comum das páginas Integração e Comparação com referências (12/12/2026). GIF, números e cores iguais aos do Mockup. */
"use strict";
// idioma: L3(pt,en,es) escolhe a frase inteira; TR(s) traduz um nome ou rótulo pelo dicionário (ver i18n.js). Em português, os dois devolvem o texto original.
const $=i=>document.getElementById(i),COR='#D9D9D4 #FFF5B8 #F3DF7E #D6D27A #B2C47F #98B98D #7FA99B #5F9590 #40807F #2C6A70 #2C5A63 #2F444A #3B332E'.split(' '),LIM=['0','0,25','0,5','0,75','1','2','5','10','25','50','100','150','>150'],FALTA='#D6408F';
const ANOS=[...Array(13)].map((_,i)=>2013+i),REC={BR:'Brasil',b1:'Amazônia',b2:'Caatinga',b3:'Cerrado',b4:'Mata Atlântica',b5:'Pampa',b6:'Pantanal',bap:'Bacia do Alto Paraguai (BAP)',aml:'Amazônia Legal',mat:'MATOPIBA',ama:'AMACRO',lma:'Lei da Mata Atlântica',sem:'Semiárido'},BIOS=['b1','b3','b2','b4','b5','b6'];
const UFN={AC:['Acre','o'],AL:['Alagoas',''],AM:['Amazonas','o'],AP:['Amapá','o'],BA:['Bahia','a'],CE:['Ceará','o'],DF:['Distrito Federal','o'],ES:['Espírito Santo','o'],GO:['Goiás',''],MA:['Maranhão','o'],MG:['Minas Gerais',''],MS:['Mato Grosso do Sul',''],MT:['Mato Grosso',''],PA:['Pará','o'],PB:['Paraíba','a'],PE:['Pernambuco',''],PI:['Piauí','o'],PR:['Paraná','o'],RJ:['Rio de Janeiro','o'],RN:['Rio Grande do Norte','o'],RO:['Rondônia',''],RR:['Roraima',''],RS:['Rio Grande do Sul','o'],SC:['Santa Catarina',''],SE:['Sergipe',''],SP:['São Paulo',''],TO:['Tocantins','o']};
for(const u in UFN)REC['uf-'+u]=UFN[u][0];
// RPT: nomes em português, como estão nas tabelas de dados; REC: nomes no idioma da tela
const RPT={...REC};if(LNG!='pt')for(const r in REC)if(r[2]!='-')REC[r]=TR(REC[r]);
// nome com artigo em inglês e espanhol, para o meio da frase; DE('el Cerrado') = 'del Cerrado'
const BK={'Amazônia':'b1','Caatinga':'b2','Cerrado':'b3','Mata Atlântica':'b4','Pampa':'b5','Pantanal':'b6'},NR=r=>({en:{b1:'the Amazon',b2:'the Caatinga',b3:'the Cerrado',b4:'the Atlantic Forest',b5:'the Pampa',b6:'the Pantanal',bap:'the Upper Paraguay Basin (BAP)',aml:'the Legal Amazon',lma:'the Atlantic Forest Law area',sem:'the Semi-arid region','uf-DF':'the Distrito Federal'},es:{b1:'la Amazonía',b2:'la Caatinga',b3:'el Cerrado',b4:'la Mata Atlántica',b5:'el Pampa',b6:'el Pantanal',bap:'la Cuenca del Alto Paraguay (BAP)',aml:'la Amazonía Legal',lma:'el área de la Ley de la Mata Atlántica',sem:'el Semiárido','uf-DF':'el Distrito Federal'}})[LNG]?.[r]||REC[r],DE=s=>/^el /.test(s)?'del '+s.slice(3):'de '+s;
// territórios especiais: nome com artigo, origem do limite e estados que fazem parte
const TER={bap:['a Bacia do Alto Paraguai (BAP)','','MS MT GO'],aml:['a Amazônia Legal','IBGE, 2022','AC AM AP MA MT PA RO RR TO'],mat:['o MATOPIBA','Embrapa, 2015','BA MA PI TO'],ama:['a AMACRO','Sudam, 2021','AC AM RO'],lma:['a área da Lei da Mata Atlântica','SOS Mata Atlântica, 2016, escala 1:1.000.000','AL BA CE ES GO MG MS PB PE PI PR RJ RN RS SC SE SP'],sem:['o Semiárido','IBGE, 2022','AL BA CE ES MA MG PB PE PI RN SE']};
const opG=(t,L)=>`<optgroup label="${TR(t)}">${L.join('')}</optgroup>`,opRec=()=>op('BR','Brasil')+opG('Biomas',BIOS.map(b=>op(b,REC[b])))+opG('Territórios especiais',Object.keys(TER).map(t=>op(t,REC[t])))+opG('Estados',Object.keys(UFN).sort((a,b)=>UFN[a][0].localeCompare(UFN[b][0],'pt')).map(u=>op('uf-'+u,UFN[u][0])));
// aviso dos territórios especiais, no começo da página
function nota(r){let e=$('nt');if(!e){e=document.createElement('p');e.id='nt';e.className='mut';e.style.marginBottom='14px';document.querySelector('#pn main').prepend(e)}const t=TER[r];e.hidden=!t;const N=t?NR(r):' ',C=N[0].toUpperCase()+N.slice(1);e.textContent=t?L3(`${t[0][0].toUpperCase()+t[0].slice(1)} se sobrepõe a biomas, a estados e a outros territórios especiais. Por isso, não some esses recortes.`,`${C} overlaps biomes, states and other special territories, so do not add these areas together.`,`${C} se superpone a biomas, a estados y a otros territorios especiales. Por eso, no sume estos recortes.`)+(t[1]?` ${L3('Limite','Boundary','Límite')}: ${TR(t[1])}.`:''):''}
const GRU={f:'Florestas e savanas',h:'Campos e outras herbáceas',p:'Pastagem e mosaico de usos',a:'Agricultura e silvicultura',s:'Sem vegetação e água'};for(const g in GRU)GRU[g]=TR(GRU[g]);
const MIU=L3('milhões de t C','million t C','millones de t C'),MHA=L3(' mil ha',' thousand ha',' mil ha');
const n=(v,c=2)=>v.toLocaleString('pt-BR',{minimumFractionDigits:c,maximumFractionDigits:c});
const mC=v=>{const a=Math.abs(v);return a>=1e8?n(v/1e9,a>=1e9?2:3)+'\u00a0Gt\u00a0C':a>=1e6?n(v/1e6,1)+L3(' milhões de t\u00a0C',' million t\u00a0C',' millones de t\u00a0C'):n(v,0)+' t\u00a0C'};
const mA=v=>v>=1e5?n(v/1e6,v>=1e7?1:2)+' Mha':n(v,0)+' ha',op=(v,t,d)=>`<option value="${v}"${d?' disabled':''}>${t}</option>`;
const pct=v=>n(v,v&&v<.095?3:v<.995?2:1)+'%';
const escuro=()=>document.documentElement.dataset.theme=='dark';
const TEMA=d=>d?{i:'#eaf1ee',m:'#a9bab5',l:'#3a4a47',f:'#1a2625'}:{i:'#1f2d2c',m:'#566563',l:'#cfdad5',f:'#fff'};
const ft=(x,p,s)=>x.font=`${p} ${s}px Montserrat,Arial,sans-serif`;
const passo=v=>{const p=10**Math.floor(Math.log10(v)),q=v/p;return(q<=1?1:q<=2?2:q<=2.5?2.5:q<=5?5:10)*p};
function quebra(x,t,w){const o=[];let a='';for(const p of t.split(' ')){const q=a?a+' '+p:p;if(x.measureText(q).width>w&&a){o.push(a);a=p}else a=q}o.push(a);return o}
const blob=(c,t='image/png')=>new Promise(r=>c.toBlob(r,t));
// nome do arquivo no idioma da tela; p = nome próprio (município), que não se traduz
const slug=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^\w]+/g,'_').toLowerCase(),arq=(t,e,p='')=>MBI18N.arq(slug('carbono_'+t))+slug(p)+'.'+e;
let tmsg;function aviso(t){$('msg').textContent=t;clearTimeout(tmsg);tmsg=setTimeout(()=>$('msg').textContent='',5000)}
function salva(nome,data){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data]));a.download=nome;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),9e3);aviso(L3('Arquivo pronto: ','File ready: ','Archivo listo: ')+nome)}
// CSV no idioma da tela: em inglês, vírgula entre colunas e ponto decimal; cabeçalho e nomes traduzidos, menos o de município
const csvEN=r=>r.map(v=>v==null?'':typeof v=='number'?String(v):/[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v).join(',');
const csv=(cab,L)=>{if(LNG=='pt')return csvPT(cab,L);const P=cab.map(c=>c=='municipio'),C=cab.map(MBI18N.col),Q=L.map(r=>r.map((v,i)=>typeof v=='string'&&!P[i]?TR(v):v));return LNG=='en'?'\ufeff'+[C,...Q].map(csvEN).join('\r\n')+'\r\n':csvPT(C,Q)};
const csvPT=(cab,L)=>'\ufeff'+[cab,...L].map(r=>r.map(v=>v==null?'':typeof v=='number'?String(v).replace('.',','):/[";\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v).join(';')).join('\r\n')+'\r\n';
const hit={};function tela(c,H,d){const W=c.clientWidth,r=devicePixelRatio||1;c.width=W*r;c.height=H*r;c.style.height=H+'px';const x=c.getContext('2d');x.scale(r,r);hit[c.id]=d(x,W)||[]}
function dica(c){const mv=e=>{const b=c.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,h=(hit[c.id]||[]).find(h=>x>=h.x0&&x<=h.x1&&y>=h.y0&&y<=h.y1),t=$('tip');t.textContent=h?h.t:'';if(h){t.style.left=Math.min(e.clientX+12,innerWidth-t.offsetWidth-8)+'px';t.style.top=e.clientY-44+'px'}};c.onpointermove=c.onpointerdown=mv;c.onpointerleave=()=>$('tip').textContent=''}
// figura para baixar: título, ano grande à direita, desenho e fonte
function moldura(W,H,t,s,d,e,ano,fonte){t=TR(t);s=TR(s);fonte=TR(fonte);const c=document.createElement('canvas'),x=c.getContext('2d'),T=TEMA(0);ft(x,700,26);const L=quebra(x,t,W-64-(ano?120:0)),y0=40+L.length*32+30;c.width=W*e;c.height=(y0+H+88)*e;x.scale(e,e);x.fillStyle='#fff';x.fillRect(0,0,W,y0+H+88);x.fillStyle=T.i;ft(x,700,26);L.forEach((l,i)=>x.fillText(l,32,48+i*32));if(ano){x.textAlign='right';ft(x,700,36);x.fillText(ano,W-32,54);x.textAlign='left'}ft(x,400,15);x.fillStyle=T.m;x.fillText(s,32,y0-18);ft(x,400,12);x.fillText(fonte,32,y0+H+30);window.MBLOGO&&MBLOGO(x,W-162,y0+H+38,130);x.save();x.translate(32,y0);d(x,W-64,T);x.restore();return c}
// ---------- mapas: cada imagem é uma tira de anos; a cor do pixel é a faixa da legenda
const CHAVE=new Map([...COR,'#2A2119',FALTA].map((c,i)=>[parseInt(c.slice(1),16),i+1])),tiras={};
const tira=u=>tiras[u]||(tiras[u]=new Promise((o,e)=>{const i=new Image;i.onload=()=>o(i);i.onerror=()=>{delete tiras[u];e(Error(u))};i.src=u}));
// índice por pixel: 0 vazio, 1–13 faixas, 14 contorno, 15 sem valor
async function quadro(u,k,[w,h]){const im=await tira(u),c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,k*h,w,h,0,0,w,h);const d=x.getImageData(0,0,w,h).data,o=new Uint8Array(w*h);for(let i=0;i<o.length;i++)if(d[i*4+3]>127)o[i]=CHAVE.get(d[i*4]<<16|d[i*4+1]<<8|d[i*4+2])||0;return o}
// um grupo de cobertura (1 florestas, 2 herbáceas, 3 pastagem e mosaico, 4 agricultura e silvicultura): onde ele predomina, a média só do carbono dele.
// painel/tema guarda grupo*16+faixa; de painel/mapas vem só o contorno
async function quadroGrupo(r,k,g){const im=await tira(`../painel/mapas/${r}.webp`),co=await tira(`../painel/tema/${r}.webp`),w=im.width,h=im.height/13,le=i=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(i,0,k*h,w,h,0,0,w,h);return x.getImageData(0,0,w,h).data},d=le(im),b=le(co),o=new Uint8Array(w*h);for(let i=0;i<o.length;i++)if(d[i*4+3]>127){const c=CHAVE.get(d[i*4]<<16|d[i*4+1]<<8|d[i*4+2]);o[i]=!c||c>13?14:b[i*4]>>4==g?b[i*4]&15:0}return o}
// código cru de painel/tema (grupo*16+faixa) ou painel/classe (classe da Coleção 11) num ano, no tamanho pedido; dy = linhas que faltam em cima nessas imagens
async function codigos(pasta,r,k,[w,h]){const im=await tira(`../painel/${pasta}/${r}.webp`),W=im.width,H=im.height/13,dy={b4:3,'uf-RN':2}[r]*(H!=h)||0,c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,k*H,W,H,0,dy,W,H);const d=x.getImageData(0,0,w,h).data,o=new Uint8Array(w*h);for(let i=0;i<o.length;i++)o[i]=d[i*4];return o}
function pinta(q,[w,h],cor){const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),m=x.createImageData(w,h),cs={};for(let i=0;i<w*h;i++){const s=cor(i);if(!s)continue;const r=cs[s]||(cs[s]=[1,3,5].map(j=>parseInt(s.slice(j,j+2),16)));m.data.set([...r,255],i*4)}x.putImageData(m,0,0);return c}
const normal=q=>i=>q[i]?[...COR,'#2A2119',FALTA][q[i]-1]:'';
function poe(c,m){c.width=m.width;c.height=m.height;c.getContext('2d').drawImage(m,0,0)}
const legHtml=()=>COR.map((c,i)=>`<span><i style="background:${c}"></i>${LIM[i]}</span>`).join('');
const quad=(x,L,y,W,T)=>{ft(x,500,13);let X=0;for(const[c,t]of L){const w=x.measureText(t).width+34;if(X+w>W){X=0;y+=22}x.fillStyle=c;x.fillRect(X,y,13,13);x.strokeStyle='#0003';x.strokeRect(X,y,13,13);x.fillStyle=T.m;x.fillText(t,X+19,y+11);X+=w}};
// três mapas lado a lado numa figura: [[título, canvas ou null, texto da vaga]]
function trio(x,W,T,P,[w,h],extra){const C=(W-(P.length-1)*18)/P.length,H=Math.min(C*h/w,520),e=H/h;P.forEach(([t,m,v],i)=>{const X=i*(C+18);ft(x,700,15);x.fillStyle=T.i;quebra(x,TR(t),C).slice(0,2).forEach((l,j)=>x.fillText(l,X,14+j*18));if(m)x.drawImage(m,X+(C-w*e)/2,46,w*e,H);else{ft(x,500,14);x.fillStyle=T.m;quebra(x,TR(v),C-20).forEach((l,j)=>x.fillText(l,X+10,46+H/2+j*18))}});const Y=H+62,q=W/13;COR.forEach((c,i)=>{x.fillStyle=c;x.fillRect(i*q,Y,q+.5,12)});x.fillStyle=T.m;ft(x,400,12);x.textAlign='center';LIM.forEach((l,i)=>x.fillText(l,(i+.5)*q,Y+26));x.textAlign='left';x.fillText('t C/ha, limite superior de cada faixa; cinza é zero',0,Y+44);quad(x,extra,Y+56,W,T)}
const altTrio=(W,k,[w,h])=>Math.min((W-(k-1)*18)/k*h/w,520)+62+56+44;
// ---------- gráficos
// linhas por ano: [{n, c, v:[13 valores ou null]}]; ano sem tabela fica em branco e não é ligado
function linhas(x,W,H,T,S,f,u,zero=true){const V=S.flatMap(s=>s.v).filter(v=>v!=null);if(!V.length){ft(x,500,15);x.fillStyle=T.m;x.fillText('Em processamento.',8,40);return[]}
 const mx=Math.max(...V),mn=Math.min(...V);let st=passo((zero?mx||1:Math.max(mx-mn,mx*.004))/4),lo=zero?0:Math.floor(mn/st)*st,hi=Math.max(Math.ceil(mx/st-1e-9)*st,lo+st);const c=Math.max(0,Math.min(4,-Math.floor(Math.log10(st)+1e-9)+(/^2\.5/.test(String(st/10**Math.floor(Math.log10(st))))?1:0)));
 ft(x,400,13);const L=Math.max(...[lo,hi].map(t=>x.measureText(n(t,c)).width))+12,R=W-12,Y0=30,Y1=H-26,X=i=>L+8+i*(R-L-14)/12,Y=t=>Y1-(t-lo)/(hi-lo)*(Y1-Y0);x.fillStyle=T.m;x.fillText(u,0,14);x.textAlign='right';for(let t=lo;t<=hi+st/2;t+=st){x.strokeStyle=T.l;x.beginPath();x.moveTo(L,Y(t));x.lineTo(R,Y(t));x.stroke();x.fillText(n(t,c),L-6,Y(t)+4)}
 x.textAlign='center';ANOS.forEach((a,i)=>{if(i%(W<520?3:2)==0)x.fillText(a,X(i),H-6)});x.textAlign='left';
 S.forEach(s=>{x.strokeStyle=x.fillStyle=s.c;x.lineWidth=2.5;s.v.forEach((v,i)=>{if(v==null)return;if(i&&s.v[i-1]!=null){x.beginPath();x.moveTo(X(i-1),Y(s.v[i-1]));x.lineTo(X(i),Y(v));x.stroke()}x.beginPath();x.arc(X(i),Y(v),4.5,0,7);x.fill()})});x.lineWidth=1;
 return ANOS.map((a,i)=>({x0:X(i)-(R-L)/24,x1:X(i)+(R-L)/24,y0:0,y1:H,t:a+': '+(S.filter(s=>s.v[i]!=null).map(s=>TR(s.n)+' '+f(s.v[i])).join(' · ')||TR('em processamento'))}))}
// barras agrupadas: L=[[nome,[v|null…]]], cores e nomes por série; null = em processamento
const altG=(L,k,W)=>L.length*((W<560?24:12)+k*20)+4;
function grupo(x,W,T,L,cs,ns,f,vazio='em processamento'){const P=W<560,mx=Math.max(...L.flatMap(r=>r[1]).filter(v=>v!=null),1e-12),k=cs.length,H=(P?24:12)+k*20;ft(x,500,14);const B=P?0:Math.max(...L.map(r=>x.measureText(r[0]).width))+14;return L.map((r,i)=>{const y=i*H;ft(x,500,14);x.fillStyle=T.i;x.fillText(r[0],0,y+(P?15:k*10+9));const a=y+(P?20:4);r[1].forEach((v,j)=>{const w=v==null?0:Math.max(v?2:0,(W-B-150)*v/mx);x.fillStyle=cs[j];x.beginPath();x.roundRect(B,a+j*20,w,17,[0,4,4,0]);x.fill();ft(x,v==null?400:600,13);x.fillStyle=v==null?T.m:T.i;x.fillText(v==null?vazio:f(v),B+w+7,a+j*20+13)});return{x0:0,x1:W,y0:y,y1:y+H,t:TR(r[0])+': '+r[1].map((v,j)=>TR(ns[j])+' '+(v==null?TR(vazio):f(v))).join(' · ')}})}
// ---------- GIF89a, sem biblioteca
function gif(fr,W,H,ms){const o=[],s=t=>{for(const c of t)o.push(c.charCodeAt(0))},w=v=>o.push(v&255,v>>8);const pal=new Map,cnt=new Map,K=(r,g,b)=>r>>2<<12|g>>2<<6|b>>2;
 for(const d of fr)for(let i=0;i<d.length;i+=4){const k=K(d[i],d[i+1],d[i+2]),c=cnt.get(k);if(c)c[0]++;else cnt.set(k,[1,d[i],d[i+1],d[i+2]])}
 const P=[[255,255,255],...COR.map(h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)))];for(const[,c]of[...cnt].sort((a,b)=>b[1][0]-a[1][0])){if(P.length==256)break;if(!P.some(p=>Math.abs(p[0]-c[1])+Math.abs(p[1]-c[2])+Math.abs(p[2]-c[3])<4))P.push(c.slice(1))}
 const idx=(r,g,b)=>{const k=K(r,g,b);let q=pal.get(k);if(q==null){let m=1e9;P.forEach((p,i)=>{const e=(p[0]-r)**2+(p[1]-g)**2+(p[2]-b)**2;if(e<m){m=e;q=i}});pal.set(k,q)}return q};
 s('GIF89a');w(W);w(H);o.push(0xF7,0,0);for(let i=0;i<256;i++)o.push(...(P[i]||[0,0,0]));o.push(33,255,11);s('NETSCAPE2.0');o.push(3,1,0,0,0);
 fr.forEach((d,q)=>{o.push(33,249,4,0);w(q==fr.length-1?200:ms/10);o.push(0,0,44);w(0);w(0);w(W);w(H);o.push(0,8);let B=[],bf=0,bn=0;const out=(c,z)=>{bf|=c<<bn;bn+=z;while(bn>=8){B.push(bf&255);bf>>>=8;bn-=8}};
  let z=9,nx=258,t=new Map;out(256,9);let a=idx(d[0],d[1],d[2]);for(let i=4;i<d.length;i+=4){const c=idx(d[i],d[i+1],d[i+2]),k=a<<8|c,e=t.get(k);if(e!=null)a=e;else{out(a,z);if(nx<4096){if(nx==1<<z)z++;t.set(k,nx++)}else{out(256,z);t=new Map;nx=258;z=9}a=c}}out(a,z);out(257,z);if(bn)B.push(bf&255);
  for(let i=0;i<B.length;i+=255){const p=B.slice(i,i+255);o.push(p.length);for(const c of p)o.push(c)}o.push(0)});o.push(59);return new Uint8Array(o)}

const ocupado=A=>document.querySelectorAll('[data-d]').forEach(b=>b.onclick=async()=>{b.disabled=true;try{await A[b.dataset.d]()}catch(e){aviso('Não consegui gerar o arquivo. Tente de novo.');console.error(e)}b.disabled=false});
function aoMudar(f){let w=innerWidth;addEventListener('resize',()=>{if(innerWidth!=w){w=innerWidth;f()}});addEventListener('mb:tema',f)}

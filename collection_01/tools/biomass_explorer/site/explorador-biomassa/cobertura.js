/* Páginas Pastagem e Agricultura (12/12/2026). Cada página define window.COB; números e mapas vêm de painel/ (integração v1). */
"use strict";
const C0=window.COB,KL=C0.classes,FONTE='MapBiomas Carbono, Coleção 1 (beta), integração v1. Carbono acima do solo. Números preliminares.';
const MED={c:['Carbono total',mC],d:['Carbono por hectare',v=>n(v,2)+' t C/ha'],a:['Área',mA]},BIO=['Amazônia','Cerrado','Caatinga','Mata Atlântica','Pampa','Pantanal'];
$('pn').innerHTML=`<header><h1>${C0.titulo}</h1><p class="mut" id="dest">Carregando os dados…</p></header>
<div class="filt"><form onsubmit="return false"><label>Bioma ou bacia<select id="rec"></select></label><label>Ano<select id="ano"></select></label><label>Cobertura<select id="cla"></select></label></form></div>
<main><div class="kpi" id="kpi"></div><div class="g">
<section class="card w"><h2>De onde partimos e aonde chegamos</h2></section><div class="et w">${C0.passos.map(([t,p,c])=>`<div class="card" style="--c:${c}"><b>${t}</b><p>${p}</p></div>`).join('')}</div>
<section class="card w"><h2>O que se vê</h2><ul class="li" id="ve"></ul></section>
<section class="card"><div class="h"><div><h2 id="tm">Mapa</h2><p class="mut">${C0.mapa}, t C/ha. No mapa do Brasil, áreas pequenas não aparecem; escolha um bioma para ver mais. O filtro de cobertura não muda o mapa.</p></div><div class="b"><button class="dl" data-d="png">PNG</button><button class="dl" data-d="gif">GIF 2013–2025</button></div></div>
<canvas id="cm" role="img"></canvas><div class="leg" id="leg"></div><div class="pl"><button id="play" type="button">Animar</button><input id="sl" type="range" min="2013" max="2025" aria-label="Ano do mapa"><output id="oa"></output></div></section>
<section class="card"><div class="h"><div><h2 id="ts">Série</h2><p class="mut" id="ss"></p></div><div class="b"><button class="dl" data-d="spng">PNG</button><button class="dl" data-d="scsv">CSV</button></div></div>
<label>Medida<select id="med"><option value="c">Carbono total</option><option value="d">Carbono por hectare</option><option value="a">Área</option></select></label><canvas id="cs" role="img"></canvas><p class="mut">${C0.serie}</p></section>
<section class="card w"><div class="h"><div><h2 id="tp"></h2><p class="mut">Quem tem mais carbono do que área guarda mais carbono por hectare do que a média</p></div><div class="b"><button class="dl" data-d="ppng">PNG</button></div></div><div class="lg" id="lp"></div><canvas id="cp" role="img"></canvas></section>
<section class="card"><div class="h"><div><h2 id="tk"></h2><p class="mut">Classes da Coleção 11 do MapBiomas</p></div><div class="b"><button class="dl" data-d="kcsv">CSV</button></div></div><div class="scroll"><table id="t2"></table></div></section>
<section class="card"><div class="h"><div><h2 id="tb"></h2><p class="mut" id="sb"></p></div><div class="b"><button class="dl" data-d="bcsv">CSV</button></div></div><div class="scroll"><table id="t1"></table></div></section>
<section class="card"><h2>Dá para confiar?</h2><ul class="li">${C0.confia.map(t=>`<li>${t}</li>`).join('')}</ul></section>
<section class="card"><h2>Como foi feito</h2><ul class="li">${C0.metodo.map(t=>`<li>${t}</li>`).join('')}</ul></section>
<section class="card w"><div class="h"><div><h2>Dados para os seus próprios gráficos</h2><p class="mut">Uma linha por ano, bioma, estado e classe. Área em hectares, carbono em toneladas. CSV para o Excel em português.</p></div><div class="b"><button class="dl" data-d="tcsv">CSV completo</button></div></div></section>
</div></main><div id="msg" role="status"></div><div id="tip"></div>`;
let T0,TB,toca=0,vez=0;const S=()=>({r:$('rec').value,y:+$('ano').value,k:$('cla').value,m:$('med').value});
const sm=L=>L.reduce((o,l)=>(o.a+=l.a,o.v+=l.v,o.c+=l.c,o),{a:0,v:0,c:0}),base=r=>r=='bap'?TB:T0,noR=(l,r)=>r=='BR'||r=='bap'||l.b==REC[r];
const lin=(y,r,k='t')=>sm(base(r).filter(l=>l.y==y&&noR(l,r)&&(k=='t'?KL[l.k]:l.k==k))),total=(y,r)=>sm(base(r).filter(l=>l.y==y&&noR(l,r)));
const val=(o,m)=>m=='c'?o.c:m=='a'?o.a:o.v?o.c/o.v:0,rk=k=>k=='t'?C0.todas:KL[k],nomeR=(r,k)=>REC[r]+(k=='t'?'':', '+KL[k].toLowerCase());
const U=r=>`painel/mapas/${C0.mapas}_${r}.webp`,tm=async r=>{const i=await tira('../'+U(r));return[i.width,i.height/13]};
async function mapa(){const{r,y}=S(),v=++vez;$('tm').textContent=`Mapa, ${REC[r]}, ${y}`;$('oa').textContent=$('sl').value=y;try{const t=await tm(r),q=await quadro('../'+U(r),y-2013,t);if(v==vez){poe($('cm'),pinta(q,t,normal(q)));$('cm').setAttribute('aria-label',`${C0.mapa}, ${REC[r]}, ${y}`)}}catch(e){console.error(e)}}
const divi=(m,V)=>{const x=Math.max(...V);return m=='d'?[1,'t C/ha']:m=='a'?(x>=1e6?[1e6,'Mha']:[1e3,'mil ha']):x>=1e8?[1e9,'Gt C']:x>=1e6?[1e6,'milhões de t C']:[1,'t C']};
function dSerie(x,W,H,T){const{r,m,k}=S(),v=ANOS.map(y=>val(lin(y,r,k),m)),[d,u]=divi(m,v);return linhas(x,W,H,T,[{n:MED[m][0],c:T.f=='#fff'?'#2c6a70':'#7fb5ad',v:v.map(q=>q/d)}],q=>MED[m][1](q*d),u)}
const classes=(y,r)=>Object.keys(KL).map(k=>[k,lin(y,r,k)]).filter(([,o])=>o.a>=1e3).sort((a,b)=>b[1].a-a[1].a);
const CP=()=>escuro()?['#8a9a95','#7fb5ad']:['#a9b5b0','#2c6a70'],NP=['Parte da área','Parte do carbono'],partes=(y,r)=>{const t=lin(y,r);return classes(y,r).map(([k,o])=>[KL[k],[100*o.a/t.a,100*o.c/t.c]])};
function graficos(){const T=TEMA(escuro()),{r,y}=S(),P=partes(y,r),c=$('cp');tela($('cs'),300,(x,W)=>dSerie(x,W,300,T));$('lp').innerHTML=NP.map((t,i)=>`<span><i style="background:${CP()[i]}"></i>${t}</span>`).join('');tela(c,altG(P,2,c.clientWidth),(x,W)=>grupo(x,W,T,P,CP(),NP,v=>pct(v)))}
const porB=(y,k)=>BIO.map(b=>[b,sm(T0.filter(l=>l.y==y&&l.b==b&&(k=='t'?KL[l.k]:l.k==k)))]).filter(([,o])=>o.a>=1e3),tab=(h,L)=>`<thead><tr><th>${h}</th><th>Área<br>(Mha)</th><th>Carbono</th><th>Média<br>(t C/ha)</th></tr></thead><tbody>`+L.map(([k,o])=>`<tr><td>${k}</td><td>${n(o.a/1e6)}</td><td>${mC(o.c)}</td><td>${n(val(o,'d'))}</td></tr>`).join('')+'</tbody>';
function tudo(){const{r,y,m,k}=S(),o=lin(y,r,k),z=lin(2013,r,k),t=total(y,r),q=(a,b,c)=>`<div class="card"><span class="mut">${a}</span><strong>${b}</strong><span class="mut">${c}</span></div>`;
 $('dest').textContent=`${nomeR(r,k)}, ${y}: ${mC(o.c)} em ${mA(o.a)}, média de ${n(val(o,'d'),1)} t C/ha.`;
 $('kpi').innerHTML=q('Carbono acima do solo',mC(o.c),y)+q('Média',n(val(o,'d'),2)+' t C/ha','na área com valor no mapa')+q('Área',mA(o.a),z.a?`${o.a>=z.a?'+':'−'}${n(Math.abs(100*o.a/z.a-100),1)}% desde 2013`:'')+q('Parte da área',pct(100*o.a/t.a),pct(100*o.c/t.c)+' do carbono de todas as coberturas');
 $('ts').textContent=MED[m][0]+', 2013 a 2025';$('ss').textContent=nomeR(r,k);$('tp').textContent=`Parte da área e parte do carbono, ${REC[r]}, ${y}`;
 $('tk').textContent=`Por classe, ${REC[r]}, ${y}`;$('t2').innerHTML=tab('Classe',classes(y,r).map(([k,o])=>[KL[k],o]));$('tb').textContent=`Por bioma, ${y}`;$('sb').textContent=rk(k);$('t1').innerHTML=tab('Bioma',porB(y,k));graficos();mapa()}
const para=()=>{clearInterval(toca);toca=0;$('play').textContent='Animar'};
async function fig(y,e){const{r}=S(),t=await tm(r),q=await quadro('../'+U(r),y-2013,t),c=pinta(q,t,normal(q));return moldura(900,altTrio(836,1,t),`${C0.mapa}, ${REC[r]}`,'Carbono acima do solo, t C/ha',(x,W,T)=>trio(x,W,T,[['',c,'']],t,[]),e,y,FONTE)}
const lc=o=>[o.a,o.v,o.c],cab=['area_ha','area_com_valor_ha','carbono_tC'];
const A={async png(){const{r,y}=S();salva(arq(`${C0.mapas}_${REC[r]}_${y}`,'png'),await blob(await fig(y,2)))},
async gif(){const{r}=S(),F=[];let c;for(const y of ANOS){c=await fig(y,1);F.push(c.getContext('2d').getImageData(0,0,c.width,c.height).data);aviso('Montando o GIF: '+y);await new Promise(q=>setTimeout(q))}salva(arq(`${C0.mapas}_${REC[r]}_2013_2025`,'gif'),gif(F,c.width,c.height,700))},
async spng(){const{r,m,k}=S();salva(arq(`${C0.mapas}_serie_${MED[m][0]}_${nomeR(r,k)}`,'png'),await blob(moldura(1000,420,`${MED[m][0]}, ${rk(k).toLowerCase()}, ${REC[r]}`,'2013 a 2025',(x,W,T)=>dSerie(x,W,420,T),2,'',FONTE)))},
scsv(){const{r,k}=S();salva(arq(`${C0.mapas}_serie_${nomeR(r,k)}`,'csv'),csv(['ano','recorte','cobertura',...cab],ANOS.map(y=>[y,REC[r],rk(k),...lc(lin(y,r,k))])))},
async ppng(){const{r,y}=S(),P=partes(y,r),c=['#a9b5b0','#2c6a70'];salva(arq(`${C0.mapas}_partes_${REC[r]}_${y}`,'png'),await blob(moldura(1000,altG(P,2,936)+30,`Parte da área e parte do carbono, ${REC[r]}`,C0.todas,(x,W,T)=>{quad(x,c.map((q,i)=>[q,NP[i]]),0,W,T);x.translate(0,30);grupo(x,W,T,P,c,NP,v=>pct(v))},2,y,FONTE)))},
kcsv(){const{r,y}=S();salva(arq(`${C0.mapas}_classes_${REC[r]}_${y}`,'csv'),csv(['ano','recorte','classe','nome',...cab],classes(y,r).map(([k,o])=>[y,REC[r],+k,KL[k],...lc(o)])))},
bcsv(){const{y,k}=S();salva(arq(`${C0.mapas}_biomas_${y}`,'csv'),csv(['ano','bioma','cobertura',...cab],porB(y,k).map(([b,o])=>[y,b,rk(k),...lc(o)])))},
tcsv(){salva(`carbono_${C0.mapas}_completo.csv`,csv(['ano','bioma','uf','classe','nome',...cab],T0.filter(l=>KL[l.k]).map(l=>[l.y,l.b,l.u,+l.k,KL[l.k],l.a,l.v,l.c])))}};
const lecsv=t=>{const[c,...L]=t.replace(/^\ufeff/,'').trim().split(/\r?\n/).map(l=>l.split(',')),i=q=>c.indexOf(q),[y,b,u,k,a,v,cc]=['ano','bioma','uf','classe_c11','area_ha','area_com_valor_ha','carbono_tC'].map(i);return L.map(l=>({y:+l[y],b:l[b],u:l[u],k:l[k],a:+l[a],v:+l[v],c:+l[cc]}))};
(async()=>{try{[T0,TB]=await Promise.all(['dados','dados_bap'].map(async f=>{const r=await fetch(`../painel/${f}.csv`);if(!r.ok)throw Error(f);return lecsv(await r.text())}));
$('rec').innerHTML=Object.entries(REC).map(([k,v])=>op(k,v)).join('');$('ano').innerHTML=[...ANOS].reverse().map(a=>op(a,a)).join('');$('cla').innerHTML=op('t',C0.todas)+Object.entries(KL).sort((a,b)=>a[1].localeCompare(b[1])).map(([k,v])=>op(k,v)).join('');$('leg').innerHTML=legHtml();ocupado(A);['rec','ano','med','cla'].forEach(i=>$(i).onchange=()=>{para();tudo()});$('sl').oninput=e=>{para();$('ano').value=e.target.value;tudo()};
$('play').onclick=()=>{if(toca)return para();$('play').textContent='Parar';toca=setInterval(()=>{const y=S().y;$('ano').value=y==2025?2013:y+1;tudo()},1100)};['cs','cp'].forEach(i=>dica($(i)));$('ve').innerHTML=C0.ve(lin,porB,val).map(t=>`<li>${t}</li>`).join('');await document.fonts?.ready;tudo();aoMudar(graficos)}catch(e){console.error(e);$('dest').textContent='Não consegui carregar os dados. Recarregue a página.'}})();

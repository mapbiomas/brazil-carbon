/* Massa e volume (protótipo em teste). Compara duas épocas ou dois mapas no mesmo pixel de 30 m.
   Plantas: flora.js. Valores e classes: dados.json (9 lugares, 5 × 5 pixels).
   landsat.jpg: recortes de 80 × 80 px, colunas = anos de ANOSF, linhas = lugares na ordem do dados.json. */
import * as THREE from "three";
import { ESPECIES, moldes, instanciar, rng } from "./flora.js";
const $=i=>document.getElementById(i),T=THREE;
const D=await fetch("dados.json").then(r=>{if(!r.ok)throw new Error("HTTP "+r.status);return r.json()}).catch(e=>{$("espera").textContent="Não consegui carregar os dados. Confira a internet e recarregue a página.";throw e});
const IDS=Object.keys(D),ANOSF=[2007,2008,2010,2013,2014,2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025],SERIE=ANOSF.slice(3),PASSO=0.00026949458523585647;
// mapas de carbono: anos disponíveis e tamanho do pixel original
const F={integrado:{n:'Integrado',r:'MapBiomas, 30 m',a:SERIE},qcn:{n:'QCN',r:'30 m',a:[0]},esa:{n:'ESA CCI v6',r:'pixel de 100 m',a:[2007,2010,2015,2016,2017,2018,2019,2020,2021,2022]},avi:{n:'Avitabile',r:'pixel de 1 km',a:[2008]},spawn:{n:'Spawn',r:'pixel de 300 m',a:[2010]},ometto:{n:'Ometto',r:'pixel de 250 m',a:[2016]},zim:{n:'Zimbres',r:'pixel de 30 m',a:[2018]}};
const EPOCAS=[0,...ANOSF],nomeE=e=>e?String(e):TR('Antes das grandes conversões');
// nomes no idioma da tela; frases com valor no meio usam L3(pt, en, es), de ../i18n.js
for(const k in F)for(const i of'nr')F[k][i]=TR(F[k][i]);
const NOTA={pam:'Este pixel já era campo em 1985, mas a QCN marca ali um valor de floresta. Pode ser diferença de mapa, não vegetação perdida.',pan:'O Pantanal enche e seca: em vários anos este pixel aparece como água. O mapa da equipe do bioma estima biomassa também ali.',df:'Em 2018 e 2019 a classe deste pixel virou campo alagado e o valor caiu. Depois voltou: parece troca de classe, não perda.',am:'Aqui a floresta ficou de pé nos mapas de cobertura. A diferença pode vir dos métodos.',pa:'Este pixel ainda era floresta em 2013. Em “mudar”, use “Passar os anos”.'};
const CLS={3:'floresta',4:'savana',5:'mangue',6:'floresta alagável',9:'silvicultura',11:'campo alagado',12:'campo',15:'pastagem',18:'agricultura',19:'lavoura',20:'cana',21:'mosaico de usos',24:'área urbana',25:'área não vegetada',29:'afloramento',33:'água',39:'soja',40:'arroz',41:'lavoura temporária',46:'café',48:'lavoura perene',62:'algodão',30:'mineração',75:'usina fotovoltaica'};
const PALHA={cor:0xc9b26a,cor2:0xb89d55},VERDE={cor:0x8fae4a,cor2:0x7a9a3e};
ESPECIES.predio={nome:'Prédio',alt:[7,34],fazer(THREE,k,r,H){const w=7+r()*5,p=7+r()*5,c=[0xd8d2c6,0xb9b4aa,0xc9a98a,0xe6e3dc][Math.floor(r()*4)];k.caixa(c,new T.Vector3(0,H/2,0),w,H,p);for(let y=2;y<H-1;y+=3.2)k.caixa(0x4d626e,new T.Vector3(0,y,0),w+.1,1.2,p+.1);k.caixa(0x8f8a82,new T.Vector3(1,H+.7,1),2.5,1.5,2.5)}};
// s = cor do solo; i = [espécie, plantas por ha, opções]; ref = t C/ha em que essa quantidade de plantas é típica
const ECO={amazonia:{s:0x4a3b2b,i:[['amazonica',70],['arvoreta',190],['acai',30],['arbusto',120,{copa:[0x2f5d2a,0x3a6a2e]}]],ref:120},
mata:{s:0x4d3d2c,i:[['mata',70],['arvoreta',150,{copa:[0x4d8a3c,0x3e7b3a]}],['embauba',12],['acai',18],['arbusto',110]],ref:70},
silvi:{s:0x8a6a4a,i:[['eucalipto',620],['capim',150,VERDE]],ref:43},
cerradao:{s:0x8e4f2e,i:[['tortuosa',250,{esc:1.6}],['arvoreta',60,{copa:[0x6f8a3a,0x5f7d34]}],['ipe',8,{esc:1.3}],['arbusto',160,{copa:[0x6f8a3a,0x7a9440]}],['capim',250,PALHA]],ref:25},
savana:{s:0xb3a05e,i:[['tortuosa',200],['ipe',10],['arbusto',200,{copa:[0x7a9440,0x6f8a3a]}],['capim',600,PALHA],['cupinzeiro',6]],ref:8},
caatinga:{s:0xbfae8e,i:[['caatinga',380],['tortuosa',40,{copa:[0x8f9a6a,0x9aa070]}],['mandacaru',30],['rocha',30],['capim',200,{cor:0xbfae86,cor2:0xa99a76}]],ref:14},
soja:{s:0x8a5a38,soja:1,i:[],ref:4.7},
pantanal:{s:0x7f9a4a,i:[['capim',700,{cor:0x88a84a,cor2:0x6f9a3e}],['buriti',7],['murundu',9]],ref:.8},
pastagem:{s:0x93a24e,i:[['capim',700,VERDE],['tortuosa',3,{esc:1.4}],['cupinzeiro',8],['nelore',2.5]],ref:1.7,fixo:1},
umido:{s:0x6f8a46,i:[['capim',700,{cor:0x7fa24a,cor2:0x6a8f3e}],['murundu',20],['sempreviva',120]],ref:1.5},
campo:{s:0xb8a462,i:[['capim',800,PALHA],['arbusto',30,{copa:[0x7a9440,0x6f8a3a]}]],ref:.8},
pampa:{s:0x6f8f45,i:[['capim',800,{cor:0x7aa64e,cor2:0x5e8a3e,esc:.8}],['rocha',5],['ema',1.5]],ref:.5},
cidade:{s:0x77777a,i:[['predio',42],['pessoa',35],['carro',40],['onibus',3],['arvoreta',9]],ref:2,fixo:1},
agua:{s:0x3f7fa6,i:[],ref:1},vazio:{s:0xa49c8c,i:[['rocha',12]],ref:1}};
const LENH=new Set(['amazonica','arvoreta','mata','embauba','acai','buriti','tortuosa','ipe','caatinga','arbusto','mandacaru','eucalipto']);
const MATA={'Amazônia':'amazonia','Mata Atlântica':'mata',Cerrado:'cerradao',Caatinga:'caatinga',Pantanal:'cerradao',Pampa:'mata'},ABERTO={'Amazônia':'campo','Mata Atlântica':'campo',Cerrado:'savana',Caatinga:'caatinga',Pantanal:'pantanal',Pampa:'pampa'};
const ecoC=(c,b)=>c===3||c===5||c===6?MATA[b]:c===4?(b==='Caatinga'?'caatinga':'savana'):c===9?'silvi':c===11?(b==='Pantanal'?'pantanal':'umido'):c===12?(b==='Pantanal'?'pantanal':b==='Pampa'?'pampa':'campo'):c===15||c===21?'pastagem':[18,19,20,39,40,41,46,48,62].includes(c)?'soja':c===24?'cidade':c===33?'agua':'vazio';

const S={p:'pa',L:[{f:'qcn',e:0},{f:'integrado',e:2025}],sel:12,modo:'cortina',vista:'alto',x:.5,ed:0};
let resp={},mostrado=null,msg='',toca=0,sweep=0,modoAnt='cortina',tD;
try{resp=JSON.parse(localStorage.getItem('carboncal:massa-volume-new:v1')||'{}')||{}}catch(_){}
const fmt=(n,s=3)=>new Intl.NumberFormat('pt-BR',{maximumSignificantDigits:s}).format(n);
const chave=l=>l.f==='qcn'?'qcnr':['esa','integrado'].includes(l.f)?l.f+'_'+l.e:l.f;
const val=(l,i=S.sel)=>{const a=D[S.p].d[chave(l)];return a?a[i]:null};
const haPix=()=>{const m=PASSO*111320;return m*m*Math.cos(D[S.p].lat*Math.PI/180)/1e4};
const massa=t=>t>=1?fmt(t)+' t C':t>0?fmt(t*1000)+' kg C':'0 t C';

// ---------- cena ----------
let R=null,cam,W=1,H=1,ped=false,sombra=true,voo=null,andando=false,antes=0;
const cenas=[null,null],cache=new Map(),fita=new Image(),CEU=0xbfdbe2;
const moldeDe=(id,o)=>{const k=id+JSON.stringify(o||0);if(!cache.has(k))cache.set(k,moldes(T,id,id==='capim'||id==='soja'?2:3,11,o));return cache.get(k)};
const O={t:new T.Vector3(0,4,0),d:210,az:.55,el:.62},A={x:0,z:20,yaw:0,pit:.05};
function planta(g,id,o,ps){const q=o&&(o.copa||o.cor)?{copa:o.copa,cor:o.cor,cor2:o.cor2}:undefined;g.add(instanciar(T,moldeDe(id,q),ps,id!=='capim'&&id!=='sempreviva'))}
const texto=c=>{const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;return t};
function montar(k){
  const l=S.L[k],P=D[S.p],m=PASSO*111320,cx=m*Math.cos(P.lat*Math.PI/180),cz=m,LX=5*cx,LZ=5*cz,ha=cx*cz/1e4;
  const sc=cenas[k]||new T.Scene();
  sc.traverse(o=>{if(o.isInstancedMesh)o.dispose();if(o.isDirectionalLight)o.dispose();if(o.userData.lixo){o.geometry.dispose();if(o.material.map)o.material.map.dispose();o.material.dispose()}});
  sc.clear();cenas[k]=sc;sc.userData={};
  sc.background=new T.Color(CEU);sc.fog=new T.Fog(CEU,420,1150);
  sc.add(new T.HemisphereLight(0xf2f8ff,0x9a8a68,1.75));
  const sol=new T.DirectionalLight(0xfff0d0,2.3);sol.position.set(-130,190,70);sol.castShadow=true;sol.shadow.mapSize.set(1024,1024);sol.shadow.bias=-.0006;sol.shadow.normalBias=.3;
  Object.assign(sol.shadow.camera,{left:-115,right:115,top:115,bottom:-115,near:20,far:480});sc.add(sol);
  const lixo=(geo,mat)=>{const o=new T.Mesh(geo,mat);o.userData.lixo=1;sc.add(o);return o};
  // chão em volta: satélite do ano; antes das conversões não existe imagem, então é só a cor da região com manchas
  const cv=document.createElement('canvas'),c=cv.getContext('2d');
  if(l.e&&fita.naturalWidth){cv.width=cv.height=320;c.imageSmoothingQuality='high';c.drawImage(fita,ANOSF.indexOf(l.e)*80,IDS.indexOf(S.p)*80,80,80,0,0,320,320)}
  else{cv.width=cv.height=256;c.fillStyle={'Amazônia':'#3c5a33','Mata Atlântica':'#456639',Cerrado:'#8f8a4c',Caatinga:'#a89a6e',Pantanal:'#73904a',Pampa:'#74904c'}[P.bioma];c.fillRect(0,0,256,256);const r=rng(5);for(let i=0;i<900;i++){c.fillStyle=r()<.5?'#ffffff10':'#00000018';c.beginPath();c.arc(r()*256,r()*256,1+r()*6,0,7);c.fill()}}
  const vol=lixo(new T.PlaneGeometry(80*cx,80*cz),new T.MeshLambertMaterial({map:texto(cv)}));vol.rotation.x=-Math.PI/2;vol.position.y=-1.5;vol.receiveShadow=true;
  // maquete de 5 × 5 pixels
  const tc=document.createElement('canvas');tc.width=tc.height=160;const x=tc.getContext('2d'),cestos=new Map();
  const por=(id,o,p)=>{const q=id+JSON.stringify(o||0);if(!cestos.has(q))cestos.set(q,{id,o,ps:[]});cestos.get(q).ps.push(p)};
  let alto=3;
  for(let i=0;i<25;i++){
    const q=i%5,r0=Math.floor(i/5),v=val(l,i),cl=l.e?P.d['cls_'+l.e][i]:null,mt=MATA[P.bioma];
    const e=l.e?ecoC(cl,P.bioma):v!=null&&v>=ECO[mt].ref*.45?mt:ABERTO[P.bioma],E=ECO[e];
    x.fillStyle='#'+E.s.toString(16).padStart(6,'0');x.fillRect(q*32,r0*32,32,32);
    const rr=rng(i*97+13);for(let j=0;j<40;j++){x.fillStyle=rr()<.5?'#ffffff14':'#00000016';x.fillRect(q*32+rr()*30,r0*32+rr()*30,2+rr()*3,2)}
    const xA=-LX/2+q*cx,zA=-LZ/2+r0*cz;
    // mesma semente por pixel e espécie nos dois lados: a árvore que existe nos dois mapas fica no mesmo lugar
    const semear=(itens,f,so)=>{for(const[id,n,o]of itens){const L=LENH.has(id);if(so&&!L)continue;const r=rng(i*1009+id.length*7919+id.charCodeAt(0)*31+id.charCodeAt(1)),esp=n*ha*(L?f:1),nn=Math.floor(esp)+(r()<esp%1?1:0);if(nn)alto=Math.max(alto,ESPECIES[id].alt[1]);
      for(let j=0;j<nn;j++)por(id,o,{x:xA+(.04+r()*.92)*cx,z:zA+(.04+r()*.92)*cz,rot:id==='predio'?0:r()*6.28,esc:(o&&o.esc||1)*(id==='capim'?1.5:1)*(.85+r()*.3)})}};
    const vv=v==null?0:v,exc=e!==mt&&vv>E.ref*3&&vv>3?vv-E.ref:0;
    semear(E.i,E.fixo||exc?1:Math.min(2.6,vv/E.ref));
    if(exc)semear(ECO[mt].i,Math.min(2.6,exc/ECO[mt].ref),1);
    if(E.soja)for(let z=zA+.75;z<zA+cz;z+=1.5)for(let a=xA+1.2;a<xA+cx-.6;a+=2.4)por('soja',null,{x:a,z,rot:0,esc:1.15});
  }
  for(const b of cestos.values())planta(sc,b.id,b.o,b.ps);
  const chao=lixo(new T.PlaneGeometry(LX,LZ),new T.MeshLambertMaterial({map:texto(tc)}));chao.rotation.x=-Math.PI/2;chao.receiveShadow=true;
  const lage=lixo(new T.BoxGeometry(LX,1.5,LZ),new T.MeshLambertMaterial({color:0x5a3d28}));lage.position.y=-.77;
  sc.userData={cx,cz,LX,LZ,alto};marcar(k);pedir();
}
// moldura do pixel escolhido, toras, bloco de carbono e pessoa para dar escala
function marcar(k){
  const sc=cenas[k];if(!sc)return;const u=sc.userData;if(u.m){sc.remove(u.m);u.m.traverse(o=>{if(o.userData.meu)o.geometry.dispose();if(o.userData.giz)o.material.map.dispose();if(o.isInstancedMesh)o.dispose()})}
  const g=new T.Group();u.m=g;sc.add(g);const am=new T.MeshBasicMaterial({color:0xffd034}),q=S.sel%5,r=Math.floor(S.sel/5),x=-u.LX/2+(q+.5)*u.cx,z=-u.LZ/2+(r+.5)*u.cz;
  const topo=Math.max(...cenas.map(s=>s&&s.userData.alto||3))*1.02+1;
  const b=(sx,sy,sz,px,py,pz,mat=am)=>{const o=new T.Mesh(new T.BoxGeometry(sx,sy,sz),mat);o.position.set(px,py,pz);o.userData.meu=1;g.add(o);return o};
  if(S.vista!=='pe'){for(const y of[.15,topo]){const e=y>1?.55:.4;b(u.cx,e,e,x,y,z-u.cz/2);b(u.cx,e,e,x,y,z+u.cz/2);b(e,e,u.cz,x-u.cx/2,y,z);b(e,e,u.cz,x+u.cx/2,y,z)}
    for(const a of[-1,1])for(const c of[-1,1])b(.3,topo,.3,x+a*u.cx/2,topo/2,z+c*u.cz/2)}
  // peso: toras de 100 kg (biomassa seca, madeira de 0,6 g/cm³) e bloco preto (só o carbono, compacto como grafite, 2,2 g/cm³)
  const M=medidas(),q0=M.q[k],ch=-1.5,zc=u.LZ/2+9,meu=o=>{o.userData.meu=1;o.castShadow=o.receiveShadow=true;g.add(o);return o};
  if(q0.n){const xB=M.U*-.09,geo=new T.CylinderGeometry(RT,RT,1,14);geo.rotateX(Math.PI/2);
    const cas=new T.MeshLambertMaterial({color:0x7a5638}),cor=new T.MeshLambertMaterial({color:0xe9bd7c}),tn=Math.ceil(q0.n),im=meu(new T.InstancedMesh(geo,[cas,cor,cor],tn)),o=new T.Object3D(),c=new T.Color(),r=rng(S.sel*31+7),tons=[0xffffff,0xeadbc8,0xd8c4ad,0xf6e8d4];
    let t=0;for(let f=0;f<q0.fl&&t<tn;f++)for(let a=0,resta=Math.ceil((tn-f)/q0.fl);a<q0.b&&resta>0;a++)for(let e=0,m=Math.min(q0.b-a,resta);e<m&&t<tn;e++,resta--){
      const L=CT*(t===tn-1&&q0.n%1?q0.n%1:1);   // a última tora é cortada para o peso fechar
      o.position.set(xB+(e-(q0.b-a-1)/2)*RT*2.03,ch+RT+a*RT*1.76,zc+(q0.fl-1)*(CT+.12)/2-f*(CT+.12)+(r()-.5)*.08);o.rotation.z=r()*6.28;o.scale.set(1,1,L);o.updateMatrix();im.setMatrixAt(t,o.matrix);im.setColorAt(t,c.setHex(tons[Math.floor(r()*4)]));t++}
    im.count=t;const xC=M.U*.31;
    const bl=meu(new T.Mesh(new T.BoxGeometry(q0.c,q0.c,q0.c),new T.MeshPhongMaterial({color:0x2b2d31,specular:0x6a6e74,shininess:28,flatShading:true})));bl.position.set(xC,ch+q0.c/2,zc);
    const ar=new T.LineSegments(new T.EdgesGeometry(bl.geometry),new T.LineBasicMaterial({color:0x83888f}));ar.position.copy(bl.position);ar.userData.meu=1;g.add(ar)}
  const p=instanciar(T,moldeDe('pessoa'),[{x:0,z:0,rot:-Math.PI/2,esc:1.7/1.608}]);p.position.set(M.U*-.41,ch,zc+.2);g.add(p);sombra=true;
  if(S.vista==='peso')riscar(g,M,q0,zc+M.fundo/2+.35);
}
// medidas das duas peças, iguais nos dois lados para a escala ser a mesma
const RT=.15,CT=.1/.6/(Math.PI*RT*RT);
function medidas(){
  const q=S.L.map(l=>{const C=(val(l)||0)*haPix(),n=C/.47*10,tn=Math.ceil(n),fl=n>200?3:n>60?2:1,face=Math.ceil(tn/fl);let b=1;while(b*(b+1)/2<face||(face>3&&b*Math.ceil(b*.8)-Math.ceil(b*.8)*(Math.ceil(b*.8)-1)/2<face))b++;return{C,n,fl,b,c:Math.cbrt(C/2.2)}});
  const wB=Math.max(...q.map(x=>x.b*RT*2.03)),wC=Math.max(...q.map(x=>x.c)),fundo=Math.max(...q.map(x=>Math.max(x.n?x.fl*CT:0,x.c)));
  return{q,U:Math.max((wB+.3)/.42,(wC+.4)/.36,5),fundo};
}
const kgt=t=>{const x=t>=1?fmt(t,2)+' t':fmt(t*1000,2)+' kg';return L3(x,x.replace(',','.'),x)};
const toras=n=>{const x=n<1?null:fmt(Math.round(n));return n<1?L3('menos de uma tora de 100 kg','less than one 100 kg log','menos de un tronco de 100 kg'):Math.round(n)===1?L3('1 tora de 100 kg','one 100 kg log','1 tronco de 100 kg'):L3(`${x} toras de 100 kg`,`${x} logs of 100 kg`,`${x} troncos de 100 kg`)};
const ladoC=c=>{const x=c>=1?fmt(c,2)+' m':fmt(c*100,2)+' cm';return L3(`${x} de lado`,`${x.replace(',','.')} per side`,`${x} de lado`)};
// números riscados no chão, como giz
function riscar(g,M,q,z){
  const cv=document.createElement('canvas'),X=1536,Y=560;cv.width=X;cv.height=Y;const x=cv.getContext('2d');x.textAlign='center';x.lineJoin='round';
  const t=(s,cx,y,px,max,cor)=>{let f=px;do{x.font=`700 ${f}px "Barlow Semi Condensed",Barlow,"Arial Narrow",Arial,sans-serif`;f-=3}while(x.measureText(s).width>max);x.lineWidth=px*.16;x.strokeStyle='#0b1a12b0';x.strokeText(s,cx,y);x.fillStyle=cor||'#fffdf2';x.fillText(s,cx,y)};
  const A=X*.4,B=X*.81;
  t(L3('pessoa','person','persona'),X*.09,200,120,X*.135,'#ffd034');t(L3('1,7 m','1.7 m','1,7 m'),X*.09,325,112,X*.135,'#ffd034');t('70 kg',X*.09,445,100,X*.135,'#ffd034');
  if(q.n){t(kgt(q.C/.47),A,200,205,X*.33,'#f3c48a');t(L3('de biomassa seca','of dry biomass','de biomasa seca'),A,325,112,X*.36,'#f3c48a');t(toras(q.n),A,445,100,X*.36,'#f3c48a');
    t(kgt(q.C),B,200,205,X*.31);t(L3('de carbono','of carbon','de carbono'),B,325,112,X*.31);t(ladoC(q.c),B,445,100,X*.31)}
  else t(L3('Nada para pesar','Nothing to weigh','Nada que pesar'),X*.6,250,150,X*.7);
  // falhas do giz
  x.globalCompositeOperation='destination-out';const r=rng(9);for(let i=0;i<5200;i++){x.globalAlpha=.25+r()*.5;x.fillRect(r()*X,r()*Y,1+r()*3.2,1+r()*1.6)}
  const tx=texto(cv);tx.anisotropy=R?R.capabilities.getMaxAnisotropy():1;const pf=M.U*Y/X*2.1,o=new T.Mesh(new T.PlaneGeometry(M.U,pf),new T.MeshBasicMaterial({map:tx,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,fog:false,toneMapped:false}));
  o.rotation.x=-Math.PI/2;o.position.set(0,-1.48,z+pf/2);o.userData.meu=1;o.userData.giz=1;g.add(o);
}
// câmera do peso: enquadra as duas peças e os números nos dois lados
function enquadra(){const M=medidas(),u=cenas[0].userData,as=W/2/H,tg=Math.tan(Math.PI/8),pf=M.U*.77;O.el=.5;O.az=.1;O.d=Math.max(M.U*1.12/(2*tg*as)+M.fundo/2,M.U*1.15/(2*tg)+M.fundo/2,9);O.t.set(0,-1.5+M.U*.06,u.LZ/2+9+M.fundo/2+pf*.2)}

// ---------- câmera ----------
function poses(){
  if(S.vista==='pe')return{p:new T.Vector3(A.x,1.7,A.z),l:new T.Vector3(A.x+Math.sin(A.yaw)*10,1.7+Math.sin(A.pit)*10,A.z-Math.cos(A.yaw)*10)};
  const h=Math.cos(O.el)*O.d;return{p:new T.Vector3(O.t.x+Math.sin(O.az)*h,Math.max(-.6,O.t.y+Math.sin(O.el)*O.d),O.t.z+Math.cos(O.az)*h),l:O.t.clone()}}
const calmo=matchMedia('(prefers-reduced-motion: reduce)').matches,lim=d=>Math.max(8,Math.min(620,d));
function voar(f,ms=850){const de=voo?voo.at:poses();f();voo=calmo?null:{de,t0:performance.now(),ms,at:de};pedir()}
const padrao=()=>{const asp=(S.modo==='dois'?W/2:W)/H;O.d=Math.max(185,Math.min(520,172/asp));O.el=.62;O.az=.36;O.t.set(0,6,0)};
function pedir(){if(!ped){ped=true;requestAnimationFrame(quadro)}}
function quadro(agora){ped=false;if(!R||!cenas[0]||!cenas[1])return;
  if(andando){const u=cenas[0].userData,v=Math.min(.1,(agora-antes)/1000)*7;A.x=Math.max(-u.LX/2+1,Math.min(u.LX/2-1,A.x+Math.sin(A.yaw)*v));A.z=Math.max(-u.LZ/2+1,Math.min(u.LZ/2-1,A.z-Math.cos(A.yaw)*v));pedir()}
  antes=agora;
  let q=poses();if(voo){const t=Math.min(1,Math.max(0,(agora-voo.t0)/voo.ms)),e=1-Math.pow(1-t,3);q={p:voo.de.p.clone().lerp(q.p,e),l:voo.de.l.clone().lerp(q.l,e)};voo.at=q;if(t>=1)voo=null;pedir()}
  cam.position.copy(q.p);cam.lookAt(q.l);
  const dois=S.modo==='dois',m=Math.round(dois?W/2:W*S.x);cam.aspect=(dois?W/2:W)/H;cam.fov=S.vista==='pe'?62:45;cam.updateProjectionMatrix();
  R.setScissorTest(true);
  for(const k of[0,1]){const x=k?m:0,w=k?W-m:m;if(sombra)R.shadowMap.needsUpdate=true;if(dois)R.setViewport(x,0,W/2,H);else R.setViewport(0,0,W,H);R.setScissor(x,0,w,H);R.render(cenas[k],cam)}
  sombra=false;
}
function tam(){const b=$('palco');W=Math.max(1,b.clientWidth);H=Math.max(1,b.clientHeight);if(R){R.setSize(W,H,false);pedir()}cortina()}
function cortina(){const c=$('cort');c.style.left=(S.modo==='dois'?50:S.x*100)+'%';c.classList.toggle('fixo',S.modo==='dois');c.setAttribute('aria-valuenow',Math.round(S.x*100))}

// ---------- toque ----------
const dd=new Map(),cv=$('c');let ini=null;
cv.addEventListener('pointerdown',e=>{cv.setPointerCapture(e.pointerId);dd.set(e.pointerId,[e.clientX,e.clientY]);ini=dd.size===1?{t:performance.now(),m:0}:null});
cv.addEventListener('pointermove',e=>{const a=dd.get(e.pointerId);if(!a)return;const b=[e.clientX,e.clientY],dx=b[0]-a[0],dy=b[1]-a[1];
  if(ini)ini.m+=Math.abs(dx)+Math.abs(dy);if(Math.abs(dx)+Math.abs(dy)>1)voo=null;
  if(dd.size===1){if(S.vista==='pe'){A.yaw-=dx*.006;A.pit=Math.max(-.6,Math.min(1.3,A.pit+dy*.005))}else{O.az-=dx*.007;O.el=Math.max(.06,Math.min(1.5,O.el+dy*.006))}}
  else if(dd.size===2&&S.vista!=='pe'){const o=[...dd].find(([i])=>i!==e.pointerId)[1],d0=Math.hypot(a[0]-o[0],a[1]-o[1]),d1=Math.hypot(b[0]-o[0],b[1]-o[1]);if(d1>10)O.d=lim(O.d*d0/d1);
    const s=O.d*.0006;O.t.x=Math.max(-80,Math.min(80,O.t.x-(dx*Math.cos(O.az)+dy*Math.sin(O.az))*s));O.t.z=Math.max(-80,Math.min(95,O.t.z-(-dx*Math.sin(O.az)+dy*Math.cos(O.az))*s))}
  dd.set(e.pointerId,b);pedir()});
const solta=e=>{if(dd.delete(e.pointerId)&&ini&&e.type==='pointerup'&&ini.m<9&&performance.now()-ini.t<450)toque(e);if(!dd.size)ini=null};
cv.addEventListener('pointerup',solta);cv.addEventListener('pointercancel',solta);
cv.addEventListener('wheel',e=>{e.preventDefault();if(S.vista!=='pe'){voo=null;O.d=lim(O.d*Math.exp(e.deltaY*.0012));pedir()}},{passive:false});
const raio=new T.Raycaster(),solo=new T.Plane(new T.Vector3(0,1,0),0);
function toque(e){if(S.vista==='pe'||!cenas[0])return;const b=cv.getBoundingClientRect();let x=e.clientX-b.left,w=W;const y=e.clientY-b.top;if(S.modo==='dois'){w=W/2;x%=w}
  raio.setFromCamera(new T.Vector2(x/w*2-1,1-y/H*2),cam);const p=raio.ray.intersectPlane(solo,new T.Vector3());if(!p)return;const u=cenas[0].userData,q=Math.floor((p.x+u.LX/2)/u.cx),r=Math.floor((p.z+u.LZ/2)/u.cz);
  if(q<0||r<0||q>4||r>4)return;S.sel=r*5+q;marcar(0);marcar(1);painel();if(S.vista==='peso')enquadra();pedir()}
const cb=$('cort'),poeX=x=>{S.x=Math.max(.02,Math.min(.98,x));cortina();pedir()};
cb.addEventListener('pointerdown',e=>{cb.setPointerCapture(e.pointerId);sweep++});
cb.addEventListener('pointermove',e=>{if(!cb.hasPointerCapture(e.pointerId))return;const b=$('palco').getBoundingClientRect();poeX((e.clientX-b.left)/b.width)});
cb.addEventListener('keydown',e=>{const k={ArrowLeft:-.05,ArrowRight:.05}[e.key];if(k){e.preventDefault();sweep++;poeX(S.x+k)}});
function varrer(){if(calmo||S.modo==='dois')return;const id=++sweep,t0=performance.now(),x0=S.x;(function f(){if(sweep!==id)return;const t=(performance.now()-t0)/2000;if(t>=1){poeX(.5);return}poeX(t<.4?x0+(.9-x0)*(t/.4):t<.8?.9-.8*(t-.4)/.4:.1+.4*(t-.8)/.2);requestAnimationFrame(f)})()}

// ---------- interface ----------
function dica(t){clearTimeout(tD);$('dica').textContent=t;$('dica').hidden=!t;if(t)tD=setTimeout(()=>$('dica').hidden=true,6000)}
const el=(t,txt,o={})=>{const e=document.createElement(t);if(txt!=null)e.textContent=txt;Object.assign(e,o);return e};
const liga=(b,v)=>$(b).setAttribute('aria-pressed',String(v));
function chips(){['A','B'].forEach((x,k)=>{const l=S.L[k],b=$('ch'+x);b.replaceChildren(el('b',nomeE(l.e)),el('span',F[l.f].n+L3(' · mudar',' · change',' · cambiar')));b.setAttribute('aria-label',L3(`Lado ${k?'direito':'esquerdo'}: ${nomeE(l.e)}, ${F[l.f].n}. Mudar`,`${k?'Right':'Left'} side: ${nomeE(l.e)}, ${F[l.f].n}. Change`,`Lado ${k?'derecho':'izquierdo'}: ${nomeE(l.e)}, ${F[l.f].n}. Cambiar`))});
  $('lugar').innerHTML='<svg width="18" height="22" viewBox="0 0 18 22" fill="#ffd034" aria-hidden="true"><path fill-rule="evenodd" d="M9 0a9 9 0 0 0-9 9c0 6 9 13 9 13s9-7 9-13a9 9 0 0 0-9-9Zm0 12.500a3.500 3.500 0 1 1 0-7 3.500 3.500 0 0 1 0 7Z"/></svg>';$('lugar').append(D[S.p].nome)}
const OPS=[['Muito menos','menos de um quarto'],['Menos','de um quarto a 80%'],['Parecido','de 80% a 125%'],['Mais','acima de 125%']];
const faixa=(a,b)=>{const q=b/a;return q<.25?0:q<.8?1:q<=1.25?2:3};
const pesa=(b,v)=>L3(`${kgt(b)} de biomassa seca, o peso de ${v} vacas Nelore`,`${kgt(b)} of dry biomass, the weight of ${v} Nelore cows`,`${kgt(b)} de biomasa seca, el peso de ${v} vacas Nelore`),pesaC=c=>L3(`${kgt(c)} são carbono`,`${kgt(c)} of it is carbon`,`${kgt(c)} son carbono`);
function painel(){const B=$('base'),[a,b]=S.L.map(l=>val(l));
  if(!mostrado&&a>0&&b!=null){B.replaceChildren(el('h1','Quanto carbono o lado direito tem, comparado ao esquerdo?'));const g=el('div',null,{className:'ops'});OPS.forEach(([t,s],i)=>{const x=el('button',t);x.append(el('small',s));x.onclick=()=>palpite(i);g.append(x)});const v=el('button','Mostrar sem palpitar',{className:'link'});v.onclick=()=>palpite(null);B.append(g,v);return}
  const mx=Math.max(a||0,b||0)||1,g=el('div',null,{className:'vals'}),ha=haPix();
  [a,b].forEach((v,k)=>{const l=S.L[k],c=el('div',null,{id:k?'vB':'vA'}),cl=l.e?D[S.p].d['cls_'+l.e][S.sel]:null;
    const n=el('div',v==null?'Sem valor aqui':fmt(v),{className:'n'+(v==null?' vz':'')});if(v!=null)n.append(el('small','t C/ha'));
    const br=el('div',null,{className:'bar'}),i=el('i');i.style.width=(v||0)/mx*100+'%';br.append(i);c.append(n,br);
    if(v==null)c.append(el('p',F[l.f].n+L3(' não cobre este pixel',' does not cover this pixel',' no cubre este píxel')));
    else if(S.vista==='peso'){const bio=v*ha/.47;c.append(el('p',bio?pesa(bio,fmt(bio/.45,2)):'Nada para pesar'));if(bio)c.append(el('p',pesaC(v*ha)))}
    else {c.append(el('p',massa(v*ha)+L3(' neste pixel',' in this pixel',' en este píxel')));if(cl!=null)c.append(el('p',L3('Cobertura: ','Land cover: ','Cobertura: ')+(CLS[cl]?TR(CLS[cl]):L3('classe ','class ','clase ')+cl)))}
    g.append(c)});
  const f=el('p',null,{id:'frase'}),[x,y]=S.L;let t;
  if(mostrado&&mostrado.o!=null&&mostrado.i===S.sel)f.append(el('b',mostrado.ok?L3('Acertou. ','Correct. ','Acertó. '):L3('Era ','It was ','Era ')+`“${TR(OPS[mostrado.c][0]).toLowerCase()}”. `));
  if(a==null||b==null)t='Escolha outro pixel, ano ou mapa para comparar.';
  else if(x.f===y.f&&x.e===y.e)t='Os dois lados estão iguais. Toque num deles para mudar.';
  else if(x.f===y.f)t='É o mesmo mapa em dois anos: mostra o tempo, com a oscilação do próprio mapa.';
  else if(x.e===y.e)t='É o mesmo ano em dois mapas: mostra o quanto eles discordam, não uma mudança.';
  else t='São mapas diferentes: a diferença mistura mudança real e método.';
  if(NOTA[S.p]&&S.sel===12&&x.f==='qcn'&&y.f==='integrado'&&y.e===2025)t=NOTA[S.p];
  f.append(TR(t));const oq=x.f==='qcn'?y:y.f==='qcn'?x:null,u=oq&&oq.f!=='qcn'&&oq.e&&QTAB(D[S.p]['d']['cls_'+oq.e][S.sel],D[S.p].bioma);if(u)f.append(' '+L3(`Aqui a QCN mostra a vegetação original. Para ${u[0]}, a tabela do 4º Inventário dá ${fmt(u[1])} t C/ha acima do solo.`,`Here QCN shows the original vegetation. For ${u[0]}, the 4th Inventory table gives ${fmt(u[1])} t C/ha above the ground.`,`Aquí la QCN muestra la vegetación original. Para ${u[0]}, la tabla del 4.º Inventario da ${fmt(u[1])} t C/ha sobre el suelo.`));B.replaceChildren(g,f)}
// valores por uso e bioma, os mesmos da página Comparação (integ_58)
function QTAB(c,b){const i=['Amazônia','Caatinga','Cerrado','Mata Atlântica','Pampa','Pantanal'].indexOf(b),T=[[[15],L3('pastagem','pasture','pastura'),[3.85,null,2.91,2.6,2.91,2.91]],[[39,40,41,62],L3('lavoura anual','annual crops','cultivo anual'),[null,null,5,3.83,5,5]],[[35,46,47,48],L3('lavoura perene','perennial crops','cultivo perenne'),[9.32,15.4,21,15.27,21,21]]].find(t=>t[0].includes(c));return T&&T[2][i]?[T[1],T[2][i]]:null}
function palpite(o){const[a,b]=S.L.map(l=>val(l)),c=faixa(a,b);mostrado={o,c,ok:o===c,i:S.sel};if(o!=null){resp[S.p]=o===c?1:0;try{localStorage.setItem('carboncal:massa-volume-new:v1',JSON.stringify(resp))}catch(_){}}painel();dica('Arraste a cortina. Toque num pixel para ler outro valor.');varrer()}
let volta=null;
function abre(id){volta=document.activeElement;$(id).hidden=false;$(id).querySelector('section').scrollTop=0;$(id).querySelector('[data-x]').focus({preventScroll:true})}
function fecha(){let ab=false;document.querySelectorAll('.folha').forEach(f=>{ab=ab||!f.hidden;f.hidden=true});if(ab&&volta)volta.focus({preventScroll:true})}
document.querySelectorAll('.folha').forEach(f=>f.addEventListener('click',e=>{if(e.target===f||e.target.closest('[data-x]'))fecha()}));
addEventListener('keydown',e=>{if(e.key==='Escape')fecha()});
function seletor(rolar){const k=S.ed,l=S.L[k];$('tSel').textContent=k?'Lado direito':'Lado esquerdo';
  const N=$('anos'),pos=N.scrollLeft,vs=EPOCAS.map(e=>F[l.f].a.includes(e)?val({f:l.f,e}):null),mx=Math.max(...vs.map(v=>v||0),.001);N.replaceChildren();
  EPOCAS.forEach((e,i)=>{const tem=F[l.f].a.includes(e),b=el('button',null,{className:'ano'+(e?'':' longo')+(tem?'':' fora')});b.setAttribute('aria-pressed',String(l.e===e));
    if(mostrado&&vs[i]!=null){const h=el('i');h.style.height=Math.max(2,vs[i]/mx*38)+'px';b.append(h)}b.append(nomeE(e));
    b.onclick=()=>{const de=l.f;l.e=e;if(!tem){const op=Object.keys(F).filter(f=>F[f].a.includes(e));l.f=op.find(f=>val({f,e})!=null)||op[0]}msg=de!==l.f?L3(`${F[de].n} não tem ${e||'essa época'}. Mudei para ${F[l.f].n}.`,`${F[de].n} has no map for ${e||'that period'}. Switched to ${F[l.f].n}.`,`${F[de].n} no tiene ${e||'esa época'}. Cambié a ${F[l.f].n}.`):'';muda(k)};N.append(b)});
  N.scrollLeft=pos;if(rolar){const p=N.querySelector('[aria-pressed=true]');N.scrollLeft=p.offsetLeft-N.offsetLeft-120}
  const G=$('fontes');G.replaceChildren();Object.entries(F).forEach(([f,o])=>{const tem=o.a.includes(l.e),q=l.e||2025,alvo=tem?l.e:o.a.reduce((m,y)=>Math.abs(y-q)<Math.abs(m-q)?y:m),v=val({f,e:alvo}),b=el('button',o.n,{className:'f'+(tem?'':' fora')});b.setAttribute('aria-pressed',String(l.f===f));b.append(el('small',v==null?'não cobre este pixel':tem?o.r:L3('vai para ','goes to ','va a ')+(alvo||L3('antes','“before”','“antes”'))));
    b.onclick=()=>{l.f=f;l.e=alvo;msg=tem?'':L3(`${o.n} é ${alvo?'de '+alvo:'de antes das grandes conversões'}. Levei você para lá.`,`${o.n} is from ${alvo||'before the large conversions'}. We took you there.`,`${o.n} es de ${alvo||'antes de las grandes conversiones'}. Lo llevamos hasta ahí.`);muda(k,1)};G.append(b)});
  $('aviso').textContent=msg}
const ATALHOS=[['Antes × agora',['qcn',0],['integrado',2025]],['Nossa série',['integrado',2013],['integrado',2025]],['Mesmo ano, outro mapa',['integrado',2020],['esa',2020]]];
ATALHOS.forEach(([n,...v])=>{const b=el('button',n);b.onclick=()=>{S.L=v.map(([f,e])=>({f,e}));msg='';atualiza();fecha()};$('atalhos').append(b)});
{const p=el('button','Passar os anos, 2013 a 2025');p.onclick=()=>{fecha();passar()};$('atalhos').append(p)}
function muda(k,rolar){montar(k);marcar(1-k);if(S.vista==='peso')enquadra();chips();painel();seletor(rolar)}
function atualiza(){montar(0);montar(1);marcar(0);chips();painel();pedir()}
function passar(){const id=++toca;if(!mostrado)mostrado={o:null};if(S.vista==='peso')vista('alto');S.L=[{f:'integrado',e:2013},{f:'integrado',e:2013}];S.modo='cortina';liga('bModo',false);poeX(.3);atualiza();dica('À esquerda, 2013 parado. À direita, o tempo passa.');
  (function f(){if(toca!==id||S.L[1].e>=2025)return;setTimeout(()=>{if(toca!==id)return;S.L[1].e++;montar(1);marcar(0);chips();painel();f()},1000)})()}

['chA','chB'].forEach((i,k)=>$(i).onclick=()=>{toca++;S.ed=k;msg='';abre('fSel');seletor(1)});
$('info').onclick=()=>abre('fInfo');$('lugar').onclick=()=>{mapa();abre('fMapa')};
function mapa(){const im=$('mapa').querySelector('img');if(!im.src)im.src=im.dataset.src;const M=$('mapa'),L=$('lista');M.querySelectorAll('button').forEach(b=>b.remove());L.replaceChildren();IDS.forEach(id=>{const p=D[id];for(const z of[0,1]){const b=el('button',z?p.nome:null);b.setAttribute('aria-pressed',String(id===S.p));if(z)b.append(el('small',id in resp?(resp[id]?'você acertou':'já palpitou'):p.bioma));else{b.setAttribute('aria-label',p.nome);b.className=id in resp?'ok':'';b.style.left=(p.lon+74.2)/39.6*100+'%';b.style.top=(5.5-p.lat)/39.5*100+'%'}b.onclick=()=>{fecha();ir(id)};(z?L:M).append(b)}})}
function ir(id){toca++;sweep++;S.p=id;S.sel=12;S.x=.5;S.L=[{f:'qcn',e:0},{f:'integrado',e:2025}];if(S.vista!=='alto')vista('alto',1);mostrado=null;atualiza();cortina();voo=null;O.t.set(0,0,0);O.d=1000;O.el=1.45;O.az=.1;voar(padrao,1900);dica('Olhe os dois lados antes de palpitar.')}
function vista(v,seco){const ant=S.vista;if(v==='peso'&&ant!=='peso')modoAnt=S.modo;const de=poses();S.vista=v;liga('bPe',v==='pe');liga('bPeso',v==='peso');$('andar').hidden=v!=='pe';$('palco').classList.toggle('pe',v==='pe');andando=false;
  if(v==='peso'){S.modo='dois';if(!mostrado)mostrado={o:null}}else if(ant==='peso')S.modo=modoAnt;liga('bModo',S.modo==='dois');cortina();marcar(0);marcar(1);if(seco)return;painel();
  if(v==='peso')enquadra();else if(v==='pe'){A.x=0;A.z=26;A.yaw=0;A.pit=.12}else padrao();
  voo=calmo?null:{de,t0:performance.now(),ms:900,at:de};pedir();
  dica(v==='pe'?'Arraste para olhar em volta.':v==='peso'?'Toras: a biomassa seca do pixel. Bloco preto: só o carbono que há nela.':'')}
$('bPe').onclick=()=>vista(S.vista==='pe'?'alto':'pe');$('bPeso').onclick=()=>vista(S.vista==='peso'?'alto':'peso');
$('bModo').onclick=()=>{S.modo=S.modo==='dois'?'cortina':'dois';liga('bModo',S.modo==='dois');cortina();if(S.vista==='alto')voar(padrao);pedir()};
const an=$('andar'),para=()=>{andando=false};
an.onpointerdown=e=>{an.setPointerCapture(e.pointerId);andando=true;antes=performance.now();dica('');pedir()};an.onpointerup=an.onpointercancel=para;an.oncontextmenu=e=>e.preventDefault();
an.onkeydown=e=>{if(!e.repeat&&(e.key===' '||e.key==='Enter')){andando=true;antes=performance.now();pedir()}};an.onkeyup=an.onblur=para;

try{R=new T.WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance'});R.setPixelRatio(Math.min(devicePixelRatio||1,1.75));R.shadowMap.enabled=true;R.shadowMap.autoUpdate=false;R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.1;cam=new T.PerspectiveCamera(45,1,.3,2600)}catch(e){R=null}
const ro=new ResizeObserver(tam);ro.observe($('palco'));tam();
// lugar, pixel e mapas escolhidos voltam depois da troca de idioma
MBI18N.antes=()=>sessionStorage.setItem('carboncal:massa-volume',JSON.stringify([S.p,S.sel,S.L,mostrado]));
let guardado=null;try{guardado=JSON.parse(sessionStorage.getItem('carboncal:massa-volume'));sessionStorage.removeItem('carboncal:massa-volume')}catch(_){}
fita.onload=fita.onerror=()=>{if(guardado&&D[guardado[0]]){ir(guardado[0]);[,S.sel,S.L,mostrado]=guardado;atualiza()}else ir(S.p);if(!R)dica('Este navegador não abriu o 3D. Os valores continuam funcionando.')};fita.src="landsat.jpg";

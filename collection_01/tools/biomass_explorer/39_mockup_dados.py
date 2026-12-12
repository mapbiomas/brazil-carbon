"""Painel da página principal: números e mapas de UMA etapa da v1.
Uso: python 39_mockup_dados.py base|ft01|ft02|ft03 <pasta painel> <pasta integracao_v1> [--conferir]
Os mapas do painel que não têm par na etapa (BAP) são apagados: a página avisa que estão em processamento.
Só grava com os 13 anos da MESMA etapa. --conferir: só lê o que existe e mostra os totais."""
import sys,os,pandas as pd
R=sys.argv[3]; F=R+'/figuras/estatisticas_explorador_fontes/'
et,out=sys.argv[1:3]; A=range(2013,2026); arq={a:f'{F}explorador_fontes_{et}_{a}.csv' for a in A}
tem=[a for a in A if os.path.exists(arq[a])]; print(et,'anos prontos:',tem)
if len(tem)<13 and '--conferir' not in sys.argv: sys.exit('PARADO: série incompleta, nada gravado')
L=[]
for a in tem:
    x=pd.read_csv(arq[a]); assert set(x.ano)=={a} and set(x.etapa)=={et},(a,'ano ou etapa trocados'); L.append(x)
d=pd.concat(L); d['bioma']=d.bioma.replace('fora','Fora dos biomas'); d=d.rename(columns={'uf_sigla':'uf','area_valor_ha':'area_com_valor_ha'})
V=['area_ha','area_com_valor_ha','carbono_tC']; K=['ano','bioma','uf','classe_c11']
t=d.groupby(K,as_index=False)[V].sum(); b=d[d.bap==1].copy(); b['zona']=b.bioma.map(lambda x:'Pantanal' if x=='Pantanal' else 'Planalto'); b=b.groupby(['ano','zona','bioma','uf','classe_c11'],as_index=False)[V].sum()
print((t.groupby('ano')[V].sum()/[1e6,1e6,1e9]).round(3)); print('BAP',(b.groupby('ano')[V].sum()/[1e6,1e6,1e9]).round(4).to_string()); print((t[t.ano==2025].groupby('bioma').carbono_tC.sum()/1e9).round(4).to_string()); print('classes',sorted(t.classe_c11.unique()),'bap',sorted(d.bap.unique()),'ufs',t.uf.nunique())
if '--conferir' not in sys.argv:
    t.round(1).to_csv(out+'/dados.csv',index=False); b.round(1).to_csv(out+'/dados_bap.csv',index=False); print('GRAVADO',len(t),len(b))

    # mapas: miniaturas da mesma etapa, na paleta oficial, sem as ilhas oceânicas; branco = sem valor
    import json,re,numpy as np
    from PIL import Image
    from scipy import ndimage
    h=lambda s:np.array([[int(x[k:k+2],16) for k in (0,2,4)] for x in s.split()])
    O=h('d9d9d4 fdf0c3 f3e684 d5e343 9ed037 5bbf3d 26b666 059f80 048f8b 037987 02617c 024569 1b2f5b'); N=h('D9D9D4 FFF5B8 F3DF7E D6D27A B2C47F 98B98D 7FA99B 5F9590 40807F 2C6A70 2C5A63 2F444A 3B332E')
    P=f'{R}/figuras/explorador_mapas/integrado_beta_v1_0_{et}/'; tam={}
    for rec in sorted({x.rsplit('_',1)[0] for x in os.listdir(P)}):
        Q=[np.array(Image.open(f'{P}{rec}_{a}.png').convert('RGBA')) for a in A]; m=np.any([q[...,3]>127 for q in Q],0)
        c,n=ndimage.label(m,np.ones((3,3))); z=ndimage.sum(m,c,range(1,n+1)); m=np.isin(c,[i+1 for i in range(n) if z[i]>.01*z.max()]); ys,xs=np.where(m); s=slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1); fr=[]
        for q in Q:
            k=np.abs(q[...,None,:3].astype(int)-O).max(-1); ok=k.min(-1)<=6; q=q.copy(); q[...,:3]=np.where(ok[...,None],N[k.argmin(-1)],q[...,:3]); v=m&(q[...,3]>127); q[...,3]=np.where(v,255,0); q[~v]=0; fr.append(q[s])
        tam[rec]=[fr[0].shape[1],fr[0].shape[0]]; Image.fromarray(np.concatenate(fr)).save(f'{out}/mapas/{rec}.webp',lossless=True,quality=80,method=4)
    p=out+'/../index.html'; h_=open(p,encoding='utf8').read()
    # a página diz qual etapa é: troca o aviso do topo e a fonte dos PNGs e GIFs
    AV={'base':'versão bruta, ainda sem os filtros que preenchem falhas. Serão trocados pela versão final quando ela ficar pronta.',
        'ft01':'com o filtro temporal (FT01). Os filtros FT02 e FT03, que completam o mapa, estão em processamento; esta página será atualizada quando ficarem prontos.',
        'ft02':'com os filtros temporal (FT01) e espacial (FT02). O FT03, que completa o mapa, está em processamento.',
        'ft03':'versão completa, com os três filtros. Números preliminares, sujeitos a revisão.'}
    FO={'base':'v1 bruta, sem filtros','ft01':'v1 com filtro temporal','ft02':'v1 com filtros temporal e espacial','ft03':'v1 completa, com os três filtros'}
    h_,n1=re.subn(r'(Números e mapas da integração v1, ).*?(</p>)',lambda m:m[1]+AV[et]+m[2],h_,count=1)
    h_,n2=re.subn(r"(FONTE='MapBiomas Carbono, Coleção 1 \(beta\), ).*?(\. Carbono vivo)",lambda m:m[1]+FO[et]+m[2],h_,count=1); assert n1==n2==1
    i=h_.index('/*TAM*/')+7; j=h_.index('/*FIM*/'); velho=json.loads(h_[i:j])
    for r in velho:
        if r.split('_')[0] in ('florestas','herbaceas','pastagem','agricultura'): tam[r]=velho[r]
    for f in os.listdir(out+'/mapas'):
        if f[:-5] not in tam: os.remove(out+'/mapas/'+f); print('sem par, apagado',f)
    open(p,'w',encoding='utf8',newline='\n').write(h_[:i]+json.dumps(tam,separators=(',',':'))+h_[j:]); print('mapas',len(tam),{r:t for r,t in tam.items() if max(t)<520})
    # faixa do topo: etapa e data dos dados nas páginas que usam a v1 (a página principal, Herbáceas, Pastagem e Agricultura leem painel/)
    import datetime
    q=out+'/../topo.js'; s=open(q,encoding='utf8').read(); hoje=datetime.date.today().strftime('%d/%m/%Y')
    V={'base':'integração v1 sem filtros','ft01':'integração v1 com o filtro FT01; FT02 e FT03 em processamento','ft02':'integração v1 com os filtros FT01 e FT02; FT03 em processamento','ft03':'integração v1 completa, com os três filtros'}
    s,n3=re.subn(r'var V1 = ".*?";',f'var V1 = "{V[et]}";',s); assert n3==1
    for pg in ('explorador','herbaceas','pastagem-lapig','agricultura'):
        s,k=re.subn(rf'("{pg}": \[")[\d/]*(")',lambda m:m[1]+hoje+m[2],s); assert k==1,pg
    open(q,'w',encoding='utf8',newline='\n').write(s)

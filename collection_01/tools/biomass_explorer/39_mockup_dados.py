"""Painel da página principal: números e mapas de UMA etapa da v1.
Uso: python 39_mockup_dados.py base|ft01|ft02|ft03 <pasta painel> <pasta integracao_v1> [--conferir] [--so=uf-ES,uf-PE]
Os mapas do painel que não têm par na etapa são apagados. painel/tema: em cada pixel, grupo predominante x 16 + faixa da legenda do carbono só desse grupo (integ_48);
com isso a página monta o mapa de cada guia; painel/mapas/<grupo>_<recorte>: o mesmo, já pronto, para as páginas Herbáceas, Pastagem e Agricultura.
dados_terr.csv: territórios especiais (integ_37), uma linha por território; um pixel entra em todos os territórios em que está.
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
    BIT={'aml':1,'mat':2,'ama':4,'lma':8,'sem':16}; M=[]
    for a in A:
        x=pd.read_csv(f'{R}/figuras/estatisticas_municipios_territorios/mun_terr_{et}_{a}.csv'); assert set(x.ano)=={a} and set(x.etapa)=={et}; x['bioma']=x.bioma.replace('fora','Fora dos biomas')
        M+=[x[x.terr&v>0].rename(columns={'area_valor_ha':'area_com_valor_ha'}).assign(territorio=k).groupby(['ano','territorio','bioma','uf','classe_c11'],as_index=False)[V].sum() for k,v in BIT.items()]
    pd.concat(M).round(1).to_csv(out+'/dados_terr.csv',index=False); print('territórios',sum(map(len,M)))

    # mapas: miniaturas da mesma etapa, na paleta oficial, sem as ilhas oceânicas; branco = sem valor
    import json,re,numpy as np
    from PIL import Image
    from scipy import ndimage
    h=lambda s:np.array([[int(x[k:k+2],16) for k in (0,2,4)] for x in s.split()])
    O=h('d9d9d4 fdf0c3 f3e684 d5e343 9ed037 5bbf3d 26b666 059f80 048f8b 037987 02617c 024569 1b2f5b'); N=h('D9D9D4 FFF5B8 F3DF7E D6D27A B2C47F 98B98D 7FA99B 5F9590 40807F 2C6A70 2C5A63 2F444A 3B332E')
    P=f'{R}/figuras/explorador_mapas/integrado_beta_v1_0_{et}/'; C=f'{R}/figuras/explorador_mapas/tema_codigo/'; tam={}; os.makedirs(out+'/tema',exist_ok=True)
    GU={'herbaceas':2,'pastagem':3,'agricultura':4}
    so=next((x[5:].split(',') for x in sys.argv if x.startswith('--so=')),None)   # refaz só estes recortes; os outros ficam como estão
    if so: tam={r:list(Image.open(f'{out}/mapas/{r}.webp').size) for r in sorted({x.rsplit('_',1)[0] for x in os.listdir(P)}-set(so))}; tam={r:[w,h_//13] for r,(w,h_) in tam.items()}
    for rec in sorted({x.rsplit('_',1)[0] for x in os.listdir(P)}&set(so or [x.rsplit('_',1)[0] for x in os.listdir(P)])):
        Q=[np.array(Image.open(f'{P}{rec}_{a}.png').convert('RGBA')) for a in A]; m=np.any([q[...,3]>127 for q in Q],0)
        c,n=ndimage.label(m,np.ones((3,3))); z=ndimage.sum(m,c,range(1,n+1)); m=np.isin(c,[i+1 for i in range(n) if z[i]>(.0002 if rec[:3]=='lma' else .01)*z.max()]); ys,xs=np.where(m); s=slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1); fr=[]
        for q in Q:
            k=np.abs(q[...,None,:3].astype(int)-O).max(-1); ok=k.min(-1)<=6; q=q.copy(); q[...,:3]=np.where(ok[...,None],N[k.argmin(-1)],q[...,:3]); v=m&(q[...,3]>127); q[...,3]=np.where(v,255,0); q[~v]=0; fr.append(q[s])
        tam[rec]=[fr[0].shape[1],fr[0].shape[0]]; Image.fromarray(np.concatenate(fr)).save(f'{out}/mapas/{rec}.webp',lossless=True,quality=80,method=4)
        co=[]
        for a,q in zip(A,Q):
            x=np.array(Image.open(f'{C}{rec}_{a}.png').convert('RGB'))[...,0]; assert x.shape==q.shape[:2] and (x//16).max()<=4 and (x%16).max()<=13,(rec,a,x.shape,q.shape); x=x[s].copy()
            for j in range(1,5):                       # poucas células sem valor na origem: repetem a célula mais próxima do mesmo grupo
                f,ok=(x//16==j)&(x%16==0)&m[s],(x//16==j)&(x%16>0)
                if f.any() and ok.any(): i=ndimage.distance_transform_edt(~ok,return_distances=False,return_indices=True); x[f]=x[i[0][f],i[1][f]]
            co.append(x)
        k=np.concatenate(co); Image.fromarray(np.dstack([k]*3)).save(f'{out}/tema/{rec}.webp',lossless=True,quality=80,method=4)
        if len(rec)==2 or rec=='bap':
            f_=np.concatenate(fr); lin=np.abs(f_[...,None,:3].astype(int)-N).max(-1).min(-1)>0
            for g,j in GU.items():
                v=(k//16==j)&(k%16>0); z=np.zeros_like(f_); z[v,:3]=N[k[v]%16-1]; z[v,3]=255; z[lin]=(42,33,25,255); z[f_[...,3]==0]=0; Image.fromarray(z).save(f'{out}/mapas/{g}_{rec}.webp',lossless=True,quality=80,method=4,exact=True)
    p=out+'/../index.html'; h_=open(p,encoding='utf8').read()
    # a página diz qual etapa é: troca o aviso do topo e a fonte dos PNGs e GIFs
    AV={'base':'versão bruta, ainda sem os filtros que preenchem falhas. Serão trocados pela versão final quando ela ficar pronta.',
        'ft01':'com o filtro temporal (FT01). Os filtros FT02 e FT03, que completam o mapa, estão em processamento; esta página será atualizada quando ficarem prontos.',
        'ft02':'com os filtros temporal (FT01) e espacial (FT02). O FT03, que completa o mapa, está em processamento.',
        'ft03':'versão completa, com os três filtros. Números preliminares, sujeitos a revisão.'}
    FO={'base':'v1 bruta, sem filtros','ft01':'v1 com filtro temporal','ft02':'v1 com filtros temporal e espacial','ft03':'v1 completa, com os três filtros'}
    h_,n1=re.subn(r'(Números e mapas da integração v1, ).*?(</p>)',lambda m:m[1]+AV[et]+m[2],h_,count=1)
    h_,n2=re.subn(r"(FONTE='MapBiomas Carbono, Coleção 1 \(beta\), ).*?(\. Carbono vivo)",lambda m:m[1]+FO[et]+m[2],h_,count=1); assert n1==n2==1
    i=h_.index('/*TAM*/')+7; j=h_.index('/*FIM*/')
    for f in os.listdir(out+'/mapas'):
        if f[:-5] not in tam and f.split('_')[0] not in GU: os.remove(out+'/mapas/'+f); print('sem par, apagado',f)
    open(p,'w',encoding='utf8',newline='\n').write(h_[:i]+json.dumps(tam,separators=(',',':'))+h_[j:]); print('mapas',len(tam),{r:t for r,t in tam.items() if max(t)<520})
    # faixa do topo: etapa e data dos dados nas páginas que usam a v1 (a página principal, Herbáceas, Pastagem e Agricultura leem painel/)
    import datetime
    q=out+'/../topo.js'; s=open(q,encoding='utf8').read(); hoje=datetime.date.today().strftime('%d/%m/%Y')
    V={'base':'integração v1 sem filtros','ft01':'integração v1 com o filtro FT01; FT02 e FT03 em processamento','ft02':'integração v1 com os filtros FT01 e FT02; FT03 em processamento','ft03':'integração v1 completa, com os três filtros'}
    s,n3=re.subn(r'var V1 = ".*?";',f'var V1 = "{V[et]}";',s); assert n3==1
    for pg in ('explorador','herbaceas','pastagem-lapig','agricultura'):
        s,k=re.subn(rf'("{pg}": \[")[\d/]*(")',lambda m:m[1]+hoje+m[2],s); assert k==1,pg
    open(q,'w',encoding='utf8',newline='\n').write(s)

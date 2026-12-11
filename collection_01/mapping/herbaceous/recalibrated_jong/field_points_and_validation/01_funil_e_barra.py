import json,re,numpy as np,pandas as pd,sys
from scipy.cluster.hierarchy import fcluster,linkage
from scipy import stats
import statsmodels.formula.api as smf
import os
D=os.path.dirname(os.path.abspath(__file__))
W=os.path.join(D,'..','01_dados','restrito','')
O=os.path.join(D,'..','03_saidas','')
js=open(W+'dados.js').read(); o=json.loads(js[js.index('{'):js.rindex('}')+1])
P=pd.DataFrame(o['pontos'],columns=o['campos'])
A=pd.read_csv(W+'avaliacao.csv')[['id','aval','motivo']]
P=P.merge(A,on='id',how='left')
P['ln']=np.log(P.bio)
txt=(P.metodo.fillna('')+' '+P.obs.fillna('')+' '+P.sitio.fillna('')).str.lower()
# ---- funil de filtros
f={}
f['0 base']=pd.Series(True,index=P.index)
f['1 avaliação ≠ inválido']=P.aval.ne('invalido')
f['2 em pé, sem serapilheira (fora CAFE carga de combustível)']=~P.fonte.str.contains('CAFE_CAMPOS')
pq=['CAA_ALVES2013_SOBRAL','CAA_PEREIRAFILHO2007_SOBRAL','CHIARI_2014_TOMBADOR','PAN_CRISPIM2017_COT107_VAZANTE','PAN_CRISPIM2021_CT114_NHUMIRIM','PAN_SANTOS2002_BP27_NHUMIRIM']
f['3 coordenada de parcela (não sede/parque)']=~P.fonte.isin(pq)&~txt.str.contains('coordenada aproximada do parque')
f['4 mês conhecido']=P.mes.notna()
f['5 tratamento sem adubo/corte']=~txt.str.contains('adub|fertiliz|roçad|ceifa|nitrog')
f['6 classe MapBiomas campo/savana/úmido (11,12,4)']=P.classe.isin([11,12,4])
keep=pd.Series(True,index=P.index); rows=[]
for k,m in f.items():
    keep&=m; s=P[keep]
    rows.append(dict(filtro=k,medicoes=len(s),sitios=s.sitio_id.nunique(),**{b:(s.bioma==b).sum() for b in sorted(P.bioma.unique())}))
fun=pd.DataFrame(rows); fun.to_csv(O+'funil.csv',index=False); print(fun.to_string(index=False))
S=P[keep].copy(); S['duv']=S.aval.eq('duvidoso')
# grupos 150 km
def grupos(df):
    st=df.groupby('sitio_id')[['lat','lon']].first()
    R=6371;la=np.radians(st.lat.values);lo=np.radians(st.lon.values)
    from scipy.spatial.distance import pdist
    xyz=np.c_[np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]
    d=2*R*np.arcsin(np.clip(pdist(xyz)/2,0,1))
    g=fcluster(linkage(d,'single'),150,'distance'); return df.sitio_id.map(dict(zip(st.index,g)))
S['g']=grupos(S)
# unidade = mediana por pixel-mês (aprox: sítio × ano × mês)
U=S.groupby(['sitio_id','ano','mes'],as_index=False).agg(bioma=('bioma','first'),fis=('fisionomia','first'),classe=('classe','first'),g=('g','first'),ln=('ln','median'),v02=('v0_2','median'),v01=('v0_1','median'),n=('ln','size'))
U['fis']=U.fis.fillna('').replace('', 'sem info')
print('\nunidades pixel-mês:',len(U),'grupos:',U.g.nunique())
# ---- barra a superar: validação por grupo de 150 km
def lgo(pred_fun):
    out=np.full(len(U),np.nan)
    for g in U.g.unique():
        te=U.g==g; out[te]=pred_fun(U[~te],U[te])
    return out
def m_bioma(tr,te):
    mu=tr.groupby('bioma').ln.mean(); return te.bioma.map(mu).fillna(tr.ln.mean()).values
def m_bioma_classe(tr,te):
    mu=tr.groupby(['bioma','classe']).ln.mean(); k=list(zip(te.bioma,te.classe))
    b=m_bioma(tr,te); return np.array([mu.get(kk,bb) for kk,bb in zip(k,b)])
res=[]
for nome,pr in [('média do bioma (nulo)',lgo(m_bioma)),('média bioma×classe MapBiomas',lgo(m_bioma_classe)),('v0_2 atual',np.log(U.v02)),('v0_1 Eliana original (réplica)',np.log(U.v01))]:
    e=U.ln-pr; ok=np.isfinite(e)
    for b in ['todos']+sorted(U.bioma.unique()):
        m=ok&((U.bioma==b) if b!='todos' else True)
        if m.sum()<3: continue
        res.append(dict(modelo=nome,bioma=b,n=int(m.sum()),vies_ln=round(e[m].mean(),2),fator_tipico=round(float(np.exp(np.sqrt((e[m]**2).mean()))),2),r_spearman=round(stats.spearmanr(U.ln[m],pr[m]).correlation,2)))
R=pd.DataFrame(res); R.to_csv(O+'barra.csv',index=False); print(R.to_string(index=False))
U.to_csv(O+'unidades.csv',index=False)
# ---- Cerrado: variância por fisionomia dentro do bioma (nossa base)
C=U[U.bioma=='Cerrado']
print('\nfisionomias Cerrado (nossa base):'); print(C.groupby('fis').ln.agg(['size','mean','std']).round(2).to_string())

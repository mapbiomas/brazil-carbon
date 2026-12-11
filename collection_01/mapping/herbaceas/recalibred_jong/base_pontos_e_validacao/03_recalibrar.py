"""Recalibração da equação da Eliana a partir da extração mensal do GEE.
Entrada: 01_dados/restrito/extracao_mensal_86.csv (export do gee/01_extrair_mensal_pontos.js)
         03_saidas/unidades.csv (campo por pixel-mês, grupos de 150 km)
Critério pré-registrado (não mudar depois de ver o resultado):
  a versão nova precisa ter fator típico menor que o nulo (média do bioma) e
  Spearman > 0 dentro do bioma, na validação deixando um grupo de 150 km de fora.
Candidatos:
  E0  Eliana original, sem teto (bio_eliana do GEE)
  E1  termos espectrais originais fixos + intercepto por bioma (+ Duan)
  E2  idem, intercepto por bioma × gsyn
  N0  média do bioma (nulo);  N1 média por bioma × gsyn (nulo com tipo de campo)
Filtros aplicados: janela == 0, n_cenas >= 1, pureza >= 8/9.  Sensibilidade: pureza_c4, janela 1.
"""
import os,numpy as np,pandas as pd
from scipy import stats
D=os.path.dirname(os.path.abspath(__file__))
X=pd.read_csv(os.path.join(D,'..','01_dados','restrito','extracao_mensal_86.csv'))
U=pd.read_csv(os.path.join(D,'..','03_saidas','unidades.csv'))
U['uid']=['U%03d'%i for i in range(len(U))]
d=U.merge(X[['uid','bio_eliana','red','swir1','swir2','n_cenas','janela','pureza','pureza_c4','gsyn']],on='uid')
def roda(d,rot):
    d=d.copy(); d['espec']=26.1616*d.red+21.6240*d.swir1-48.9521*d.swir2
    d['ln_campo']=d.ln+np.log(1000)          # t/ha -> kg/ha
    d['gsyn']=d.gsyn.fillna('fora_do_mapa')
    def lgo(fn):
        o=np.full(len(d),np.nan)
        for g in d.g.unique():
            te=(d.g==g).values; o[te]=fn(d[~te],d[te])
        return o
    def inter(chave):
        def fn(tr,te):
            r=tr.ln_campo-tr.espec; base=r.groupby(tr.bioma).mean()
            mu=r.groupby([tr[c] for c in chave]).mean() if len(chave)>1 else base
            duan=np.log(np.mean(np.exp(r-r.groupby([tr[c] for c in chave]).transform('mean'))))
            k=list(zip(*[te[c] for c in chave])) if len(chave)>1 else te.bioma
            a=[mu.get(kk,base.get(b,r.mean())) for kk,b in zip(k,te.bioma)]
            return np.array(a)+te.espec.values+duan
        return fn
    def nulo(chave):
        def fn(tr,te):
            mu=tr.groupby(chave).ln_campo.mean(); base=tr.groupby('bioma').ln_campo.mean()
            k=list(zip(*[te[c] for c in chave])) if len(chave)>1 else te.bioma
            return np.array([mu.get(kk,base.get(b,tr.ln_campo.mean())) for kk,b in zip(k,te.bioma)])
        return fn
    P={'E0 Eliana original sem teto':np.log(d.bio_eliana).values,
       'E1 espectral fixo + intercepto bioma':lgo(inter(['bioma'])),
       'E2 espectral fixo + intercepto bioma×gsyn':lgo(inter(['bioma','gsyn'])),
       'N0 média do bioma':lgo(nulo(['bioma'])),
       'N1 média bioma×gsyn':lgo(nulo(['bioma','gsyn']))}
    out=[]
    for k,p in P.items():
        for b in ['todos']+sorted(d.bioma.unique()):
            m=np.isfinite(p)&((d.bioma==b).values if b!='todos' else True)
            if m.sum()<3: continue
            e=d.ln_campo.values[m]-p[m]
            out.append(dict(filtro=rot,modelo=k,bioma=b,n=int(m.sum()),vies_ln=e.mean().round(2),
                fator_tipico=np.exp(np.sqrt((e**2).mean())).round(2),
                spearman=round(stats.spearmanr(d.ln_campo.values[m],p[m]).correlation,2) if np.ptp(p[m])>0 else np.nan))
    return pd.DataFrame(out)
base=d[(d.janela==0)&(d.n_cenas>=1)]
R=pd.concat([roda(base[base.pureza>=8/9-1e-9],'principal: mês exato, pureza>=8/9'),
             roda(base[base.pureza_c4>=8/9-1e-9],'sens.: pureza incluindo savana'),
             roda(d[(d.n_cenas>=1)&(d.pureza>=8/9-1e-9)],'sens.: aceita ±1 mês')])
R.to_csv(os.path.join(D,'..','03_saidas','recalibracao.csv'),index=False); print(R.to_string(index=False))

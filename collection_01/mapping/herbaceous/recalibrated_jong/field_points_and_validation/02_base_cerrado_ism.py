"""Base de biomassa do estrato herbáceo do Cerrado (planilha na pasta restrita): seleção das medições e sobreposição com a base de 599."""
import numpy as np,pandas as pd,json
import statsmodels.formula.api as smf
import os
import selecao_fontes as SF
D=os.path.dirname(os.path.abspath(__file__))
W=os.path.join(D,'..','01_dados','restrito','')
O=os.path.join(D,'..','03_saidas','')
d=pd.read_csv(W+'cerrado_ism_raw.csv',dtype=str)
def num(s): return pd.to_numeric(s.fillna('').str.strip().str.replace(',','.',regex=False).replace({'NA':''}),errors='coerce')
d['bio']=num(d['Total_groundlayer_Biomass (Kg/m²)'])*10  # t/ha
d['lat']=num(d.Latitude);d['lon']=num(d.Longitude);d['ano']=num(d.Year_of_focal_fire);d['mes']=num(d.Month)
d['tsf']=num(d.Time_since_last_fire);d['fonte']=d.Data_Source.str.strip();d['tipo']=d.Vegetation_type.str.strip()
d['inv']=d.Invasive_species_name.fillna('NA').str.strip()
n0=len(d); log=[('linhas',n0)]
d=d[d.bio.notna()]; log.append(('com biomassa total',len(d)))
for r in SF.linhas('cerrado_valor_repetido').itertuples(): d=d[~(d.fonte.eq(r.fonte_codigo)&d.bio.round(1).eq(float(r.detalhe)))]
log.append(('sem valores repetidos idênticos',len(d)))
d=d[d.lat.notna()&d.lon.notna()]; log.append(('com coordenada',len(d)))
bad=pd.Series(False,index=d.index)
for r in SF.linhas('cerrado_coordenada').itertuples(): bad|=d.Site.str.contains(r.fonte_codigo)&(d.lat>float(r.detalhe))
log.append(('coordenada incompatível com o local descrito (fora)',int(bad.sum())))
d=d[~bad]
d=d[d.mes.notna()]; log.append(('com mês',len(d)))
# sobreposição com a base de 599
js=open(W+'dados.js').read(); o=json.loads(js[js.index('{'):js.rindex('}')+1])
P=pd.DataFrame(o['pontos'],columns=o['campos'])
key=lambda a,b,c,e:(round(a,2),round(b,2),int(c),int(e))
pk=set(key(*r) for r in P[['lat','lon','ano','mes']].dropna().values)
d['ja_na_base']=[key(a,b,c,e) in pk for a,b,c,e in d[['lat','lon','ano','mes']].values]
log.append(('já presentes na base de 599 (mesma coord. 0,01° e ano-mês)',int(d.ja_na_base.sum())))
nov=d[~d.ja_na_base]; log.append(('novas medições',len(nov)))
pd.DataFrame(log,columns=['etapa','n']).to_csv(O+'ism_funil.csv',index=False)
print(pd.DataFrame(log).to_string(index=False))
print('\nfontes novas:'); print(nov.fonte.value_counts().to_string())
print('\nfontes por sobreposição:'); print(d.groupby('fonte').ja_na_base.agg(['size','sum']).to_string())
# tipo de campo
def grp(t):
    t=t.lower()
    if 'wet' in t or 'úmid' in t: return 'campo úmido'
    if 'woodland' in t or 'cerradão' in t or 'dense' in t or 'denso' in t: return 'savana densa/florestada'
    if 'limpo' in t and 'sujo' not in t: return 'campo limpo'
    if 'sujo' in t or 'open savanna' in t: return 'campo sujo'
    return 'savana (s.s./ralo/campo cerrado)'
d['tipo_g']=d.tipo.map(grp)
d['sitio']=d.Site.str.strip()+':'+d.lat.round(2).astype(str)+':'+d.lon.round(2).astype(str)
d['ln']=np.log(d.bio)
d['invasora']=d.inv.str.contains('Urochloa|Melinis')
t=d.groupby('tipo_g').agg(n=('ln','size'),sitios=('sitio','nunique'),mediana_t_ha=('bio','median'),p10=('bio',lambda x:x.quantile(.1)),p90=('bio',lambda x:x.quantile(.9))).round(2)
print('\n',t.to_string()); t.to_csv(O+'ism_tipo.csv')
# modelo misto: ln ~ tipo + log(1+tsf) + invasora, aleatório por sítio
m=d[d.tsf.notna()].copy(); m['ltsf']=np.log1p(m.tsf)
for f in ['ln ~ 1','ln ~ C(tipo_g)','ln ~ C(tipo_g) + ltsf','ln ~ C(tipo_g) + ltsf + invasora']:
    r=smf.mixedlm(f,m,groups=m.sitio).fit(reml=False)
    print(f'{f:40s} n={len(m)} sítios={m.sitio.nunique()} AIC={r.aic:.1f} var_sitio={float(r.cov_re.iloc[0,0]):.3f} var_res={r.scale:.3f}')
print(r.summary().tables[1])
d.drop(columns=[]).to_csv(O+'ism_limpo.csv',index=False)

"""Garantia de unidade e compartimento das medições que entram no teste (validação v2).

Referência (o que a equação da Eliana prevê): forragem disponível = biomassa AÉREA herbácea EM PÉ,
massa seca (MS), kg MS/ha (Fonseca 2004/2005, Bagé-RS, corte em campo nativo pastejado).
Cadeia de unidades do teste: campo (unidade original) -> t MS/ha -> ln(kg MS/ha)  vs  equação -> kg MS/ha.
Carbono (só no produto final): t C/ha = 0,47 × t MS/ha.

Para cada medição das unidades pixel-mês do filtro principal (e dos vizinhos) confere:
  1. fator de conversão da unidade original para t/ha (recalculado a partir do texto da unidade);
  2. faixa plausível (0,05–30 t MS/ha);
  3. compartimento: aérea em pé com/sem serapilheira, só viva, raiz (erro);
  4. massa seca declarada ou presumida.
Saídas: 03_saidas/garantia_unidades_medicoes.csv, 03_saidas/garantia_unidades_resumo.csv e
GARANTIA_UNIDADES_COMPARTIMENTO.md (raiz).
"""
import os, re, json, glob, numpy as np, pandas as pd

D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..'); S = os.path.join(R, '03_saidas'); DR = os.path.join(R, '01_dados', 'restrito')
C = os.path.join(R, '01_dados', 'candidatos')
FRAC_C = 0.47
FAIXA = (0.05, 30.0)

def low(x): return x.fillna('').astype(str).str.lower()

# ---------------- unidades do teste ----------------
def teste(U, X):
    d = U.merge(X[['uid', 'janela', 'n_cenas', 'pureza']], on='uid')
    d['umido'] = d.get('umido', 0)
    return d[(d.janela == 0) & (d.n_cenas >= 1) & (d.pureza >= 8 / 9 - 1e-9) & (d.umido.fillna(0) == 0)]

U0 = pd.read_csv(os.path.join(S, 'unidades.csv')); U0['uid'] = ['U%03d' % i for i in range(len(U0))]
T0 = teste(U0, pd.read_csv(os.path.join(DR, 'extracao_mensal_86.csv'))); T0['origem'] = 'base'; T0['pais'] = 'BR'
Uc = pd.read_csv(os.path.join(S, 'unidades_cand.csv'))
Xc = pd.concat([pd.read_csv(f) for f in [os.path.join(DR, 'extracao_mensal_cand.csv')] + glob.glob(os.path.join(DR, 'extracao_mensal_viz_*.csv'))])
T1 = teste(Uc, Xc); T1['origem'] = 'nova'
T = pd.concat([T0, T1], ignore_index=True)
T['teste'] = np.where(T.pais == 'BR', 'principal (BR)', 'sensibilidade (vizinhos)')

# ---------------- medições de origem ----------------
s = open(os.path.join(DR, 'dados.js'), encoding='utf-8').read(); o = json.loads(s[s.index('{'):s.rindex('}') + 1])
P = pd.DataFrame(o['pontos'], columns=o['campos'])
B = P.rename(columns={'fonte': 'fonte_codigo', 'bio': 'bio_t_ha', 'viva': 'viva_t_ha', 'morta': 'morta_t_ha'})
B['bio_valor'] = B.bio_t_ha; B['bio_unidade'] = 't/ha (já convertida na compilação v1)'; B['serapilheira'] = ''
B['texto'] = low(B.metodo) + ' ' + low(B.obs)
A = pd.read_csv(os.path.join(C, '_CONSOLIDADO.csv'))
A = A[A.usavel & A.mes.notna()].copy()
# mesmas ressalvas do 12a_preparar_ampliada.py (senão a auditoria mistura tratamentos que não entram na unidade)
_tr = A.tratamento.fillna('').astype(str)
A = A[~(((A.fonte_codigo == 'CAA_SILVA2024_SANTATERESINHA') & _tr.str.match(r'^(R2|R17)\b')) |
        A.fonte_codigo.isin(['PAMPA_FEDRIGO2013_LIVRAMENTO', 'R2C_PINHEIROJR2017_CAMPOMAIOR', 'MA_PRONER2020_AGUADOCE', 'LBA_LC19_HUETE2014']) |
        ((A.fonte_codigo == 'RR_ARAUJONETO1994_AGUABOA') & ~_tr.str.startswith('Exclusão')))].copy()
A['sitio_id'] = A.fonte_codigo + ':' + A.lat.round(4).astype(str) + ':' + A.lon.round(4).astype(str)
A['texto'] = low(A.metodo) + ' ' + low(A.obs) + ' ' + low(A.tratamento)
cols = ['sitio_id', 'ano', 'mes', 'fonte_codigo', 'bio_valor', 'bio_unidade', 'bio_t_ha', 'viva_t_ha', 'morta_t_ha', 'serapilheira', 'texto']
M = pd.concat([T[T.origem == 'base'][['uid', 'sitio_id', 'ano', 'mes', 'bioma', 'teste', 'ln']].merge(B[cols], on=['sitio_id', 'ano', 'mes']),
               T[T.origem == 'nova'][['uid', 'sitio_id', 'ano', 'mes', 'bioma', 'teste', 'ln']].merge(A[cols], on=['sitio_id', 'ano', 'mes'])],
              ignore_index=True)

# ---------------- checagens ----------------
def fator_esperado(u):
    u = str(u).lower().replace('²', '2').replace(' ', '')
    if 'por20m' in u: return 0.01 / 20
    if 'gc' in u: return 0.01 / 0.5  # g C/m² convertido com 50% C na fonte
    if 'kg' in u and 'm' in u and 'ha' not in u: return 10.0
    if 'kg' in u and 'ha' in u: return 0.001
    if u.startswith('g') and 'm' in u: return 0.01
    if ('t' in u or 'mg' in u) and 'ha' in u: return 1.0
    return np.nan

M['fator_obs'] = M.bio_t_ha / M.bio_valor
M['fator_esp'] = M.bio_unidade.map(lambda u: 1.0 if 'compilação v1' in str(u) else fator_esperado(u))
M['ok_conversao'] = np.isclose(M.fator_obs, M.fator_esp, rtol=0.01)
M['ok_faixa'] = M.bio_t_ha.between(*FAIXA)
M['ok_soma_viva_morta'] = np.where(M.viva_t_ha.notna() & M.morta_t_ha.notna(),
                                   np.isclose(M.viva_t_ha + M.morta_t_ha, M.bio_t_ha, rtol=0.05, atol=0.02), True)

t = M.texto
raiz = t.str.contains(r'\braiz|\braízes|subterr|below-?ground|root') & ~t.str.contains(r'sem raiz|exclu\w* raiz|parte aérea')
# só conta como "com serapilheira" quando a fonte afirma; "não diz se inclui" / "sem distinção" = não informada
sera_sim = (low(M.serapilheira) == 'sim') | t.str.contains(r'inclui (a |o )?(serapilheira|liteira|palha caída|\bmanta\b|miscel)|com serapilheira|\+ ?serapilheira|including litter') & \
    ~((low(M.serapilheira) != 'sim') & t.str.contains(r'não diz se inclui|sem distinção|não informa se inclui|not stated'))
sera_nao = (low(M.serapilheira) == 'nao') | t.str.contains(r'sem serapilheira|sem liteira|exclu\w* (a )?(serapilheira|liteira|\bmanta\b)|sem miscel|fora (a )?(serapilheira|\bmanta\b|miscel)')
so_viva = t.str.contains(r'só (a )?(fração )?viva|somente verde|apenas verde|green only|só verde')
M['compartimento'] = np.select(
    [raiz, so_viva, sera_nao & ~(low(M.serapilheira) == 'sim'), sera_sim],
    ['ERRO: inclui raiz', 'aérea em pé, só viva', 'aérea em pé (viva + morta), sem serapilheira', 'aérea em pé + serapilheira'],
    'aérea em pé, serapilheira não informada')
M['massa_seca'] = np.where(low(M.bio_unidade).str.contains('ms|seca|dry') | t.str.contains(r'massa seca|matéria seca|\bms\b|estufa|°c|dry (matter|mass|weight)|seca(da|gem)|oven'),
                           'declarada', 'presumida')
M['corte'] = np.where(t.str.contains(r'rente ao solo|nível do solo|ao solo|ground level|à superfície|clipp|cort'), 'corte direto', 'não descrito')
# semáforo por medição
M['garantia'] = np.select(
    [~M.ok_conversao | ~M.ok_faixa | (M.compartimento == 'ERRO: inclui raiz'),
     ~M.ok_soma_viva_morta | (M.compartimento == 'aérea em pé + serapilheira'),
     (M.massa_seca == 'declarada') & (M.corte == 'corte direto')],
    ['vermelho: unidade ou compartimento errado',
     'amarelo forte: compartimento ambíguo (soma viva+morta não fecha ou inclui serapilheira)',
     'verde: MS declarada e corte direto'],
    'amarelo: MS presumida ou método não descrito')

M.to_csv(os.path.join(S, 'garantia_unidades_medicoes.csv'), index=False, encoding='utf-8-sig')

# conferência: mediana das medições reproduz o ln da unidade?
chk = M.groupby('uid').agg(ln=('ln', 'first'), lnm=('bio_t_ha', lambda v: np.log(v).median()))
n_un_ok = int(np.isclose(chk.ln, chk.lnm, atol=0.02).sum())

# ---------------- resumo ----------------
linhas = []
for te, g in M.groupby('teste'):
    for c in ['compartimento', 'massa_seca', 'corte']:
        for k, v in g[c].value_counts().items():
            linhas.append(dict(teste=te, aspecto=c, valor=k, medicoes=v, unidades=g[g[c] == k].uid.nunique()))
Rz = pd.DataFrame(linhas); Rz.to_csv(os.path.join(S, 'garantia_unidades_resumo.csv'), index=False, encoding='utf-8-sig')

def tab(df):
    h = '| ' + ' | '.join(df.columns) + ' |\n|' + '---|' * len(df.columns) + '\n'
    return h + '\n'.join('| ' + ' | '.join(str(x) for x in r) + ' |' for r in df.itertuples(index=False))

pr = M[M.teste == 'principal (BR)']
u_pr = pr.uid.nunique()
md = f"""# Garantia de unidade e compartimento

Gerado por `02_codigo/15_garantia_unidades.py`. O arquivo é regerado a cada rodada.

## O que estamos medindo

| | Definição |
|---|---|
| **O que a equação da Eliana prevê** | Forragem disponível, ou seja, biomassa **aérea** herbácea **em pé**, em **massa seca** (kg MS/ha). Calibrada em campo nativo pastejado de Bagé-RS, com corte direto (Fonseca 2004/2005). |
| **O que comparamos no teste** | Biomassa aérea herbácea em pé, em t MS/ha, convertida para ln(kg MS/ha). A unidade de teste é a mediana por pixel × mês. |
| **O que fica fora** | Raízes e biomassa subterrânea, rebrote em gaiola, taxas de crescimento (ANPP) e valores sem ano e mês. |
| **Carbono** | Só no produto final: **t C/ha = {FRAC_C} × t MS/ha** (fator IPCC, decisão de 08/12). O teste é feito em biomassa, não em carbono. |

Cadeia de unidades: unidade original da fonte → fator conferido → t MS/ha → ln(kg MS/ha), comparada com a saída da equação em kg MS/ha.

## Checagens no teste principal (Brasil)

{u_pr} unidades pixel-mês e {len(pr)} medições de campo.

| Checagem | Resultado |
|---|---|
| Fator de conversão confere com a unidade original | {int(pr.ok_conversao.sum())}/{len(pr)} medições |
| Valor dentro de {FAIXA[0]}–{FAIXA[1]:.0f} t MS/ha | {int(pr.ok_faixa.sum())}/{len(pr)} |
| Viva + morta = total, quando as duas vêm separadas | {int(pr.ok_soma_viva_morta.sum())}/{len(pr)} |
| A mediana das medições reproduz o valor da unidade | {n_un_ok}/{chk.shape[0]} unidades (todos os testes) |
| Alguma medição com raiz | {int((pr.compartimento == 'ERRO: inclui raiz').sum())} |

### Semáforo de garantia (teste principal)

Uma unidade herda a pior cor entre as suas medições.

{tab(pr.assign(o=pr.garantia.str.split(':').str[0].map({'verde': 0, 'amarelo': 1, 'amarelo forte': 2, 'vermelho': 3})).sort_values('o').groupby('uid').garantia.last().value_counts().rename_axis('garantia').reset_index(name='unidades'))}

| Fontes em amarelo forte | Medições | Unidades | Motivo |
|---|---|---|---|
{chr(10).join(f"| {f} | {len(g)} | {g.uid.nunique()} | " + ('soma viva+morta não fecha com o total' if (~g.ok_soma_viva_morta).any() else 'inclui serapilheira') + ' |' for f, g in pr[pr.garantia.str.startswith('amarelo forte')].groupby('fonte_codigo'))}

### Compartimento (teste principal)

{tab(pr.groupby('compartimento').agg(medicoes=('uid', 'size'), unidades=('uid', 'nunique')).reset_index())}

### Massa seca e método de corte (teste principal)

{tab(pr.groupby(['massa_seca', 'corte']).agg(medicoes=('uid', 'size'), unidades=('uid', 'nunique')).reset_index())}

### Unidades originais das fontes (teste principal)

{tab(pr.groupby('bio_unidade').agg(medicoes=('uid', 'size'), fator=('fator_obs', 'median')).round(4).reset_index())}

## Pendências

{tab(M[~M.ok_conversao | ~M.ok_faixa | (M.compartimento == 'ERRO: inclui raiz')][['teste', 'fonte_codigo', 'ano', 'mes', 'bio_valor', 'bio_unidade', 'bio_t_ha', 'compartimento']].drop_duplicates().head(40)) if (~M.ok_conversao | ~M.ok_faixa).any() else 'Nenhuma medição com problema de conversão ou de faixa.'}

Limites desta garantia:
- **Base v1 (dados.js):** essas medições já foram convertidas para t/ha na compilação original, e a unidade original não ficou registrada linha a linha. Aqui só conferimos a faixa e a soma viva + morta; a conversão foi conferida na época, fonte a fonte.
- **Fidelis (Fogo FAPESP):** o total não fecha com viva + morta, e fora de jul/2017 o método não é descrito. O total pode incluir serapilheira ou arbustos. Vale rodar uma sensibilidade sem essa fonte.

Detalhe por medição: `03_saidas/garantia_unidades_medicoes.csv`.

"Serapilheira não informada" quer dizer que a fonte não diz se incluiu a palha solta. O valor continua sendo biomassa aérea em pé, mas pode vir um pouco acima. A tabela do compartimento mostra quantas unidades estão nessa situação.
"""
open(os.path.join(R, 'GARANTIA_UNIDADES_COMPARTIMENTO.md'), 'w', encoding='utf-8').write(md)
print(md)

"""Página Transições do explorador (12/12/2026): junta as tabelas anuais de integ_29 num JSON compacto. Não usa o Earth Engine.
Cada grupo é um conjunto fixo de pixels; por isso uma linha = um grupo, com a área e o carbono medidos de cada ano.
Uso: python 40_transicoes.py <pasta estatisticas_transicoes> <pasta explorador-biomassa> [<pasta estatisticas_municipios_territorios>]
Com a terceira pasta, grava também dados_terr.json: só pixels de territórios especiais, com a soma de bits do integ_37 no lugar da BAP.
Rode de novo a cada ano que chegar. Sem tabelas, a página fica toda em "em processamento".
Mapa opcional: transicoes/mapas/grupos_{BR|b1..b6|bap}.webp, com as cores de CORES na página.
"""
import csv, json, os, sys

EST, SITE = sys.argv[1:3]
G = ['estavel', 'fogo_1x', 'fogo_2x_mais', 'corte', 'corte_e_fogo', 'mudou_1x', 'mudou_2x_mais']
C = ['floresta', 'savana', 'campo e herbácea', 'pastagem', 'agricultura', 'silvicultura', 'mosaico', 'outros']
B = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'fora']


def junta(arq, coluna):
    anos = [a for a in range(2013, 2026) if os.path.exists(arq(a))]
    K = {}
    for i, a in enumerate(anos):
        for r in csv.DictReader(open(arq(a), encoding='utf-8-sig')):
            assert int(r['ano']) == a and r['etapa'] == 'ft03', (a, 'ano ou etapa trocados')
            if coluna == 'terr' and r['terr'] == '0':
                continue
            k = (r['uf_sigla'], B.index(r['bioma']), int(r[coluna]), G.index(r['grupo']), int(r['ano_evento']),
                 C.index(r['cobertura_2013']), C.index(r['cobertura_2025']))
            v = K.setdefault(k, [[0.] * len(anos), [0.] * len(anos), [0.] * len(anos)])
            for q, c in zip(v, ('area_ha', 'area_medida_ha', 'carbono_medido_tC')):
                q[i] += float(r[c])
    return anos, [[*k, round(max(v[0]), 1), [round(x, 1) for x in v[1]], [round(x) for x in v[2]]] for k, v in sorted(K.items())]


def grava(o, arq):
    json.dump(o, open(arq, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))


p = SITE + '/transicoes'
os.makedirs(p, exist_ok=True)
mapas = sorted(f[7:-5] for f in os.listdir(p + '/mapas') if f.startswith('grupos_')) if os.path.isdir(p + '/mapas') else []
anos, L = junta(lambda a: f'{EST}/transicoes_ft03_{a}.csv', 'bap')
grava({'anos': anos, 'mapas': mapas, 'linhas': L}, p + '/dados.json')
print('anos', anos, '| linhas', len(L), '| área (Mha)', round(sum(v[7] for v in L) / 1e6, 2), '| mapas', mapas)
if len(sys.argv) > 3:
    at, L = junta(lambda a: f'{sys.argv[3]}/transicoes_terr_ft03_{a}.csv', 'terr')
    assert at == anos, 'anos diferentes entre as duas tabelas'
    grava({'linhas': L}, p + '/dados_terr.json'); print('territórios', len(L))

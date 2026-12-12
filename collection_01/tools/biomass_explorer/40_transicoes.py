"""Página Transições do explorador (12/12/2026): junta as tabelas anuais de integ_29 num JSON compacto. Não usa o Earth Engine.
Cada grupo é um conjunto fixo de pixels; por isso uma linha = um grupo, com a área e o carbono medidos de cada ano.
Uso: python 40_transicoes.py <pasta estatisticas_transicoes> <pasta explorador-biomassa>
Rode de novo a cada ano que chegar. Sem tabelas, a página fica toda em "em processamento".
Mapa opcional: transicoes/mapas/grupos_{BR|b1..b6|bap}.webp, com as cores de CORES na página.
"""
import csv, json, os, sys

EST, SITE = sys.argv[1:3]
G = ['estavel', 'fogo_1x', 'fogo_2x_mais', 'corte', 'corte_e_fogo', 'mudou_1x', 'mudou_2x_mais']
C = ['floresta', 'savana', 'campo e herbácea', 'pastagem', 'agricultura', 'silvicultura', 'mosaico', 'outros']
B = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal', 'fora']
arq = lambda a: f'{EST}/transicoes_ft02_{a}.csv'
anos = [a for a in range(2013, 2026) if os.path.exists(arq(a))]
K = {}
for i, a in enumerate(anos):
    for r in csv.DictReader(open(arq(a), encoding='utf-8-sig')):
        assert int(r['ano']) == a and r['etapa'] == 'ft02', (a, 'ano ou etapa trocados')
        k = (r['uf_sigla'], B.index(r['bioma']), int(r['bap']), G.index(r['grupo']), int(r['ano_evento']),
             C.index(r['cobertura_2013']), C.index(r['cobertura_2025']))
        v = K.setdefault(k, [0, [0] * len(anos), [0] * len(anos)])
        v[0] = max(v[0], float(r['area_ha']))
        v[1][i] = round(float(r['area_medida_ha']), 1)
        v[2][i] = round(float(r['carbono_medido_tC']))
p = SITE + '/transicoes'
os.makedirs(p, exist_ok=True)
mapas = sorted(f[7:-5] for f in os.listdir(p + '/mapas') if f.startswith('grupos_')) if os.path.isdir(p + '/mapas') else []
json.dump({'anos': anos, 'mapas': mapas, 'linhas': [[*k, round(v[0], 1), v[1], v[2]] for k, v in sorted(K.items())]},
          open(p + '/dados.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('anos', anos, '| linhas', len(K), '| área (Mha)', round(sum(v[0] for v in K.values()) / 1e6, 2), '| mapas', mapas)

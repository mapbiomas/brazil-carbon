"""integ_24 — dados das guias de entrada do explorador (agricultura, pastagem, herbáceas)
a partir das tabelas do integ_19 (fonte de cada pixel do integrado beta_v1_0).

O que gera, dentro de <site>/docs/explorador-biomassa/:
  agricultura/dados.json   linhas [ano, bioma, uf, classe, área ha, t C] da fonte 40
                           (agricultura v2 Embrapa, só AGB), mesmo esquema da página.
  pastagem-lapig/dados.json  acrescenta ugpp_ab_Mt e ugpp_ab_t_ha (LAPIG uGPP v1, fonte 30,
                           só classe 15, como a área da página) em brasil/bioma/uf/bioma_uf.
                           As chaves *_Mt são milhões de t C (unidade interna da página).
  herbaceas/index.html     bloco "versão final" entre os marcadores <!-- v5-final:inicio/fim -->:
                           herbáceas v5 como entram na integração (Jong Bagé na Mata Atlântica e
                           no Pampa, Jong CD no resto, BAP herbáceo no Pantanal), por bioma.

Uso:
  py -X utf8 integ_24_paginas_entradas.py --site <clone carboncal_2-0> [--dir <pasta dos CSVs>]
Só usa os anos com CSV; avisa os que faltam. Não publica nada.
"""
import argparse, json, glob, os, re
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
DIR_CSV = os.path.join(AQUI, '..', 'figuras', 'estatisticas_explorador_fontes')
ANOS = list(range(2013, 2026))
C_HERB = [7, 11, 12, 29, 50, 77, 84]
C_AGRI = [9, 20, 35, 39, 40, 41, 46, 47, 48, 62]
BIOMAS = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']


def ler(dir_csv, etapa='base'):
    fs = sorted(glob.glob(os.path.join(dir_csv, f'explorador_fontes_{etapa}_*.csv')))
    if not fs:
        raise SystemExit(f'nenhum CSV em {dir_csv}')
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    faltam = [a for a in ANOS if a not in set(d.ano)]
    print('anos com tabela:', sorted(set(d.ano)), '| faltam:', faltam or 'nenhum')
    return d


def br(x, n):
    return f'{x:,.{n}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def agricultura(d, pasta):
    p = os.path.join(pasta, 'agricultura', 'dados.json')
    D = json.load(open(p, encoding='utf-8'))
    a = d[(d.fonte == 40) & d.classe_c11.isin(C_AGRI)]
    g = a.groupby(['ano', 'bioma', 'uf_sigla', 'classe_c11'], as_index=False)[['area_valor_ha', 'carbono_tC']].sum()
    g = g[g.area_valor_ha > 0].sort_values(['ano', 'uf_sigla', 'bioma', 'classe_c11'])
    D['anos'] = sorted(int(x) for x in g.ano.unique())
    D['linhas'] = [[int(r.ano), r.bioma, r.uf_sigla, int(r.classe_c11), round(float(r.area_valor_ha), 1), int(round(r.carbono_tC))]
                   for r in g.itertuples()]
    D['fonte'] = 'agricultura v2 Embrapa (só AGB), como entra na integração v1 (beta_v1_0), 30 m, Col. 11'
    json.dump(D, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for ano in D['anos'][-1:]:
        t = g[g.ano == ano]
        print(f'agricultura {ano}: {t.carbono_tC.sum()/1e9:.3f} Gt C em {t.area_valor_ha.sum()/1e6:.1f} Mha '
              f'({t.carbono_tC.sum()/t.area_valor_ha.sum():.2f} t C/ha)')


def pastagem(d, pasta):
    p = os.path.join(pasta, 'pastagem-lapig', 'dados.json')
    D = json.load(open(p, encoding='utf-8'))
    a = d[(d.fonte == 30) & (d.classe_c11 == 15)]
    chaves = {'brasil': [], 'bioma': ['bioma'], 'uf': ['uf_sigla'], 'bioma_uf': ['bioma', 'uf_sigla']}
    for tab, ks in chaves.items():
        g = a.groupby(['ano'] + ks)[['area_valor_ha', 'carbono_tC']].sum()
        for r in D[tab]:
            k = tuple([r['ano']] + [r['uf'] if c == 'uf_sigla' else r[c] for c in ks])
            k = k if len(k) > 1 else k[0]
            if k in g.index:
                v = g.loc[k]
                r['ugpp_ab_Mt'] = round(float(v.carbono_tC) / 1e6, 4)
                r['ugpp_ab_t_ha'] = round(float(v.carbono_tC / v.area_valor_ha), 4) if v.area_valor_ha > 0 else None
            else:
                r.pop('ugpp_ab_Mt', None); r.pop('ugpp_ab_t_ha', None)
    json.dump(D, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    ano = int(a.ano.max())
    t = a[a.ano == ano]; t2 = d[(d.fonte == 30) & (d.ano == ano)]
    v3 = next((r for r in D['brasil'] if r['ano'] == ano), {})
    print(f'pastagem {ano} (classe 15): uGPP v1 {t.carbono_tC.sum()/1e9:.3f} Gt C, {t.carbono_tC.sum()/t.area_valor_ha.sum():.2f} t C/ha'
          f' | LAPIG v3 {v3.get("v3_ab_Mt", 0)/1e3:.3f} Gt C, {v3.get("v3_ab_t_ha", 0):.2f} t C/ha'
          f' | uGPP classes 15+21: {t2.carbono_tC.sum()/1e9:.3f} Gt C')


def herbaceas(d, pasta):
    p = os.path.join(pasta, 'herbaceas', 'index.html')
    s = open(p, encoding='utf-8').read()
    ano = int(d.ano.max())
    h = d[(d.ano == ano) & d.classe_c11.isin(C_HERB) & d.fonte.isin([10, 20, 21])]
    nome = {20: 'Jong CD', 21: 'Jong Bagé', 10: 'BAP herbáceo'}
    linhas, tot_c, tot_a = [], 0, 0
    for b in BIOMAS:
        x = h[h.bioma == b]
        for f in (21, 20, 10):
            y = x[x.fonte == f]
            if y.area_valor_ha.sum() < 1:
                continue
            c, ar = y.carbono_tC.sum(), y.area_valor_ha.sum()
            tot_c += c; tot_a += ar
            linhas.append(f'<tr><td>{b}</td><td>{nome[f]}</td><td>{br(ar/1e6, 2)}</td><td>{br(c/1e9, 3)}</td><td>{br(c/ar, 2)}</td></tr>')
    corpo = ''.join(linhas) + (f'<tr><th>Brasil</th><th></th><th>{br(tot_a/1e6, 2)}</th><th>{br(tot_c/1e9, 3)}</th>'
                               f'<th>{br(tot_c/tot_a, 2) if tot_a else "–"}</th></tr>')
    bloco = f'''<!-- v5-final:inicio -->
<section class="prosa" id="v5-final">
<h2>Versão final: herbáceas v5, como entram na integração v1</h2>
<p>O mapa das herbáceas nativas que entra na integração v1 é a v5: o modelo <b>Jong Bagé</b> (fator C 0,5) na Mata Atlântica e no Pampa,
e o <b>Jong CD</b> (fator C 0,47) nos outros biomas. No Pantanal entra o herbáceo da BAP. Valem as classes de campo da Coleção 11
(7, 11, 12, 29, 50, 77 e 84). As seções abaixo guardam o histórico das rodadas que levaram a essa escolha.</p>
<div style="overflow-x:auto"><table class="t"><tr><th>bioma</th><th>modelo</th><th>área com valor (Mha)</th><th>carbono (Gt C)</th><th>média (t C/ha)</th></tr>{corpo}</table></div>
<p class="sub">Carbono acima do solo em {ano}, pixels herbáceos do integrado beta_v1_0 sem filtros, por fonte do pixel.</p>
</section>
<!-- v5-final:fim -->'''
    if '<!-- v5-final:inicio -->' in s:
        s = re.sub(r'<!-- v5-final:inicio -->.*?<!-- v5-final:fim -->', lambda m: bloco, s, flags=re.S)
    else:
        i = s.index('<section class="prosa"')
        s = s[:i] + bloco + '\n' + s[i:]
    open(p, 'w', encoding='utf-8', newline='').write(s)
    print(f'herbáceas {ano}: {tot_c/1e9:.3f} Gt C em {tot_a/1e6:.1f} Mha')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--dir', default=DIR_CSV)
    a = ap.parse_args()
    pasta = os.path.join(a.site, 'docs', 'explorador-biomassa')
    d = ler(a.dir)
    agricultura(d, pasta); pastagem(d, pasta); herbaceas(d, pasta)

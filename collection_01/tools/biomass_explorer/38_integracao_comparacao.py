"""Páginas Integração e Comparação com referências do explorador (12/12/2026): dados e mapas.

Lê as tabelas por fonte da v1 (integ_19), as miniaturas da v1 (integ_20), o dados.json e as miniaturas das referências já
no site, a tabela da 4CN e as métricas do GEDI (integ_23b). Não usa o Earth Engine. Rode de novo quando chegar tabela ou
miniatura nova: o que existe entra, o que falta fica como "em processamento" na página.

Uso: python 38_integracao_comparacao.py <pasta integracao_v1> <pasta explorador-biomassa> [--so-novos: só os mapas que ainda não existem]
Saída: integracao/dados.json, integracao/mapas/*.webp, comparacao/dados.json, comparacao/mapas/*.webp
"""
import csv, json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image
from scipy import ndimage

V1, SITE = sys.argv[1:3]
CTR, ACTR = V1 + '/../ctrees', list(range(2015, 2026))   # integ_54: CTrees, só leitura
EST, MAP = V1 + '/figuras/estatisticas_explorador_fontes/', V1 + '/figuras/explorador_mapas/'
ANOS, ETAPAS = list(range(2013, 2026)), ['base', 'ft01', 'ft02', 'ft03']
TERR = {'aml': 1, 'mat': 2, 'ama': 4, 'lma': 8, 'sem': 16}   # territórios especiais, bits do integ_37
UFS = 'AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO'.split()
ANTIGOS = ['BR'] + [f'b{i}' for i in range(1, 7)]
RECS = ANTIGOS + ['bap'] + list(TERR) + ['uf-' + u for u in UFS]
MT = V1 + '/figuras/estatisticas_municipios_territorios/'
BIO = {'Amazônia': 'b1', 'Caatinga': 'b2', 'Cerrado': 'b3', 'Mata Atlântica': 'b4', 'Pampa': 'b5', 'Pantanal': 'b6'}
GRUPO = {**{c: 'f' for c in (3, 4, 5, 6, 49)}, **{c: 'h' for c in (7, 11, 12, 29, 50, 77, 84)}, **{c: 'p' for c in (15, 21)},
         **{c: 'a' for c in (9, 20, 35, 39, 40, 41, 46, 47, 48, 62)}}   # o resto: 's', sem vegetação (zero por regra)
ANTIGA = 'd9d9d4 fdf0c3 f3e684 d5e343 9ed037 5bbf3d 26b666 059f80 048f8b 037987 02617c 024569 1b2f5b'.split()
OFICIAL = 'D9D9D4 FFF5B8 F3DF7E D6D27A B2C47F 98B98D 7FA99B 5F9590 40807F 2C6A70 2C5A63 2F444A 3B332E'.split()
LINHA, FALTA = '2A2119', 'D6408F'
rgb = lambda L: np.array([[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in L])
LUT = np.vstack([[0, 0, 0], rgb(OFICIAL + [LINHA, FALTA])]).astype('uint8')   # 0 vazio, 1–13 faixas, 14 linha, 15 sem valor


def salva(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(o, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))


# ---------- números
def tabelas():
    out, anos = [], {}
    for e in ETAPAS:
        anos[e] = []
        for a in ANOS:
            p = f'{EST}explorador_fontes_{e}_{a}.csv'
            if not os.path.exists(p):
                continue
            s = defaultdict(lambda: [0., 0., 0.])
            for r in csv.DictReader(open(p, encoding='utf-8-sig')):
                assert int(r['ano']) == a and r['etapa'] == e, p
                rs = ['BR'] + ([BIO[r['bioma']]] if r['bioma'] in BIO else []) + (['bap'] if int(r['bap']) else []) + ['uf-' + r['uf_sigla']]
                v = [float(r[k]) for k in ('area_ha', 'area_valor_ha', 'carbono_tC')]
                for q in rs:
                    t = s[q, GRUPO.get(int(r['classe_c11']), 's'), int(r['fonte'])]
                    for i in range(3):
                        t[i] += v[i]
            for r in csv.DictReader(open(f'{MT}mun_terr_{e}_{a}.csv', encoding='utf-8-sig')):
                assert int(r['ano']) == a and r['etapa'] == e, p
                for q in (k for k, b in TERR.items() if int(r['terr']) & b):
                    t = s[q, GRUPO.get(int(r['classe_c11']), 's'), int(r['fonte'])]
                    for i, k in enumerate(('area_ha', 'area_valor_ha', 'carbono_tC')):
                        t[i] += float(r[k])
            anos[e].append(a)
            out += [[e, a, *k, *map(round, v)] for k, v in sorted(s.items())]
    return {'anos': anos, 'linhas': out}


def referencias():
    d = json.load(open(SITE + '/dados.json', encoding='utf8'))
    nome = {'esa': 'esa', 'ref_avitabile': 'avi', 'ref_zimbres': 'zim', 'ref_ometto': 'ome'}
    s = defaultdict(lambda: [0., 0., 0.])
    for r in d['linhas']:
        f = d['fontes'][r[0]]
        if f not in nome:
            continue
        assert d['unidade'][f] == 'C', f
        b = d['biomas'][r[3]]
        for q in ['BR'] + ([BIO[b]] if b in BIO else []):
            t = s[nome[f], r[1], q, GRUPO.get(r[4], 's')]
            for i in range(3):
                t[i] += r[5 + i] or 0
    p = next(x for x in (SITE + '/comparacao/r4cn/estatisticas_4cn.csv', SITE + '/herbaceas/r4cn/estatisticas_4cn.csv') if os.path.exists(x))
    for r in csv.DictReader(open(p, encoding='utf-8-sig')):
        for q in ['BR'] + ([BIO[r['bioma']]] if r['bioma'] in BIO else []):
            if r['variante'] == 'retificada': continue   # só a QCN original no site (decisão de 12/12/2026)
            t = s['qco', 0, q, GRUPO.get(int(r['classe_c11']), 's')]
            a, c = float(r['area_ha']), float(r['agb_tC'])
            t[0] += a; t[1] += a if int(r['fonte_cod']) else 0; t[2] += c
    for r in csv.DictReader(open(V1 + '/figuras/referencia_spawn_2010.csv', encoding='utf-8-sig')):   # integ_36
        for q in ['BR'] + ([f"b{r['cod_bioma']}"] if r['cod_bioma'] != '0' else []):
            t = s['spa', 2010, q, GRUPO.get(int(r['classe_c11']), 's')]
            for i, k in enumerate(('area_ha', 'area_valor_ha', 'carbono_tC')):
                t[i] += float(r[k])
    # BAP, territórios especiais e estados: integ_38, com as mesmas definições
    for c, anos in {'esa': [2007, 2010, *range(2015, 2023)], 'avi': [2008], 'zim': [2018], 'ome': [2016], 'qco': [0], 'spa': [2010]}.items():
        for a in anos:
            for r in csv.DictReader(open(f'{MT}ref_{c}_{a}.csv', encoding='utf-8-sig')):
                for q in ['uf-' + r['uf']] + (['bap'] if int(r['bap']) else []) + [k for k, b in TERR.items() if int(r['terr']) & b]:
                    t = s[c, a, q, GRUPO.get(int(r['classe_c11']), 's')]
                    for i, k in enumerate(('area_ha', 'area_valor_ha', 'carbono_tC')):
                        t[i] += float(r[k])
    for a in ACTR:   # CTrees, integ_54: todos os recortes saem da mesma tabela
        for r in csv.DictReader(open(f'{CTR}/estatisticas_municipios_territorios/ref_ctr_{a}.csv', encoding='utf-8-sig')):
            for q in ['BR', 'uf-' + r['uf']] + ([BIO[r['bioma']]] if r['bioma'] in BIO else []) + (['bap'] if int(r['bap']) else []) + [k for k, b in TERR.items() if int(r['terr']) & b]:
                t = s['ctr', a, q, GRUPO.get(int(r['classe_c11']), 's')]
                for i, k in enumerate(('area_ha', 'area_valor_ha', 'carbono_tC')):
                    t[i] += float(r[k])
    return [[*k, *map(round, v)] for k, v in sorted(s.items())]


def gedi():
    o = []
    for r in csv.DictReader(open(V1 + '/figuras/validacao_florestas/metricas_gedi_base.csv', encoding='utf-8-sig')):
        if r['recorte'] == 'floresta + savana' and r['bioma'] in BIO and r['tipo'] in ('regua', 'integ', 'ref') and float(r['n'] or 0) >= 30:
            o.append([BIO[r['bioma']], r['produto'].replace('4CN (QCN)', 'QCN'), int(float(r['n'])), round(float(r['fator']), 2), round(float(r['vies_pct']), 1)])
    return o


# ---------- mapas: cada pixel vira um índice da paleta oficial
ANT, OFI = rgb(ANTIGA), rgb(OFICIAL)


def indice(p, pal, minimo, size=None):
    im = Image.open(p).convert('RGBA')
    if size and im.size != size:
        im = im.resize(size, Image.NEAREST)
    x = np.array(im)
    dist = np.abs(x[..., None, :3].astype(int) - pal).max(-1)
    k = np.where(dist.min(-1) <= 6, dist.argmin(-1) + 1, 14)
    return np.where(x[..., 3] >= minimo, k, 0).astype('uint8')


def grava(L, p):
    k = np.concatenate(L)
    Image.fromarray(np.dstack([LUT[k], np.where(k > 0, 255, 0).astype('uint8')])).save(p, lossless=True, quality=80, method=4, exact=True)


def mapas():
    os.makedirs(SITE + '/integracao/mapas', exist_ok=True); os.makedirs(SITE + '/comparacao/mapas', exist_ok=True)
    tam, etapas, refs = {}, [], {}
    for r in RECS:
        if '--so-novos' in sys.argv and r in ANTIGOS + ['bap'] and os.path.exists(f'{SITE}/integracao/mapas/ft03_{r}.webp'):
            im = Image.open(f'{SITE}/integracao/mapas/ft03_{r}.webp'); tam[r] = [im.width, im.height // 13]
            if r != 'bap':
                for c in ('esa', 'ctr', 'avi', 'zim', 'ome', 'qcn', 'qco', 'spa'):
                    if os.path.exists(f'{SITE}/comparacao/mapas/{c}_{r}.webp'): refs.setdefault(c, []).append(r)
                continue
        K = {}
        for e in ETAPAS:
            ps = [f'{MAP}integrado_beta_v1_0_{e}/{r}_{a}.png' for a in ANOS]
            if all(map(os.path.exists, ps)):
                K[e] = [indice(p, ANT, 128) for p in ps]
        # dentro do recorte = onde alguma etapa ou ano tem valor (o ft03 cobre tudo) (um enclave de outro bioma fica de fora)
        linha = K['base'][0] == 14
        dentro = np.any([(q > 0) for e in K for q in K[e]], axis=0)
        comp, n = ndimage.label(dentro | linha, np.ones((3, 3)))
        tams = ndimage.sum(dentro | linha, comp, range(1, n + 1)); cont = np.isin(comp, [i + 1 for i in range(n) if tams[i] > (.0002 if r == 'lma' else .004) * max(tams)])
        ys, xs = np.where(cont); y0, y1, x0, x1 = max(ys.min() - 3, 0), ys.max() + 4, max(xs.min() - 3, 0), xs.max() + 4
        corta = lambda q: np.where(cont, q, 0)[y0:y1, x0:x1]
        for e in () if '--so-novos' in sys.argv and r == 'bap' else K:
            grava([corta(np.where(dentro & (q == 0), 15, q)) for q in K[e]], f'{SITE}/integracao/mapas/{e}_{r}.webp')
        etapas += [e for e in K if e not in etapas]; h, w = corta(linha).shape; assert tam.get(r, [w, h]) == [w, h], r; tam[r] = [w, h]
        ref = {'esa': ('ref_esa_v6', [2007, 2010] + list(range(2015, 2023))), 'avi': ('ref_avitabile', [2016]), 'zim': ('ref_zimbres', [2018]), 'ome': ('ref_ometto', [2023])}
        for c, (pasta, ys_) in ref.items():
            velho = r in ANTIGOS; ps = [f'{SITE}/mapas/{pasta}/{r}_{a}.png' if velho else f'{MAP}{pasta}/{r}_{a}.png' for a in ys_]
            if not all(map(os.path.exists, ps)): continue
            L = [corta(np.where(linha, 14, indice(p, ANT, 64 if velho else 128))) for p in ps]
            if not any(((q > 0) & (q < 14)).sum() > 200 for q in L): continue   # a referência não cobre este bioma
            grava(L, f'{SITE}/comparacao/mapas/{c}_{r}.webp'); refs.setdefault(c, []).append(r)
        for c, pasta, a in (('qco', 'ref_4cn_original', 0), ('spa', 'ref_spawn', 2010)):   # integ_35 e integ_40
            q = indice(f'{MAP}{pasta}/{r}_{a}.png', ANT, 128); assert q.shape == linha.shape, (c, r)
            grava([corta(np.where(linha, 14, q))], f'{SITE}/comparacao/mapas/{c}_{r}.webp'); refs.setdefault(c, []).append(r)
        # CTrees: as miniaturas do integ_54 já estão na paleta oficial
        grava([corta(np.where(linha, 14, indice(f'{CTR}/explorador_mapas/ref_ctrees/{r}_{a}.png', OFI, 128))) for a in ACTR], f'{SITE}/comparacao/mapas/ctr_{r}.webp'); refs.setdefault('ctr', []).append(r)
        print(r, tam[r], {e: round(100 * float(np.mean([(corta(np.where(dentro & (q == 0), 15, q)) == 15).sum() for q in K[e]]) / cont.sum()), 2) for e in K})
    return tam, etapas, refs


t = tabelas(); tam, etapas, refs = mapas()
salva({**t, 'mapas': etapas, 'tam': tam}, SITE + '/integracao/dados.json')
salva({'linhas': referencias(), 'gedi': gedi(), 'mapas': refs, 'tam': tam}, SITE + '/comparacao/dados.json')
print({e: len(a) for e, a in t['anos'].items()}, refs)

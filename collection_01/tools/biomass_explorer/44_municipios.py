"""Página Municípios do explorador: malha (integ_38_malha_municipios) + tabela por município do FT03 → site/.../municipios/.
  py 44_municipios.py <pasta da mapa integrado> [--teste]   --teste usa a tabela preliminar de 2013 só para desenhar a página (nunca publicar)."""
import csv, glob, json, os, sys, collections
import numpy as np
from PIL import Image
V = sys.argv[1]; TESTE = '--teste' in sys.argv
AQUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(AQUI, 'site', 'explorador-biomassa', 'municipios')
M = os.path.join(V, 'figuras', 'municipios')
nomes = [l for l in csv.DictReader(open(os.path.join(M, 'nomes.csv'), encoding='utf8'))]
cod = [int(l['cod']) for l in nomes]; ind = {c: i for i, c in enumerate(cod)}
os.makedirs(os.path.join(D, 'malha'), exist_ok=True)
for f in glob.glob(os.path.join(M, 'malha_*.npz')):
    z = np.load(f); c, u = z['cod'], z['lin']
    k = np.searchsorted(cod, c.ravel()).clip(0, len(cod) - 1); ok = np.array(cod)[k] == c.ravel()
    i = np.where(ok, k + 1, 0).reshape(c.shape)          # 0 = fora
    Image.fromarray(np.dstack([i >> 8, i & 255, u * 100]).astype('uint8')).save(os.path.join(D, 'malha', os.path.basename(f)[6:-4] + '.webp'), lossless=True, quality=100, method=6)
anos = list(range(2013, 2026)); n = len(cod)
car, val, are = (np.zeros((n, 13)) for _ in range(3)); sem = collections.Counter()
arqs = [os.path.join(V, 'figuras', 'preliminar_2013_2025', 'numeros_30m.csv')] if TESTE else [os.path.join(V, 'figuras', 'estatisticas_municipios_territorios', f'mun_terr_ft03_{a}.csv') for a in anos]
for f in arqs:
    with open(f, encoding='utf-8-sig') as h:
        for l in csv.DictReader(h):
            j = int(l['ano']) - 2013; i = ind.get(int(l['municipio'])); c, a = float(l['carbono_tC']), float(l['area_ha'])
            v = float(l['area_valor_ha']) if 'area_valor_ha' in l else (a if l['fonte_cod'] != '0' else 0)
            if i is None: sem[(l['ano'], 'C')] += c; sem[(l['ano'], 'ha')] += a; continue
            car[i, j] += c; val[i, j] += v; are[i, j] += a
falta = [a for k, a in enumerate(anos) if not car[:, k].sum()]
if falta and not TESTE: sys.exit(f'faltam anos: {falta}')
if TESTE:
    for m in (car, val, are): m[:, 1:] = m[:, :1]
# biomas e territórios especiais: municípios com 1% ou mais da área dentro (posições) e quantos deles o limite corta (menos de 99% dentro)
REC = {'b1': ('bioma', 'Amazônia'), 'b2': ('bioma', 'Caatinga'), 'b3': ('bioma', 'Cerrado'), 'b4': ('bioma', 'Mata Atlântica'), 'b5': ('bioma', 'Pampa'), 'b6': ('bioma', 'Pantanal'),
       'bap': ('bap', 1), 'aml': ('terr', 1), 'mat': ('terr', 2), 'ama': ('terr', 4), 'lma': ('terr', 8), 'sem': ('terr', 16)}
rec = {}
if not TESTE:
    ult = list(csv.DictReader(open(arqs[-1], encoding='utf-8-sig')))
    for r, (k, b) in REC.items():
        d = np.zeros(n)
        for l in ult:
            i = ind.get(int(l['municipio']))
            if i is not None and (l[k] == b if k == 'bioma' else int(l[k]) & b): d[i] += float(l['area_ha'])
        p = d / np.maximum(are[:, 12], 1); q = np.where(p >= .01)[0]; rec[r] = [q.tolist(), int((p[q] < .99).sum())]; print(r, len(q), rec[r][1])
R = lambda m: np.round(m).astype('int64').tolist()
json.dump(dict(cod=cod, nome=[l['nome'] for l in nomes], uf=[l['uf'] for l in nomes], c=R(car), v=R(val), a=R(are.max(1)), rec=rec, teste=TESTE), open(os.path.join(D, 'dados.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('Gt C por ano', (car.sum(0) / 1e9).round(3)); print('sem município', dict(sem)); print('MB', os.path.getsize(os.path.join(D, 'dados.json')) / 1e6)
t = car[:, 12]; print('quantis do total', np.quantile(t[t > 0], np.linspace(0, 1, 13)).round(-3)); print([int(((t > a * 1e6) & (t <= b * 1e6)).sum()) for a, b in zip([0, .1, .5, 1, 2, 5, 10, 20, 50, 100, 200, 500], [.1, .5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1e9])])

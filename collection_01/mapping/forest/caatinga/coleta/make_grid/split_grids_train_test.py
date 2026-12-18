#!/usr/bin/env python3
"""
Produzido por Geodatin - Dados e Geoinformacao
DISTRIBUIDO COM GPLv2
@author: geodatin

split_grids_train_test.py
=========================
Split espacial treino/teste das GRADES de um bioma, via Poisson-disk sobre os
centroides. Entrega ~30% das grades como teste, espalhadas no espaco (evita
concentrar o teste numa regiao => reduz vazamento por autocorrelacao espacial).

Por padrao processa TODOS os biomas presentes no CSV (um arquivo de saida por
bioma). Use --bioma para restringir a um so.

Entrada:
  - centroids_by_biome.csv (de build_centroids_all_biomes.py): bioma, indice,
    lon, lat, x5880, y5880.
Saida (por bioma):
  - grids_split_<slug>.json : {bioma, test_ratio, n, test:[indices], train:[indices]}
  - grids_split_<slug>.csv  : indice, lon, lat, split (train/test)
  onde <slug> = nome do bioma sem acentos/espacos (ex.: "Mata Atlantica" -> "Mata_Atlantica";
  "Caatinga" -> "Caatinga", compativel com os arquivos existentes).

Distancia medida em metros (x5880/y5880). Reprodutivel via SEED.

Exemplos:
  python split_grids_train_test.py                 # todos os biomas
  python split_grids_train_test.py --bioma Caatinga
  python split_grids_train_test.py --test-ratio 0.25 --seed 7
"""

import argparse
import csv
import json
import os
import unicodedata

import numpy as np
from scipy.spatial.distance import cdist

# ---- Config ---------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_DADOS = os.path.join(os.path.dirname(os.path.dirname(_HERE)), 'dados', 'grids')  # Florestas/dados/grids
os.makedirs(_DADOS, exist_ok=True)
TEST_RATIO    = 0.30
SEED          = 42
CENTROIDS_CSV = os.path.join(_DADOS, 'centroids_by_biome.csv')


def slug(texto):
    """Nome de arquivo seguro: sem acentos, espacos -> '_'. Ex.: 'Amazonia'."""
    nfkd = unicodedata.normalize('NFKD', texto)
    sem_acento = ''.join(c for c in nfkd if not unicodedata.combining(c))
    return '_'.join(sem_acento.split())


def split_points_poisson_disk(coords, test_ratio=0.30, seed=42):
    """Seleciona ~test_ratio dos pontos espalhados (distancia minima r, relaxada).

    coords: array (N,2) em metros. Retorna set de indices (0..N-1) do teste.
    Generaliza a versao row x col para centroides reais.
    """
    n = len(coords)
    n_test = int(round(n * test_ratio))
    if n_test == 0:
        return set()

    rng = np.random.default_rng(seed)

    # Raio inicial: area do bbox por ponto de teste (mesmo criterio da versao grade).
    mins = coords.min(axis=0)
    maxs = coords.max(axis=0)
    area = max((maxs[0] - mins[0]) * (maxs[1] - mins[1]), 1.0)
    r = np.sqrt(area / (n_test * np.pi)) * 1.5

    order = list(rng.permutation(n))
    test = []
    available = order[:]

    # 1. Selecao com distancia minima r (Poisson-disk), relaxando r ate a meta.
    while r >= 1.0 and len(test) < n_test:
        for idx in available:
            if len(test) >= n_test:
                break
            if not test:
                test.append(idx)
            else:
                d = np.linalg.norm(coords[test] - coords[idx], axis=1)
                if np.all(d >= r):
                    test.append(idx)
        r *= 0.85
        available = [i for i in available if i not in test]

    # 2. Fallback: completa maximizando a distancia ao conjunto de teste.
    while len(test) < n_test and available:
        d = cdist(coords[available], coords[test]).min(axis=1)
        best = int(np.argmax(d))
        test.append(available.pop(best))

    return set(test)


def carregar_centroides(caminho):
    """Le o CSV e agrupa por bioma, preservando a ordem de aparicao dos biomas."""
    por_bioma = {}
    with open(caminho, encoding='utf-8') as fp:
        for row in csv.DictReader(fp):
            bioma = row['bioma']
            reg = por_bioma.setdefault(
                bioma, {'idx': [], 'lon': [], 'lat': [], 'xy': []})
            reg['idx'].append(int(row['indice']))
            reg['lon'].append(float(row['lon']))
            reg['lat'].append(float(row['lat']))
            reg['xy'].append([float(row['x5880']), float(row['y5880'])])
    return por_bioma


def processar_bioma(bioma, reg, test_ratio, seed):
    """Gera e salva o split de um bioma. Retorna (n, n_test, n_train)."""
    idx = reg['idx']
    coords = np.array(reg['xy'])
    print(f'{bioma}: {len(idx)} grades')

    test_pos = split_points_poisson_disk(coords, test_ratio, seed)
    test_ids = sorted(idx[i] for i in test_pos)
    train_ids = sorted(idx[i] for i in range(len(idx)) if i not in test_pos)
    print(f'  teste: {len(test_ids)} ({len(test_ids)/len(idx):.1%}) | '
          f'treino: {len(train_ids)}')

    base = os.path.join(_DADOS, f'grids_split_{slug(bioma)}')
    with open(base + '.json', 'w', encoding='utf-8') as fp:
        json.dump({'bioma': bioma, 'test_ratio': test_ratio,
                   'n': len(idx), 'test': test_ids, 'train': train_ids},
                  fp, ensure_ascii=False, indent=2)

    with open(base + '.csv', 'w', newline='', encoding='utf-8') as fp:
        w = csv.writer(fp)
        w.writerow(['indice', 'lon', 'lat', 'split'])
        for i in range(len(idx)):
            w.writerow([idx[i], reg['lon'][i], reg['lat'][i],
                        'test' if i in test_pos else 'train'])

    print(f'  salvo: {base}.json e {base}.csv')
    return len(idx), len(test_ids), len(train_ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--bioma', default=None,
                    help='processa so este bioma (padrao: todos os do CSV)')
    ap.add_argument('--test-ratio', type=float, default=TEST_RATIO,
                    help=f'fracao de teste (padrao {TEST_RATIO})')
    ap.add_argument('--seed', type=int, default=SEED,
                    help=f'semente (padrao {SEED})')
    ap.add_argument('--csv', default=CENTROIDS_CSV,
                    help='caminho do centroids_by_biome.csv')
    args = ap.parse_args()

    por_bioma = carregar_centroides(args.csv)
    assert por_bioma, f'nenhum centroide em {args.csv}'

    if args.bioma:
        assert args.bioma in por_bioma, (
            f'bioma {args.bioma!r} nao esta em {args.csv}. '
            f'Disponiveis: {sorted(por_bioma)}')
        alvos = [args.bioma]
    else:
        alvos = list(por_bioma)

    print(f'biomas a processar: {alvos}')
    total = 0
    for bioma in alvos:
        n, _, _ = processar_bioma(bioma, por_bioma[bioma],
                                  args.test_ratio, args.seed)
        total += n
    print(f'concluido: {len(alvos)} bioma(s), {total} grades no total')


if __name__ == "__main__":
    main()

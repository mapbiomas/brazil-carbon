"""Página Herbáceas: validação agregada por bioma (sem coordenada nem valor por ponto). Números e mapas vêm das pastas integracao/ e painel/.
Uso: python 41_herbaceas.py <validacao_cv_logo_por_bioma.csv> <pasta explorador-biomassa>"""
import csv, json, sys
N = {'Mediana': 'reg', 'Jong original': 'bage', 'Jong recalibrado': 'cd', 'BAP': 'bap',
     'Jong (Bagé)': 'bage', 'Jong (CD)': 'cd'}   # rótulos antigos, ainda nos CSVs gerados antes da troca de nomes
P = {}
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')):
    k = next(v for q, v in N.items() if r['modelo'].startswith(q)); p = P.setdefault(r['painel'].split(' (')[0], {'n': int(r['n']), 'g': int(r['grupos']), 'obs': float(r['obs_media_tC'])})
    p[k] = {'prev': round(float(r['obs_media_tC']) + float(r['MD']), 3), **{a: float(r[b]) for a, b in (('fator', 'fator_tipico'), ('razao', 'razao_vs_mediana'), ('mad', 'MAD'), ('nivel', 'quantidade'), ('lugar', 'alocacao'))}}
json.dump(P, open(sys.argv[2] + '/herbaceas/validacao.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print({k: list(v) for k, v in P.items()})

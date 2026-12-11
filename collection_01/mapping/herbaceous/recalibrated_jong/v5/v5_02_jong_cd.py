"""v5_02: fluxo 2, Jong (Carbon Data), degrau 2 da escada. O degrau 1 (E0 da Eliana) recalibrado na base Carbon Data.

  E0        o mesmo do módulo comum, CLOUD_COVERAGE < 40 (igual à calibração v4: os coeficientes v4 valem);
            clamp(0, 20000) kg MS/ha por cena (= 9,4 t C/ha): só corta E0 acima de tudo o que a calibração viu
            (máx. 11.717 nas 198 unidades), então ajuste e validação não mudam; evita explosões de cenas ruins
  Caatinga  (fev-abr) pixel sem nenhuma cena < 40 na estação recebe o composto < 80 (β da Caatinga ≈ −0,01)
  modelo    ln B = a′ + β·ln E0 por estrato (bioma IBGE 2026; pixels 7/11 do ano = 'Úmido'; fora dos biomas = global),
            × Duan do estrato; coeficientes 03_saidas/28_coeficientes_v4.csv, base 'v4 canônica', degrau 3b
  estação   a mesma da Eliana (tabela por bioma do módulo comum); banda = ano de início
  MODO      'mensal'  (a): E0 médio de cada mês da estação -> modelo -> média dos meses (como a calibração, pixel-mês)
            'estacao' (b): E0 médio das cenas da estação -> modelo uma vez (como a Eliana compõe)
  carbono   × 0,47 ÷ 1000 -> t C/ha, sem teto na saída
Uso na integração v1: herbáceas de Amazônia, Cerrado e Caatinga. Exportado para o Brasil inteiro.
Saída: BRASIL_v5/jong_cd (cartas) e BRASIL_v5/jong_cd_brasil (13 bandas b2013..b2025, float32).

Uso:
  py v5_02_jong_cd.py --enviar --carta SF-23-V-A [--modo mensal|estacao]
  py v5_02_jong_cd.py --agendar | --status | --nacional
"""
import os, sys
import ee
import numpy as np
import pandas as pd
import v5_00_e0_comum as C

FLUXO = 'jong_cd'
NUVEM = 40
# decisões do usuário (10/12, sessão da v5):
TETO_E0 = 20000  # kg MS/ha por cena (= 9,4 t C/ha); acima do maior E0 das 198 unidades (11.717): não toca a calibração
GRUPOS_PREENCHE = {'fev-abr'}  # Caatinga: onde < 40 não tem cena na estação, preenche com < 80
NUVEM_PREENCHE = 80
MODO = 'mensal'  # (a), escolhido pelo usuário
for i, x in enumerate(sys.argv):  # --modo antes do argparse comum
    if x == '--modo':
        MODO = sys.argv[i + 1]; del sys.argv[i:i + 2]; break
assert MODO in ('mensal', 'estacao'), MODO
CSV_COEF = os.path.join(C.S, '28_coeficientes_v4.csv')
BASE_COEF, DEGRAU = 'v4 canônica', '3b bioma: a+β·E0 (pp)'
CLASSES_UMIDO = [7, 11]

_t = pd.read_csv(CSV_COEF, encoding='utf-8')
_t = _t[(_t.base == BASE_COEF) & (_t.degrau == DEGRAU)].set_index('bioma')
COEF = {b: (float(r.intercepto) + np.log(float(r.duan)), float(r.b_lnE0)) for b, r in _t.iterrows()}  # a′ + ln Duan, β
assert set(C.NOMES_BIOMA + ['Úmido', '(global)']) <= set(COEF), COEF.keys()


def coef_img(geom, ano, idx):
    img = ee.Image.constant(COEF['(global)'][idx])
    for b in C.NOMES_BIOMA:
        img = img.where(C.regiao_bioma(b, geom), COEF[b][idx])
    um = C.COL11.select(f'classification_{ano}').remap(CLASSES_UMIDO, [1] * len(CLASSES_UMIDO), 0)
    return img.where(um.eq(1), COEF['Úmido'][idx]).toFloat()


def modelo(e0, A, B):
    return A.add(B.multiply(e0.log())).exp()  # kg MS/ha, Duan embutido em A


def _kg(geom, ano, grupo, A, B, modo, nuvem):
    if modo == 'estacao':
        ini, fim = C.periodo(ano, grupo)
        return modelo(C.media(C.hls_e0(geom, ini, fim, nuvem, TETO_E0)), A, B)
    ms = []
    for y, m in C.meses(ano, grupo):
        ini = ee.Date.fromYMD(y, m, 1)
        ms.append(modelo(C.media(C.hls_e0(geom, ini, ini.advance(1, 'month'), nuvem, TETO_E0)), A, B).rename('e0'))
    return ee.ImageCollection(ms).mean()


def estacao(geom, ano, grupo, A, B, modo):
    kg = _kg(geom, ano, grupo, A, B, modo, NUVEM)
    if grupo in GRUPOS_PREENCHE:  # pixel sem nenhuma cena < 40 na estação -> composto < 80 (só ali)
        kg = kg.unmask(_kg(geom, ano, grupo, A, B, modo, NUVEM_PREENCHE))
    return kg.multiply(C.FC).divide(1000)


def imagem(geom, carta=None, biomas=None, modo=None):
    modo = modo or MODO
    if biomas is None:
        biomas = C.biomas_de(geom, carta)
    bs, dom = biomas
    bandas = []
    for y in C.ANOS:
        A, B = coef_img(geom, y, 0), coef_img(geom, y, 1)
        bandas.append(C.por_estacao(geom, bs, dom, lambda g, y=y, A=A, B=B: estacao(geom, y, g, A, B, modo))
                      .rename(f'b{y}').toFloat())
    return ee.Image.cat(bandas).updateMask(C.mascara_frouxa()).clip(geom)


PROPS = {'fluxo': 'Jong (Carbon Data)', 'degrau': 2, 'versao': 'v5', 'unidade': 't C/ha', 'fator_C': C.FC,
         'teto_kg_MS_ha_por_cena': TETO_E0, 'nuvem_max': NUVEM,
         'preenchimento': f'estação {",".join(sorted(GRUPOS_PREENCHE))}: pixel sem cena < {NUVEM} usa < {NUVEM_PREENCHE}',
         'modo': MODO,
         'composicao': {'mensal': 'modelo por mês da estação, média dos meses',
                        'estacao': 'modelo sobre a média das cenas da estação'}[MODO],
         'coeficientes': f'28_coeficientes_v4.csv | {BASE_COEF} | {DEGRAU} | sha1 {C.sha1(CSV_COEF)}',
         'imagens': 'HLS L30+S30 v002, Fmask 0-3, Roy OLI->ETM+',
         'sha1_script': C.sha1(os.path.abspath(__file__)), 'sha1_comum': C.sha1(C.__file__),
         'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, C.CLASSES)) + ' Col11'}

if __name__ == '__main__':
    a = C.argumentos(__doc__)
    if a.enviar or a.agendar or a.status or a.nacional:
        C.Agendador(FLUXO, lambda g, c: imagem(g, c), PROPS, a).roda()
    else:
        print(__doc__)

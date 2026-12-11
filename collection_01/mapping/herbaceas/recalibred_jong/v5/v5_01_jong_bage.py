"""v5_01: fluxo 1, Jong (Bagé), degrau 1 da escada. A equação da Eliana, o mais fiel possível ao herbaceas_geral.js.

Para conferir contra o herbaceas_geral.js (Eliana Fonseca), linha a linha:
  imagens   HLS L30 + S30 v002 (no lugar do Landsat C2; decisão do usuário), CLOUD_COVERAGE < 80
  nuvem     Fmask bits 0-3 = 0 (equivalente ao QA_PIXEL bits 1-4 do Landsat)
  OLI       Roy 2016 invertido, OLI -> ETM+
  por cena  E0 = exp(5,8195 + 26,1616·red + 21,6240·swir1 − 48,9521·swir2), clamp(0, 3000) kg MS/ha
  estação   média das cenas da estação de crescimento do bioma (col.mean()); banda = ano de início
  carbono   × 0,5 (fator da Eliana; decisão do usuário em 10/12) ÷ 1000 -> t C/ha
Uso na integração v1: herbáceas da Mata Atlântica e do Pampa. Exportado para o Brasil inteiro (comparação).
Saída: BRASIL_v5/jong_bage (cartas) e BRASIL_v5/jong_bage_brasil (13 bandas b2013..b2025, float32).

Uso:
  py v5_01_jong_bage.py --enviar --carta SF-23-V-A    (1 carta pelo mbsa)
  py v5_01_jong_bage.py --agendar                      (549 cartas pelo mbsa; no fim dispara a imagem nacional)
  py v5_01_jong_bage.py --status | --nacional
As janelas de teste ficam em v5_03_checar_janelas.py (os dois fluxos juntos).
"""
import os
import ee
import v5_00_e0_comum as C

FLUXO = 'jong_bage'
NUVEM = 80
TETO = 3000
FC = 0.5  # fator da Eliana (decisão do usuário, 10/12); o Jong (CD) usa 0,47


def estacao(geom, ano, grupo):
    """t C/ha: média das cenas da estação, E0 com clamp por cena."""
    ini, fim = C.periodo(ano, grupo)
    return C.media(C.hls_e0(geom, ini, fim, NUVEM, TETO)).multiply(FC).divide(1000)


def imagem(geom, carta=None, biomas=None):
    if biomas is None:
        biomas = C.biomas_de(geom, carta)
    bs, dom = biomas
    bandas = [C.por_estacao(geom, bs, dom, lambda g, y=y: estacao(geom, y, g)).rename(f'b{y}').toFloat() for y in C.ANOS]
    return ee.Image.cat(bandas).updateMask(C.mascara_frouxa()).clip(geom)


PROPS = {'fluxo': 'Jong (Bagé)', 'degrau': 1, 'versao': 'v5', 'unidade': 't C/ha', 'fator_C': FC,
         'teto_kg_MS_ha_por_cena': TETO, 'nuvem_max': NUVEM, 'composicao': 'média das cenas da estação do bioma',
         'imagens': 'HLS L30+S30 v002, Fmask 0-3, Roy OLI->ETM+',
         'sha1_script': C.sha1(os.path.abspath(__file__)), 'sha1_comum': C.sha1(C.__file__),
         'mascara': 'uniao 2013-2025 classes ' + '/'.join(map(str, C.CLASSES)) + ' Col11'}

if __name__ == '__main__':
    a = C.argumentos(__doc__)
    if a.enviar or a.agendar or a.status or a.nacional:
        C.Agendador(FLUXO, lambda g, c: imagem(g, c), PROPS, a).roda()
    else:
        print(__doc__)

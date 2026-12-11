"""Integração v1: carbono_agb_integrado_beta_v1_0, a versão-base sem filtro (rascunho de 10/12/2026).

Regra, decidida pelo usuário em 09 e 10/12/2026 (ver ../ATBD_INTEGRACAO.md, seção 3). Em cada pixel e ano, a classe
da Col. 11 daquele ano e o bioma IBGE 2026 escolhem a fonte:
  floresta   3, 4, 5, 6, 49               GT do bioma, sem LandTrendr
  herbácea   7, 11, 12, 29, 50, 77, 84     Jong (CD) v5 em Amazônia, Cerrado e Caatinga;
                                          Jong (Bagé) v5 em Mata Atlântica e Pampa
  pastagem   15, 21                       LAPIG recalculado do uGPP
  agricult.  9, 20, 35, 39, 40, 41, 46, 47, 48, 62   Embrapa
  zero       23, 24, 25, 30, 31, 32, 33, 75          0
  BAP        dentro do limite da BAP (FEATURE_ID 3), só nas classes nativas: BAP florestal + herbáceo, somados.
Onde a fonte não tem valor, o pixel fica sem dado (fonte 0). O gapfill é a _ft01 (integ_02).

Saída: agb_YYYY em float32 (t C/ha) e fonte_YYYY em uint8. A integração ESPERA a v5 das herbáceas; até lá, só
teste em memória com herb_teste=True, que usa o Jong (CD) v4 em todas as herbáceas.

Uso:
  py integ_01_beta_v1_0.py --faltando      lista as entradas que ainda não existem
  (teste em memória: integ_00_teste_memoria.py)
"""
import ee

R = 'projects/mapbiomas-brazil/assets/CARBON/MAPPING/'
E = R + 'public_final_assets/entregas/'
AUX = R + 'public_final_assets/auxiliares/'
EPI = R + 'public_final_assets/entregas_pre_integracao/'
ANOS = list(range(2013, 2026))

# (asset, padrão da banda)
FLORESTA = {
    'Amazônia': (EPI + 'amazonia_carbono_eba_sdarv_v1_interp', 'carbono_{y}'),        # TODO congelar em entregas/
    'Cerrado': (EPI + 'cerrado_carbono_ifn_sdarv_v1', 'carbono_{y}'),                   # TODO congelar em entregas/
    'Caatinga': (E + 'florestal_caatinga_gt_v1', 'b{y}'),
    'Mata Atlântica': (R + 'COLLECTION_00/MATAATLANTICA_FOREST/GENERAL/IFN030m_MA_v3_carbono', 'agb_carbon_{y}'),  # TODO
    'Pampa': (R + 'COLLECTION_00/PAMPA_FOREST/GENERAL/IFN030m_PAMPA_v3_carbono', 'agb_carbon_{y}'),               # TODO
}
# Herbáceas v5. Decisão do usuário (11/12 ~00h40): consumir as CARTAS direto, sem esperar os nacionais.
# 'cartas:{F}' = mosaico de HERBACEAS/BRASIL_v5/{F} (originais) + {F}_f (refeitas com filtro de cena, têm precedência);
# uma imagem por carta (distinct 'carta': original × _rm da redundância da v5 vira uma só).
PASTA_V5 = R + 'HERBACEAS/BRASIL_v5/'
HERB_CD = ('cartas:jong_cd', 'b{y}')         # Jong (Carbon Data) v5
HERB_BAGE = ('cartas:jong_bage', 'b{y}')     # Jong (Bagé) v5 (só entra em MA e Pampa)
HERB_CD_NAC = (PASTA_V5 + 'jong_cd_brasil', 'b{y}')       # nacionais: não usados nesta rodada
HERB_BAGE_NAC = (PASTA_V5 + 'jong_bage_brasil', 'b{y}')
HERB_FONTE = 'cartas v5 (mosaico direto)'
HERB_V4 = (R + 'HERBACEAS/BRASIL_v4/eq_3b_brasil', 'b{y}')   # só para teste
BAP_FL = (R + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_florestal_v1', 'agb_carbon_{y}')
BAP_HB = (R + 'COLLECTION_00/BAP_ENTREGA/BAP_carbono_herbaceo_v1', 'agb_carbon_{y}')
PAST = (E + 'pastagem_mosaico_brasil_lapigugpp_v1', 'b{y}')
# v2 (só biomassa aérea, fator C 0,47), conferida em 2026-12-11 (conferido=true, bandas b2013–b2025)
AGRI_V2 = (E + 'agricultura_brasil_embrapa_v2', 'b{y}')
AGRI_V1 = (E + 'agricultura_brasil_embrapa_v1', 'b{y}')  # mantida só para comparação
AGRI = AGRI_V2

C_FLOR, C_HERB, C_PAST = [3, 4, 5, 6, 49], [7, 11, 12, 29, 50, 77, 84], [15, 21]
C_AGRI = [9, 20, 35, 39, 40, 41, 46, 47, 48, 62]
C_ZERO = [23, 24, 25, 30, 31, 32, 33, 75]
COD = {'Amazônia': 1, 'Cerrado': 2, 'Caatinga': 3, 'Mata Atlântica': 4, 'Pampa': 5,
       'BAP': 10, 'Jong CD': 20, 'Jong Bagé': 21, 'LAPIG uGPP': 30, 'Embrapa': 40, 'zero': 90}

COL11 = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')


def existe(p):
    if p.startswith('cartas:'):
        p = PASTA_V5 + p.split(':', 1)[1]          # a pasta das cartas originais
    try:
        ee.data.getAsset(p)
        return True
    except ee.EEException:
        return False


def colecao_cartas(F):
    """ImageCollection com uma imagem por carta: a refeita ({F}_f) onde houver, senão a original."""
    orig = ee.ImageCollection(ee.ImageCollection(PASTA_V5 + F).distinct('carta'))
    ref = ee.ImageCollection(ee.ImageCollection(PASTA_V5 + F + '_f').distinct('carta'))
    return ee.ImageCollection(orig.filter(ee.Filter.inList('carta', ref.aggregate_array('carta')).Not()).merge(ref))


_MOSAICO = {}


def imagem_fonte(p):
    if p.startswith('cartas:'):
        F = p.split(':', 1)[1]
        if F not in _MOSAICO:
            _MOSAICO[F] = colecao_cartas(F).mosaic()
        return _MOSAICO[F]
    return ee.Image(p)


def entradas(herb_teste=False):
    hcd, hbg = (HERB_V4, HERB_V4) if herb_teste else (HERB_CD, HERB_BAGE)
    L = [('floresta ' + b, v) for b, v in FLORESTA.items()] + [
        ('herb Jong CD', hcd), ('herb Jong Bagé', hbg), ('BAP florestal', BAP_FL), ('BAP herbáceo', BAP_HB),
        ('pastagem/mosaico', PAST), ('agricultura', AGRI)]
    return [(n, v[0] if v else None) for n, v in L]


def banda(fonte, y):
    return imagem_fonte(fonte[0]).select(fonte[1].format(y=y)).toFloat()


HERB_MA_PAMPA = ('jong_bage', 'jong_cd')   # regra atual × alternativa pendente de decisão do usuário (10/12)


def montar_ano(y, herb_teste=False, herb_ma_pampa='jong_bage'):
    """Devolve (agb_y, fonte_y) da beta_v1_0 para o ano y, em memória.

    herb_ma_pampa: 'jong_bage' (regra atual) ou 'jong_cd' (alternativa: Jong CD também na Mata Atlântica e no Pampa).
    """
    assert herb_ma_pampa in HERB_MA_PAMPA, herb_ma_pampa
    hcd, hbg = (HERB_V4, HERB_V4) if herb_teste else (HERB_CD, HERB_BAGE)
    cod_ma_pampa = COD['Jong Bagé']
    if herb_ma_pampa == 'jong_cd':
        hbg, cod_ma_pampa = hcd, COD['Jong CD']
    biomas = ee.FeatureCollection(AUX + 'biomas_ibge_2026')
    bap = ee.Image(0).paint(ee.FeatureCollection(AUX + 'bap_pantanal_planalto')
                            .filter(ee.Filter.eq('FEATURE_ID', 3)), 1).eq(1)
    k = COL11.select(f'classification_{y}')

    def em(cls):
        return k.remap(cls, [1] * len(cls), 0).eq(1)

    def no_bioma(nome):
        return ee.Image(0).paint(biomas.filter(ee.Filter.eq('NM_BIOMA', nome)), 1).eq(1)

    agb = ee.Image(0).toFloat().updateMask(0)
    fon = ee.Image(0).toByte()

    def por(mask, val, cod):
        nonlocal agb, fon
        m = mask.And(val.mask().gt(0))
        agb = agb.unmask(0).where(m, val).updateMask(agb.mask().gt(0).Or(m))
        fon = fon.where(m, cod)

    fora_bap = bap.Not()
    for b, f in FLORESTA.items():
        por(em(C_FLOR).And(no_bioma(b)).And(fora_bap), banda(f, y), COD[b])
    if hcd:
        for b in ['Amazônia', 'Cerrado', 'Caatinga']:
            por(em(C_HERB).And(no_bioma(b)).And(fora_bap), banda(hcd, y), COD['Jong CD'])
    if hbg:
        for b in ['Mata Atlântica', 'Pampa']:
            por(em(C_HERB).And(no_bioma(b)).And(fora_bap), banda(hbg, y), cod_ma_pampa)
    fl, hb = banda(BAP_FL, y), banda(BAP_HB, y)
    soma = fl.unmask(0).add(hb.unmask(0)).updateMask(fl.mask().gt(0).Or(hb.mask().gt(0)))
    por(em(C_FLOR + C_HERB).And(bap), soma, COD['BAP'])
    por(em(C_PAST), banda(PAST, y), COD['LAPIG uGPP'])
    por(em(C_AGRI), banda(AGRI, y), COD['Embrapa'])
    por(em(C_ZERO), ee.Image(0).toFloat(), COD['zero'])
    return agb.toFloat().rename(f'agb_{y}'), fon.rename(f'fonte_{y}')


def montar(herb_teste=False, herb_ma_pampa='jong_bage'):
    """Imagem com agb_2013..2025 e fonte_2013..2025, em memória, com a propriedade herb_ma_pampa."""
    pares = [montar_ano(y, herb_teste, herb_ma_pampa) for y in ANOS]
    return ee.Image.cat([p[0] for p in pares] + [p[1] for p in pares]).set('herb_ma_pampa', herb_ma_pampa)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--faltando', action='store_true')
    a = ap.parse_args()
    ee.Initialize(project='mapbiomas-brazil')
    for n, p in entradas():
        print(('OK    ' if p and existe(p) else 'FALTA ') + n, p or '(ainda não existe)')

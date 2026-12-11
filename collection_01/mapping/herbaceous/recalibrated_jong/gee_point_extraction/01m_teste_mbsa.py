"""01m: teste mínimo do mbsa (MapBiomas Super Accounts), separado do export real.

Uso:
  py 01m_teste_mbsa.py            -> só checa (pacote, token, destino, monta a task); NÃO envia
  py 01m_teste_mbsa.py --enviar   -> envia 1 task pequena (~3 x 3 km, uint8) e espera o resultado

Checa, em ordem:
  1. pacote mbsa instalado (pip install a partir de https://staging-mbsa.ecodebr.com/pkg/)
  2. token configurado (mbsa login ou MBSA_TOKEN/MBSA_API_URL): chamada só de leitura, Client.limits()
  3. pasta de destino existe no GEE
  4. a task monta (máscara frouxa: classes 7/11/12/29/50/77/84, 2013–2025, Col. 11), uint8
Com --enviar: submete pelo mbsa e espera SUCCEEDED. Isso também testa se as contas do pool
leem as entradas (Col. 11 pública e biomas em mapbiomas-workspace) e escrevem no destino.
Doc: https://staging-mbsa.ecodebr.com/docs/
"""
import sys
import time
import ee

PROJETO = 'mapbiomas-brazil'
DESTINO = 'projects/mapbiomas-brazil/assets/mbsa-validacao'  # pasta já usada em testes do mbsa
NOME = 'WS_IPAM_herbaceas_teste_mbsa'
ENVIAR = '--enviar' in sys.argv


def passo(n, txt):
    print(f'[{n}] {txt}')


# 1. pacote
try:
    import mbsa
    passo(1, f'mbsa {getattr(mbsa, "__version__", "?")} instalado')
except ImportError:
    passo(1, 'FALTA o pacote mbsa. Instale com o comando da página https://staging-mbsa.ecodebr.com/pkg/')
    sys.exit(1)

# 2. token (só leitura)
try:
    sa = mbsa.Client()
    lim = sa.limits()
    passo(2, f'token OK; limites: {lim}')
except Exception as e:  # sem token, URL errada ou token inválido
    passo(2, f'FALTA token ou URL ({type(e).__name__}: {e}). Rode: mbsa login --url https://staging-mbsa.ecodebr.com/api/v1')
    sys.exit(1)

# 3. destino
ee.Initialize(project=PROJETO)
try:
    ee.data.getAsset(DESTINO)
    passo(3, f'destino existe: {DESTINO}')
except Exception as e:
    passo(3, f'FALTA a pasta de destino {DESTINO}: {e}')
    sys.exit(1)

# 4. monta a task (pequena, uint8)
col = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3')
biomas = ee.FeatureCollection('projects/mapbiomas-workspace/AUXILIAR/biomas_IBGE_250mil_old')
pantanal = ee.Image(0).paint(biomas.filter(ee.Filter.eq('Bioma', 'Pantanal')), 1)


def interesse(ano):
    c = col.select(f'classification_{ano}')
    return c.remap([7, 11, 12, 29, 50, 77, 84], [1] * 7, 0).rename('m').toByte()


frouxa = ee.ImageCollection([interesse(a) for a in range(2013, 2026)]).max().rename('mascara_frouxa').toUint8()
regiao = ee.Geometry.Point([-44.4, -18.9]).buffer(1500).bounds()  # dentro da carta SF-23-V-A
assert frouxa.bandTypes().getInfo()['mascara_frouxa']['precision'] == 'int', 'tipo não é inteiro'

asset_id = f'{DESTINO}/{NOME}_{time.strftime("%Y%m%d_%H%M%S")}'
task = ee.batch.Export.image.toAsset(
    image=frouxa.set('origem', '01m_teste_mbsa'), description=NOME, assetId=asset_id,
    region=regiao, scale=30, maxPixels=1e9)
passo(4, f'task montada: {asset_id} (uint8, ~3 x 3 km)')

if not ENVIAR:
    print('\nTudo pronto. Nada foi enviado. Para enviar a task de teste: py 01m_teste_mbsa.py --enviar')
    sys.exit(0)

# 5. envia e espera
h = sa.submit(task)  # nunca task.start()
passo(5, f'enviada: {h}  {h.url}')
final = h.wait(poll_seconds=30)
passo(6, f'estado final: {final["state"]}  erro: {final.get("errorMessage")}')

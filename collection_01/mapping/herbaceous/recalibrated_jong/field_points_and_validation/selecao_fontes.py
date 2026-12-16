"""Regras de seleção por fonte, lidas de 01_dados/restrito/selecao_fontes.csv (colunas: regra, fonte_codigo, detalhe, bioma, referencia).

Regras usadas pelos scripts desta pasta:
  coordenada_sede       a coordenada é a da sede ou estação, não a da parcela
  carga_combustivel     carga de combustível, que inclui serapilheira
  fora_criterios        valor que não é medição direta em campo nativo
  fora_tratamento       detalhe = expressão regular dos tratamentos que ficam fora
  so_tratamento         detalhe = início do tratamento que entra; os outros ficam fora
  fora_texto            detalhe = expressão regular procurada no texto da medição
  umido                 início do código das fontes de campo úmido ou várzea
  calibracao_jong       início do código dos dados de calibração do modelo Jong
  coluna_antiga         fonte_codigo = nome de coluna das tabelas extraídas antes de 16/12/2026; detalhe = nome atual
  maior_fonte           início do código da fonte com mais medições, para o teste sem ela
  sitio_sem_pureza      sítio de savana que entra sem o filtro de pureza numa análise de sensibilidade
  contexto              fonte lida para contexto, sem medição de biomassa por sítio; detalhe = o que ela mede
"""
import os
import pandas as pd

_D = os.path.dirname(os.path.abspath(__file__))
REGRAS = pd.read_csv(os.path.join(_D, '..', '01_dados', 'restrito', 'selecao_fontes.csv'), dtype=str, keep_default_na=False)


def ler(caminho, **k):
    """pd.read_csv com os nomes de coluna atuais."""
    return pd.read_csv(caminho, **k).rename(columns=dict(zip(codigos('coluna_antiga'), linhas('coluna_antiga').detalhe)))


def linhas(regra):
    return REGRAS[REGRAS.regra == regra]


def codigos(regra):
    return linhas(regra).fonte_codigo.tolist()


def fora_dos_criterios(fonte, tratamento):
    """True nas medições que ficam fora pela fonte ou pelo tratamento (fonte e tratamento: Series alinhadas)."""
    fora = fonte.isin(codigos('fora_criterios'))
    for r in linhas('fora_tratamento').itertuples():
        fora |= (fonte == r.fonte_codigo) & tratamento.str.match(r.detalhe)
    for r in linhas('so_tratamento').itertuples():
        fora |= (fonte == r.fonte_codigo) & ~tratamento.str.startswith(r.detalhe)
    return fora


def fora_pelo_texto(fonte, texto):
    """Como fora_dos_criterios, para a base em que o tratamento só aparece no texto da medição."""
    fora = fonte.isin(codigos('fora_criterios'))
    for r in linhas('fora_texto').itertuples():
        fora |= (fonte == r.fonte_codigo) & texto.str.contains(r.detalhe)
    return fora

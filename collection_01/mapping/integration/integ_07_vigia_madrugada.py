"""Vigia da madrugada (10→11/12/2026): espera as entradas, dispara as duas versões-base e encadeia o _ft01.

OK do usuário dado em 10/12 à noite (via orquestradora): "queria dar o meu ok já agora, para acordar já com essa e
outras coisas prontas". Nomes: opção B, escolhida pelo usuário nesta sessão (integ_03.NOMES).

A cada 10 min:
  1. espera as entradas: HERBACEAS/BRASIL_v5/jong_bage_brasil e jong_cd_brasil existirem (com b2013..b2025) e
     entregas/agricultura_brasil_embrapa_v2 ter a propriedade conferido=true. Se a agricultura for reprovada
     (03_saidas/agri_v2_conferencia_REPROVADA.txt) ou se às 9h de 11/12 ainda faltar entrada: registra e para.
  2. cria a pasta integrado/ se faltar; troca a agricultura para a v2; dispara as bases pela conta Wallace
     (só as que rodam + 1 na espera);
  3. cada base SUCCEEDED → conferência do asset salvo → se passar, dispara o _ft01; se não, para aquela cadeia;
  4. grava tudo em logs/integ_07_vigia.log (stdout) e logs/integ_03_exportar.csv, e o resumo em
     logs/RESUMO_madrugada.md.
Não apaga nada, não cancela nada, não improvisa.
"""
import os, sys, time, datetime, traceback
import ee

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_03_exportar_encadeado as X
I1 = X.I1

CICLO = 600
PRAZO = datetime.datetime(2026, 12, 11, 9, 0)
REPROVADA = os.path.normpath(os.path.join(AQUI, '..', '..', '..', '03_saidas', 'agri_v2_conferencia_REPROVADA.txt'))
RESUMO = os.path.join(AQUI, '..', 'logs', 'RESUMO_madrugada.md')
ANOS_B = [f'b{y}' for y in I1.ANOS]


def log(*a):
    print(X.agora(), *a, flush=True)


def props(p):
    try:
        return ee.data.getAsset(p)
    except ee.EEException:
        return None


def entradas_prontas():
    """Devolve (pronto, faltas, motivo_de_parada)."""
    if os.path.exists(REPROVADA):
        return False, [], f'agricultura v2 REPROVADA ({REPROVADA})'
    faltas = []
    for nome, (p, _) in (('herbáceas Jong (CD) v5', I1.HERB_CD), ('herbáceas Jong (Bagé) v5', I1.HERB_BAGE)):
        a = props(p)
        if a is None:
            faltas.append(f'{nome}: {p} ainda não existe')
            continue
        bandas = [b['id'] for b in a.get('bands', [])]
        if not set(ANOS_B) <= set(bandas):
            return False, [], f'{nome}: bandas inesperadas {bandas}'
    a = props(I1.AGRI_V2[0])
    if a is None:
        faltas.append(f'agricultura v2: {I1.AGRI_V2[0]} ainda não existe')
    else:
        if str(a.get('properties', {}).get('conferido', '')).lower() != 'true':
            faltas.append('agricultura v2: existe, mas ainda sem conferido=true')
        bandas = [b['id'] for b in a.get('bands', [])]
        if not set(ANOS_B) <= set(bandas):
            return False, [], f'agricultura v2: bandas inesperadas {bandas}'
    return not faltas, faltas, None


def escrever_resumo(situacao, nota=''):
    linhas = X.ler_log()
    out = [f'# Resumo da madrugada: integração v1 ({X.agora()})', '', f'Situação: {situacao}', '']
    if nota:
        out += [nota, '']
    out += ['| Item | Estado | Task | Asset | Erro / observação |', '|---|---|---|---|---|']
    for l in linhas:
        out.append(f"| {l['item']} | {l['estado']} | {l.get('task_id', '')} | `{l['asset']}` | {l.get('erro', '')} |")
    out += ['', 'Log completo: `integracao_v1/logs/integ_07_vigia.log` e `integ_03_exportar.csv`.']
    os.makedirs(os.path.dirname(RESUMO), exist_ok=True)
    with open(RESUMO, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


def principal():
    log('vigia ligado; nomes:', X.NOMES, '; prazo das entradas:', PRAZO)
    escrever_resumo('esperando as entradas')
    # 1. entradas
    while True:
        try:
            pronto, faltas, parar = entradas_prontas()
        except Exception as e:                   # noqa: BLE001
            log('erro ao checar entradas (tento de novo):', e)
            pronto, faltas, parar = False, ['erro ao checar'], None
        if parar:
            log('PAROU:', parar)
            escrever_resumo('PAROU antes de disparar', parar)
            sys.exit(2)
        if pronto:
            log('entradas prontas')
            break
        if datetime.datetime.now() >= PRAZO:
            msg = 'às 9h ainda faltavam entradas: ' + '; '.join(faltas)
            log('PAROU:', msg)
            escrever_resumo('PAROU: entradas não chegaram até as 9h', msg)
            sys.exit(3)
        log('esperando:', '; '.join(faltas))
        time.sleep(CICLO)

    # 2. preparar
    I1.AGRI = I1.AGRI_V2
    pasta = X.DEST.rstrip('/')
    if not X.existe(pasta):
        ee.data.createAsset({'type': 'FOLDER'}, pasta)
        log('pasta criada:', pasta)
    falta = [n for n, p in I1.entradas() if not (p and X.existe(p))]
    if falta:
        log('PAROU: entradas faltando na hora de montar:', falta)
        escrever_resumo('PAROU antes de disparar', f'entradas faltando: {falta}')
        sys.exit(2)
    log('entradas usadas:', dict(I1.entradas()))

    # 3. cadeias
    linhas = X.ler_log()
    situ = {}
    ultimo = None
    while True:
        for v, n in X.NOMES.items():
            if situ.get(v) in ('fim', 'falhou'):
                continue
            try:
                situ[v] = X.cadeia(v, n, 'conta', linhas)
            except Exception as e:               # noqa: BLE001  transitório: tenta no próximo ciclo
                log('erro', v, e)
                traceback.print_exc()
        if situ != ultimo:
            escrever_resumo(f'andando: {situ}')
            ultimo = dict(situ)
        if all(situ.get(v) in ('fim', 'falhou') for v in X.NOMES):
            break
        time.sleep(CICLO)
    log('FIM', situ)
    escrever_resumo(f'terminou: {situ}')
    sys.exit(0 if all(s == 'fim' for s in situ.values()) else 1)


if __name__ == '__main__':
    principal()

"""Vigia da madrugada (10→11/12/2026): espera as entradas, dispara as duas versões-base e encadeia o _ft01.

OK do usuário dado em 10/12 à noite (via orquestradora): "queria dar o meu ok já agora, para acordar já com essa e
outras coisas prontas". Nomes: opção B, escolhida pelo usuário nesta sessão (integ_03.NOMES).

ATUALIZAÇÃO ~00h40 de 11/12 (usuário, via orquestradora): as herbáceas vêm direto das CARTAS da v5 (sem nacionais);
gatilhos = cartas refeitas (_f) prontas; base pela conta se livre, senão mbsa (prioridade 100; _ft01 99). Ver o bloco
"Decisão do usuário (11/12 ~00h40)" abaixo; o que segue sobre jong_cd_brasil/mosaico MA+Pampa ficou superado.

Regras novas (decisão do usuário ~00h30 de 11/12, via orquestradora, por causa do atraso do Bagé):
  - cada versão anda sozinha, assim que as entradas DELA existirem:
      alt_jongcd (jong_cd): HERBACEAS/BRASIL_v5/jong_cd_brasil + agricultura v2 com conferido=true;
      principal (jong_bage): o mesmo + o mosaico do Bagé só de Mata Atlântica e Pampa (CAMINHO_BAGE). O Bagé só entra
      nesses dois biomas (integ_01.montar_ano), então o mosaico parcial dá o mesmo resultado que o nacional.
  - prazo das entradas: 18h de 11/12 (antes 9h).
  - as estatísticas do explorador saem pelo vigia do explorador (35_explorador_estatisticas.py --vigiar --disparar),
    que descobre cada integrado listando integrado/ assim que ele existe.

A cada 10 min:
  1. confere as entradas de cada versão ainda não iniciada. Se a agricultura for reprovada
     (03_saidas/agri_v2_conferencia_REPROVADA.txt): registra e para tudo. Bandas inesperadas: para aquela versão.
  2. versão pronta → cria integrado/ se faltar e entra na cadeia (integ_03.cadeia): base pela conta Wallace
     (só as que rodam + 1 na espera) → conferência → _ft01 → conferência;
  3. às 18h, versão que ainda não tinha entradas fica como 'não chegou'; as cadeias já em andamento seguem;
  4. grava tudo em logs/integ_07_stdout.log, logs/integ_03_exportar.csv e o resumo em logs/RESUMO_madrugada.md.
O estado das cadeias fica em integ_03_exportar.csv: reiniciar o vigia não reenvia nada.
Não apaga nada, não cancela nada, não improvisa.
"""
import os, sys, time, datetime, traceback
import ee

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import integ_03_exportar_encadeado as X
I1 = X.I1

CICLO = 600
PRAZO = datetime.datetime(2026, 12, 11, 18, 0)
REPROVADA = os.path.normpath(os.path.join(AQUI, '..', '..', '..', '03_saidas', 'agri_v2_conferencia_REPROVADA.txt'))
RESUMO = os.path.join(AQUI, '..', 'logs', 'RESUMO_madrugada.md')
# Decisão do usuário (11/12 ~00h40): a integração consome as CARTAS da v5 direto (integ_01.colecao_cartas), sem esperar
# os nacionais. Gatilhos:
#   alt_jongcd: as cartas de 33_v5_refazer_jong_cd.txt existem em jong_cd_f;
#   principal:  o mesmo + as cartas do Bagé refeitas que tocam MA/Pampa existem em jong_bage_f
#               (lista da sessão da v5 em 33_v5_refazer_jong_bage_ma_pampa.txt; sem ela, refazer_jong_bage ∩ MA/Pampa
#               pela tabela 33_v5_cartas_biomas.csv).
# Antes de disparar: o mosaico tem as 549 cartas (uma imagem por carta, com b2013..b2025).
HERB = os.path.normpath(os.path.join(AQUI, '..', '..', 'herbacias_recalibracao', 'herbaceas_eliana_recal', '03_saidas'))
REFAZER = {'jong_cd': [os.path.join(HERB, '33_v5_refazer_jong_cd.txt')],
           'jong_bage': [os.path.join(HERB, '33_v5_refazer_jong_bage_ma_pampa.txt'),
                         os.path.join(HERB, '33_v5_refazer_jong_bage.txt')]}
CARTAS_BIOMAS = os.path.join(HERB, '33_v5_cartas_biomas.csv')
N_CARTAS = 549
MA_PAMPA = ('Mata Atlântica', 'Pampa')
ANOS_B = [f'b{y}' for y in I1.ANOS]
HERB_CD = ('cartas:jong_cd', 'b{y}')
HERB_BAGE = ('cartas:jong_bage', 'b{y}')
COBERTURA_OK = {}            # F -> True quando a cobertura de 549 já foi conferida (não refaz a cada ciclo)


def log(*a):
    print(X.agora(), *a, flush=True)


def props(p):
    try:
        return ee.data.getAsset(p)
    except ee.EEException:
        return None


def ler_lista(arq):
    with open(arq, encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]


def cartas_ma_pampa():
    import csv
    with open(CARTAS_BIOMAS, encoding='utf-8') as f:
        return {r['carta'] for r in csv.DictReader(f) if any(b in MA_PAMPA for b in r['biomas'].split('|'))}


def lista_refazer(F):
    """Cartas que precisam estar na pasta {F}_f. Devolve (lista, origem) ou (None, motivo)."""
    if F == 'jong_cd':
        arq = REFAZER[F][0]
        return (ler_lista(arq), os.path.basename(arq)) if os.path.exists(arq) else (None, f'{arq} não existe')
    proprio, geral = REFAZER[F]
    if os.path.exists(proprio):
        return ler_lista(proprio), os.path.basename(proprio)
    if os.path.exists(geral) and os.path.exists(CARTAS_BIOMAS):
        mp = cartas_ma_pampa()
        return [c for c in ler_lista(geral) if c in mp], f'{os.path.basename(geral)} ∩ MA/Pampa'
    return None, 'lista do Bagé MA/Pampa ainda não existe'


def checar_cartas(F, nome):
    """Devolve (ok, falta, parar)."""
    lista, origem = lista_refazer(F)
    if lista is None:
        return False, f'{nome}: {origem}', None
    feitas = set(ee.ImageCollection(I1.PASTA_V5 + F + '_f').aggregate_array('carta').getInfo()) if lista else set()
    faltam = [c for c in lista if c not in feitas]
    if faltam:
        return False, f'{nome}: {len(lista) - len(faltam)}/{len(lista)} cartas refeitas em {F}_f ({origem})', None
    if not COBERTURA_OK.get(F):
        col = I1.colecao_cartas(F)
        n = col.aggregate_count_distinct('carta').getInfo()
        nb = col.map(lambda i: i.set('nb', i.bandNames().size())).aggregate_min('nb').getInfo()
        bandas = col.first().bandNames().getInfo()
        if n != N_CARTAS:
            return False, f'{nome}: mosaico com {n} de {N_CARTAS} cartas', None
        if not set(ANOS_B) <= set(bandas) or (nb or 0) < len(ANOS_B):
            return False, None, f'{nome}: cartas com bandas inesperadas ({bandas}, mínimo {nb})'
        COBERTURA_OK[F] = True
        log(f'{nome}: mosaico conferido, {n} cartas, {len(lista)} refeitas em {F}_f ({origem}), bandas ok')
    return True, None, None


def checar_agri():
    a = props(I1.AGRI_V2[0])
    if a is None:
        return False, f'agricultura v2: {I1.AGRI_V2[0]} ainda não existe', None
    bandas = [b['id'] for b in a.get('bands', [])]
    if not set(ANOS_B) <= set(bandas):
        return False, None, f'agricultura v2: bandas inesperadas {bandas}'
    if str(a.get('properties', {}).get('conferido', '')).lower() != 'true':
        return False, 'agricultura v2: existe, mas ainda sem conferido=true', None
    return True, None, None


def entradas_da_versao(variante):
    """Devolve (pronto, faltas, parar, bage)."""
    if os.path.exists(REPROVADA):
        return False, [], f'agricultura v2 REPROVADA ({REPROVADA})', None
    testes = [checar_agri(), checar_cartas('jong_cd', 'herbáceas Jong (CD) v5')]
    if variante == 'jong_bage':
        testes.append(checar_cartas('jong_bage', 'herbáceas Jong (Bagé) v5 MA/Pampa'))
    faltas = []
    for ok, falta, parar in testes:
        if parar:
            return False, [], parar, None
        if not ok:
            faltas.append(falta)
    return not faltas, faltas, None, (HERB_BAGE[0] if variante == 'jong_bage' else None)


def ajustar_entradas(variante, bage):
    """Prepara o integ_01 para a versão: agricultura v2, CD em cartas e o Bagé em cartas (só usado em MA e Pampa)."""
    I1.AGRI = I1.AGRI_V2
    I1.HERB_CD = HERB_CD
    I1.HERB_BAGE = (bage, 'b{y}') if bage else None


def entradas_faltando(variante):
    ignorar = {'herb Jong Bagé'} if variante == 'jong_cd' else set()
    return [n for n, p in I1.entradas() if n not in ignorar and not (p and I1.existe(p))]


def escrever_resumo(situacao, nota=''):
    linhas = X.ler_log()
    out = [f'# Resumo da madrugada: integração v1 ({X.agora()})', '', f'Situação: {situacao}', '']
    if nota:
        out += [nota, '']
    out += ['| Item | Estado | Task | Asset | Erro / observação |', '|---|---|---|---|---|']
    for l in linhas:
        out.append(f"| {l['item']} | {l['estado']} | {l.get('task_id', '')} | `{l['asset']}` | {l.get('erro', '')} |")
    out += ['', 'Estatísticas do explorador: vigia 35_explorador_estatisticas.py (descobre cada integrado em integrado/).',
            'Log completo: `integracao_v1/logs/integ_07_stdout.log` e `integ_03_exportar.csv`.']
    os.makedirs(os.path.dirname(RESUMO), exist_ok=True)
    with open(RESUMO, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


PAUSADAS = {'jong_cd'}   # alt_jongcd cancelada por inteiro pelo usuário (11/12 ~11h35); fica para depois


def principal():
    log('vigia ligado (regras de 11/12 00h30: versões independentes, Bagé só MA+Pampa); nomes:', X.NOMES,
        '; prazo das entradas:', PRAZO)
    linhas = X.ler_log()
    # versão que já tem registro no log de exports já tinha entradas: retoma direto na cadeia
    situ = {v: 'andando' for v, n in X.NOMES.items() if X.registro(linhas, n)}
    bage_usado = {}
    if situ:
        log('retomando pelo log de exports:', list(situ), '(o _ft01 lê o asset salvo; não reenvia nada)')
    escrever_resumo(f'esperando as entradas: {situ or "nenhuma versão iniciada"}')
    ultimo = None
    plat = {}
    while True:
        for v, n in X.NOMES.items():
            if v in PAUSADAS:
                situ[v] = 'pausada'
                continue
            if situ.get(v) in ('fim', 'falhou', 'não chegou', 'pausada'):
                continue
            if v not in situ:                    # ainda não iniciada: confere as entradas dela
                try:
                    pronto, faltas, parar, bage = entradas_da_versao(v)
                except Exception as e:           # noqa: BLE001  transitório
                    log('erro ao checar entradas', v, e)
                    continue
                if parar:
                    log('PAROU', v, ':', parar)
                    if 'REPROVADA' in parar and not any(s == 'andando' for s in situ.values()):
                        escrever_resumo('PAROU: agricultura reprovada', parar)
                        sys.exit(2)
                    situ[v] = 'falhou'
                    continue
                if not pronto:
                    if datetime.datetime.now() >= PRAZO:
                        log(v, 'não chegou até o prazo:', '; '.join(faltas))
                        situ[v] = 'não chegou'
                    else:
                        log('esperando', v, ':', '; '.join(faltas))
                    continue
                ajustar_entradas(v, bage)
                falta = entradas_faltando(v)
                if falta:
                    log('PAROU', v, ': entradas faltando na hora de montar:', falta)
                    situ[v] = 'falhou'
                    continue
                pasta = X.DEST.rstrip('/')
                if not X.existe(pasta):
                    ee.data.createAsset({'type': 'FOLDER'}, pasta)
                    log('pasta criada:', pasta)
                log('entradas prontas para', v, ':', dict(I1.entradas()))
                bage_usado[v] = bage
                situ[v] = 'andando'
            ajustar_entradas(v, bage_usado.get(v))
            try:
                # mbsa como via preferida (pedido do usuário 11/12 ~06h40); a conta fica de reserva (_rm vai pela via oposta)
                situ[v] = X.cadeia(v, n, 'mbsa', linhas)
            except Exception as e:               # noqa: BLE001  transitório: tenta no próximo ciclo
                log('erro', v, e)
                traceback.print_exc()
        try:
            import integ_16_plataforma_kg as P16
            P16.cancela_fila_do_par(X.NOMES['jong_bage'], linhas, log)
            P16.acompanhar_pares(X.NOMES['jong_bage'], linhas, log)
            P16.publicar(X.NOMES['jong_bage'], linhas, log)
        except Exception as e:                   # noqa: BLE001
            log('erro ao tornar público', e)
        # versões para a plataforma (kg, kg_classe, t_int) a partir do _ft02 conferido (usuário 11/12 ~12h05)
        for v, n in X.NOMES.items():
            if situ.get(v) == 'fim' and plat.get(v) not in ('fim', 'falhou') and v not in PAUSADAS:
                try:
                    import integ_16_plataforma_kg as P16
                    plat[v] = P16.plataforma(n, linhas, log)
                except Exception as e:           # noqa: BLE001
                    log('erro plataforma', v, e)
                    traceback.print_exc()
        if {**situ, **{'plat_' + k: s for k, s in plat.items()}} != ultimo:
            log('situação:', situ, '| plataforma:', plat)
            escrever_resumo(f'andando: {situ}')
            ultimo = {**situ, **{'plat_' + k: s for k, s in plat.items()}}
        if len(situ) == len(X.NOMES) and all(s in ('fim', 'falhou', 'não chegou', 'pausada') for s in situ.values()) \
                and all(plat.get(v) in ('fim', 'falhou') for v, s in situ.items() if s == 'fim'):
            break
        time.sleep(CICLO)
    log('FIM', situ)
    escrever_resumo(f'terminou: {situ}')
    sys.exit(0 if all(s == 'fim' for s in situ.values()) else 1)


if __name__ == '__main__':
    principal()

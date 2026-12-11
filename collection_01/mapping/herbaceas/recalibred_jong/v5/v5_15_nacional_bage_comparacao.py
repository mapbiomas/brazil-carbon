"""Nacional do Bagé + comparação v4 × v5 (ordem do usuário 11/12/2026 manhã: "pode disparar", "pela mbsa").
Ciclos de 10 min:
  1 nacional_jong_bage  549 cartas (493 refeitas de jong_bage_f) -> BRASIL_v5/jong_bage_brasil, lote mbsa
                        WS_IPAM_herbaceas_v5_nacional, prioridade 60; redundância _rm também pela mbsa (prioridade 80)
  2 comparacao          só com os dois nacionais prontos: v5_04 --enviar (lote mbsa _estatisticas) -> espera as
                        tabelas -> --baixar, --figuras; v5_12 (validação por bioma)
Estado: 03_saidas/33_v5_nacional_bage_estado.json; log: 03_saidas/33_v5_nacional_bage.log.
"""
import json, os, time, traceback
import v5_00_e0_comum as C
import v5_11_madrugada as M

M.RM_VIA = 'mbsa'
M.LOG = os.path.join(C.S, '33_v5_nacional_bage.log')
EST = os.path.join(C.S, '33_v5_nacional_bage_estado.json')
F = 'jong_bage'
AID = f'{C.PASTA}/{F}_brasil'
REFEITAS = open(os.path.join(C.S, '33_v5_refazer_jong_bage.txt'), encoding='utf-8').read().split()


def le():
    return json.load(open(EST, encoding='utf-8')) if os.path.exists(EST) else {}


def grava(E):
    json.dump(E, open(EST + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(EST + '.tmp', EST)


def passo(E):
    if E.get('nacional_jong_bage') != 'ok':
        M.exporta_com_rm(E, 'nacional_jong_bage', AID, 'WS_IPAM_herbaceas_v5_jong_bage_brasil',
                         lambda: M.monta_cd(E, F, REFEITAS))
        if str(E.get('nacional_jong_bage', '')).startswith('falhou'):
            E['comparacao'] = 'parada: nacional do Bagé falhou'
        return E
    if not C.existe(f'{C.PASTA}/jong_cd_brasil'):
        E['comparacao'] = 'parada: falta jong_cd_brasil'; return E
    cmp_ = E.get('comparacao', '')
    if cmp_ == '':
        rc = M.roda(['v5_04_comparar_v4_v5.py', '--enviar'], '33_v5_nacional_bage_saidas.log')
        E['comparacao'] = 'tabelas' if rc == 0 else f'falhou: enviar rc {rc}'; M.log('comparação enviar rc', rc)
    elif cmp_ == 'tabelas':
        falta = [y for y in M.ANOS for x in (f'{C.PASTA}/estatisticas_{y}', f'{C.PASTA}/p99_{y}') if not C.existe(x)]
        cnt = M.lote_counts('WS_IPAM_herbaceas_v5_estatisticas')
        if not falta:
            rc1 = M.roda(['v5_04_comparar_v4_v5.py', '--baixar'], '33_v5_nacional_bage_saidas.log')
            rc2 = M.roda(['v5_04_comparar_v4_v5.py', '--figuras'], '33_v5_nacional_bage_saidas.log')
            rc3 = M.roda(['v5_12_validar_mapas.py'], '33_v5_nacional_bage_saidas.log')
            E['comparacao'] = 'ok' if rc1 == rc2 == rc3 == 0 else f'parcial: baixar {rc1} figuras {rc2} validação {rc3}'
            M.log('comparação', E['comparacao'])
        elif cnt.get('FAILED'):
            E['comparacao'] = f'falhou: tabelas {cnt}'; M.log('comparação FALHOU', cnt)
        else:
            M.log('comparação: faltam', len(falta), 'tabelas', cnt)
    return E


if __name__ == '__main__':
    M.log('nacional Bagé + comparação: iniciado (tudo pela mbsa)')
    while True:
        E = le()
        try:
            E = passo(E)
        except Exception as e:
            M.log('ERRO no ciclo (segue no próximo):', type(e).__name__, str(e)[:300]); M.log(traceback.format_exc()[-800:])
        grava(E)
        c = str(E.get('comparacao', ''))
        if c == 'ok' or c.startswith(('falhou', 'parcial', 'parada')):
            M.log('terminou:', c); break
        time.sleep(600)

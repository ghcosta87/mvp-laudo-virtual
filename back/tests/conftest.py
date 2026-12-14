"""Configuração do pytest para os testes do Prova Virtual.

Ao final de `pytest`, mostra uma tabela com o valor de cada métrica do modelo ao lado
do mínimo exigido. Sem isso, o relatório só diria PASSED/FAILED, sem os números.
"""
import pytest

# Onde o teste do modelo guarda as métricas calculadas, para o resumo final ler
CHAVE_METRICAS = pytest.StashKey[dict]()


def pytest_terminal_summary(terminalreporter, config):
    resultado = config.stash.get(CHAVE_METRICAS, None)
    if not resultado:
        return  # os testes do modelo não rodaram (ex.: pytest tests/test_api.py)

    terminalreporter.section("Desempenho do modelo no golden dataset")
    terminalreporter.write_line(f"{'métrica':<12}{'valor':>8}{'mínimo':>9}   situação")
    for nome, minimo in resultado["thresholds"].items():
        valor = resultado["metricas"][nome]
        situacao = "ok" if valor >= minimo else "ABAIXO DO MÍNIMO"
        terminalreporter.write_line(f"{nome:<12}{valor:>8.3f}{minimo:>9.2f}   {situacao}")
    terminalreporter.write_line(f"{'chute':<12}{resultado['chute']:>8.3f}{'':>9}   "
                                "(acurácia de responder sempre a faixa mais comum)")

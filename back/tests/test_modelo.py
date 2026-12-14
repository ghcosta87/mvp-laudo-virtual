"""Testes de desempenho do modelo (rodar dentro da pasta back: pytest -v).

Ideia: antes de colocar um modelo novo no ar, ele precisa passar por aqui.
Se alguma métrica ficar abaixo do mínimo (threshold), o teste falha e o
modelo não deve ser implantado.

Os dados usados são o "golden dataset": os 20% do holdout que o notebook
separou e que o modelo NUNCA viu no treino.
"""
from pathlib import Path

import pandas as pd
import pytest
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score)

import constantes as const
from conftest import CHAVE_METRICAS
from modelo import carregar_metadados, carregar_modelo

CAMINHO_GOLDEN = Path(__file__).parent / "golden_dataset.csv"

ALVO = "faixa_qualidade"         # coluna com a resposta certa no golden dataset
CLASSES = ["baixa", "media", "alta"]

# Requisitos de desempenho (thresholds) definidos para o Prova Virtual.
# 3 faixas: baixa (nota <= 5, ~37%), média (6, ~44%) e alta (>= 7, ~19%).
# Métricas em média macro: a faixa alta (a menor) pesa o mesmo que as outras.
# Mínimos um pouco abaixo do resultado do modelo no teste, para tolerar variações
# se ele for treinado de novo.
# Modelo com 4 medidas + tipo (álcool, açúcar, acidez total, pH): valores do experimento
# experimentos/comparar_atributos.py, que repete o processo do notebook.
THRESHOLDS = {
    "acuracia": 0.52,   # modelo: 0,550 | o chute "sempre média" faz ~44%
    "precisao": 0.52,   # modelo: 0,547
    "recall": 0.49,     # modelo: 0,521
    "f1": 0.50,         # modelo: 0,530 | F1 macro: métrica principal
}


# Fixtures: o pytest roda estas funções uma vez e entrega o resultado
# para cada teste que pedir pelo nome (ex.: def test_x(modelo, dados)).
@pytest.fixture(scope="module")
def modelo():
    return carregar_modelo(const.CAMINHO_MODELO)


@pytest.fixture(scope="module")
def metadados():
    return carregar_metadados(const.CAMINHO_METADADOS)


@pytest.fixture(scope="module")
def dados():
    golden = pd.read_csv(CAMINHO_GOLDEN)
    X = golden.drop(columns=[ALVO])
    y = golden[ALVO]
    return X, y


@pytest.fixture(scope="module")
def metricas(modelo, dados, request):
    X, y = dados
    previsoes = modelo.predict(X)
    valores = {
        "acuracia": accuracy_score(y, previsoes),
        "precisao": precision_score(y, previsoes, average="macro", zero_division=0),
        "recall": recall_score(y, previsoes, average="macro", zero_division=0),
        "f1": f1_score(y, previsoes, average="macro", zero_division=0),
    }
    # Guarda os números para a tabela que o conftest.py mostra no fim do pytest
    request.config.stash[CHAVE_METRICAS] = {
        "metricas": valores,
        "thresholds": THRESHOLDS,
        "chute": y.value_counts(normalize=True).max(),
    }
    return valores


def test_golden_dataset_tem_os_atributos_do_modelo(dados, metadados):
    X, _ = dados
    assert list(X.columns) == metadados["atributos"]
    assert metadados["classes"] == CLASSES  # o modelo em ml_model/ é o de 3 faixas
    assert len(X) > 0


# parametrize: o mesmo teste roda uma vez para cada métrica,
# e o relatório mostra exatamente qual delas falhou
@pytest.mark.parametrize("nome_metrica", THRESHOLDS.keys())
def test_desempenho_minimo(metricas, nome_metrica):
    valor = metricas[nome_metrica]
    minimo = THRESHOLDS[nome_metrica]
    assert valor >= minimo, (
        f"{nome_metrica} = {valor:.3f} ficou abaixo do mínimo {minimo:.2f}. "
        "Não implante este modelo."
    )


def test_modelo_supera_o_chute_da_classe_mais_comum(metricas, dados):
    # "Chute": responder sempre a faixa que mais aparece (média)
    _, y = dados
    acuracia_chute = y.value_counts(normalize=True).max()
    assert metricas["acuracia"] > acuracia_chute


def test_predicao_retorna_classes_validas(modelo, dados):
    X, _ = dados
    previsoes = modelo.predict(X.head(10))
    assert set(previsoes) <= set(range(len(CLASSES)))


def test_modelo_aceita_so_dados_do_rotulo(modelo, metadados):
    # No app, muitas vezes só temos tipo e álcool: o resto chega vazio (NaN)
    # e o KNNImputer do pipeline completa. O modelo não pode quebrar.
    entrada = pd.DataFrame([{"tipo": 1, "alcool": 13.5}], columns=metadados["atributos"])
    previsao = modelo.predict(entrada.astype(float))
    assert previsao[0] in range(len(CLASSES))

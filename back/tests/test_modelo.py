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
from modelo import carregar_metadados, carregar_modelo

CAMINHO_GOLDEN = Path(__file__).parent / "golden_dataset.csv"

# Requisitos de desempenho (thresholds) definidos para o Prova Virtual.
# Classe positiva = vinho de alta qualidade (nota >= 7), ~19% dos dados
# (sem as linhas duplicadas, que foram removidas no notebook).
THRESHOLDS = {
    "acuracia": 0.80,   # o chute "sempre comum" faz ~81%: ver também o teste abaixo
    "precisao": 0.45,   # de cada 100 recomendados, ao menos 45 são bons
    "recall": 0.45,     # encontra ao menos 45% dos vinhos bons
    "f1": 0.48,         # equilíbrio entre precisão e recall (métrica principal)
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
    X = golden.drop(columns=["alta_qualidade"])
    y = golden["alta_qualidade"]
    return X, y


@pytest.fixture(scope="module")
def metricas(modelo, dados):
    X, y = dados
    previsoes = modelo.predict(X)
    return {
        "acuracia": accuracy_score(y, previsoes),
        "precisao": precision_score(y, previsoes),
        "recall": recall_score(y, previsoes),
        "f1": f1_score(y, previsoes),
    }


def test_golden_dataset_tem_os_atributos_do_modelo(dados, metadados):
    X, _ = dados
    assert list(X.columns) == metadados["atributos"]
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


def test_modelo_supera_o_chute_sempre_comum(metricas, dados):
    _, y = dados
    acuracia_chute = 1 - y.mean()
    assert metricas["acuracia"] > acuracia_chute


def test_predicao_retorna_classes_validas(modelo, dados):
    X, _ = dados
    previsoes = modelo.predict(X.head(10))
    assert set(previsoes) <= {0, 1}


def test_modelo_aceita_so_dados_do_rotulo(modelo, metadados):
    # No app, muitas vezes só temos tipo e álcool: o resto chega vazio (NaN)
    # e o KNNImputer do pipeline completa. O modelo não pode quebrar.
    entrada = pd.DataFrame([{"tipo": 1, "alcool": 13.5}], columns=metadados["atributos"])
    previsao = modelo.predict(entrada.astype(float))
    assert previsao[0] in (0, 1)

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

# O teste serve para os dois modelos que o notebook já gerou. Ele descobre qual está
# em ml_model/ pelos metadados ("classes"): sem essa chave, é o modelo binário antigo.
METADADOS = carregar_metadados(const.CAMINHO_METADADOS)
CLASSES = METADADOS.get("classes", ["comum", "alta"])
ALVO = METADADOS.get("alvo", "alta_qualidade")
TRES_FAIXAS = len(CLASSES) > 2
# Binário: métricas da classe "alta". 3 faixas: média simples das faixas (macro),
# para a faixa alta (a menor) pesar o mesmo que as outras.
MEDIA = "macro" if TRES_FAIXAS else "binary"

# Requisitos de desempenho (thresholds) definidos para o Prova Virtual.
if TRES_FAIXAS:
    # 3 faixas: baixa (nota <= 5, ~37%), média (6, ~44%) e alta (>= 7, ~19%).
    # PROVISÓRIOS: ajuste depois de treinar, olhando as métricas que o notebook mostrou
    # (um pouco abaixo do resultado, para tolerar variações).
    THRESHOLDS = {
        "acuracia": 0.50,   # o chute "sempre média" faz ~44%
        "precisao": 0.45,   # média macro das 3 faixas
        "recall": 0.45,
        "f1": 0.45,         # F1 macro: métrica principal
    }
else:
    # Binário: classe positiva = alta qualidade (nota >= 7), ~19% dos dados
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
    X = golden.drop(columns=[ALVO])
    y = golden[ALVO]
    return X, y


@pytest.fixture(scope="module")
def metricas(modelo, dados):
    X, y = dados
    previsoes = modelo.predict(X)
    return {
        "acuracia": accuracy_score(y, previsoes),
        "precisao": precision_score(y, previsoes, average=MEDIA, zero_division=0),
        "recall": recall_score(y, previsoes, average=MEDIA, zero_division=0),
        "f1": f1_score(y, previsoes, average=MEDIA, zero_division=0),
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


def test_modelo_supera_o_chute_da_classe_mais_comum(metricas, dados):
    # "Chute": responder sempre a classe que mais aparece (comum, ou média nas 3 faixas)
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

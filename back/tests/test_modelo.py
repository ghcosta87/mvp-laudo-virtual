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
# 3 faixas da nota média do público (X-Wines): baixa (< 3,7, ~37%), média (3,7 a 3,99, ~34%)
# e alta (>= 4,0, ~30%). Métricas em média macro: as três faixas pesam igual.
# Mínimos um pouco abaixo do resultado do modelo no teste, para tolerar variações
# se ele for treinado de novo.
# Modelo base do notebook (SVM padronizado, seção 8). Ao trocar o modelo, ajuste os mínimos.
THRESHOLDS = {
    "acuracia": 0.50,   # modelo: 0,526 | o chute "sempre baixa" faz ~37%
    "precisao": 0.50,   # modelo: 0,530
    "recall": 0.49,     # modelo: 0,522
    "f1": 0.49,         # modelo: 0,522 | F1 macro: métrica principal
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
    # keep_default_na=False: o código de país "NA" (Namíbia) não pode virar vazio
    golden = pd.read_csv(CAMINHO_GOLDEN, keep_default_na=False)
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


def test_categorias_do_modelo_iguais_as_da_api(metadados):
    # A API valida o tipo e a elaboração com as listas do constantes.py: precisam ser as do notebook
    assert set(metadados["categorias"]["tipo"]) == set(const.TIPOS)
    assert set(metadados["categorias"]["elaboracao"]) == set(const.ELABORACOES)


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
    # "Chute": responder sempre a faixa que mais aparece
    _, y = dados
    acuracia_chute = y.value_counts(normalize=True).max()
    assert metricas["acuracia"] > acuracia_chute


def test_predicao_retorna_classes_validas(modelo, dados):
    X, _ = dados
    previsoes = modelo.predict(X.head(10))
    assert set(previsoes) <= set(range(len(CLASSES)))


def test_modelo_aceita_so_dados_do_rotulo(modelo, metadados):
    # No app, muitas vezes só temos tipo e álcool: o resto chega vazio (NaN).
    # O pipeline completa os números (KNNImputer) e ignora as categorias vazias. O modelo não pode quebrar.
    entrada = pd.DataFrame([{"tipo": "tinto", "alcool": 13.5}], columns=metadados["atributos"])
    entrada[metadados["numericos"]] = entrada[metadados["numericos"]].astype(float)
    previsao = modelo.predict(entrada)
    assert previsao[0] in range(len(CLASSES))


def test_modelo_aceita_categoria_desconhecida(modelo, metadados):
    # Uva e país que o modelo nunca viu (ex.: Bordô, Namíbia) viram tudo 0 no one-hot, sem erro
    entrada = pd.DataFrame([{"tipo": "tinto", "pais": "NA", "uva": "Bordô", "alcool": 10.5}],
                           columns=metadados["atributos"])
    entrada[metadados["numericos"]] = entrada[metadados["numericos"]].astype(float)
    assert modelo.predict(entrada)[0] in range(len(CLASSES))

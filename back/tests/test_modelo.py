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
from modelo import carregar_metadados, carregar_modelo, montar_entrada

CAMINHO_GOLDEN = Path(__file__).parent / "golden_dataset.csv"

ALVO = "acima_da_media"          # coluna com a resposta certa no golden dataset (0 = abaixo, 1 = acima)
CLASSES = ["abaixo", "acima"]

# Requisitos de desempenho (thresholds) definidos para o Prova Virtual.
# 2 classes: a nota média do público (X-Wines) fica abaixo (~51%) ou acima (~49%) da média geral (3,82).
# Métricas em média macro: as duas classes pesam igual.
# Mínimos um pouco abaixo do resultado do modelo no teste, para tolerar variações
# se ele for treinado de novo.
# Modelo do notebook (SVM padronizado, C = 10, seção 8). Ao trocar o modelo, ajuste os mínimos.
THRESHOLDS = {
    "acuracia": 0.69,   # modelo: 0,715 | o chute "sempre abaixo" faz ~51%
    "precisao": 0.69,   # modelo: 0,715
    "recall": 0.69,     # modelo: 0,713
    "f1": 0.69,         # modelo: 0,714 | F1 macro: métrica principal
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
    assert metadados["classes"] == CLASSES  # o modelo em ml_model/ é o de acima/abaixo da média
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
    # "Chute": responder sempre a classe que mais aparece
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


def test_acidez_vazia_usa_a_media_da_uva_ou_do_tipo(metadados):
    # Sem acidez, o back-end usa a média da uva no treino; sem uva conhecida, a média do tipo de vinho
    entrada, estimados = montar_entrada({"tipo": "branco", "uva": "Riesling", "alcool": 11.5})
    assert entrada["acidez"].iloc[0] == metadados["acidez_por_uva"]["Riesling"]
    assert "acidez" in estimados

    entrada, _ = montar_entrada({"tipo": "tinto", "uva": "Bordô", "alcool": 10.5})
    assert entrada["acidez"].iloc[0] == metadados["acidez_por_tipo"]["tinto"]

    # Acidez informada não muda
    entrada, estimados = montar_entrada({"tipo": "tinto", "uva": "Merlot", "acidez": 1})
    assert entrada["acidez"].iloc[0] == 1
    assert "acidez" not in estimados

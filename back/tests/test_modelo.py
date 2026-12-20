"""Testes de desempenho do modelo.

Como rodar (qualquer um funciona):
    cd back && pytest -v -s             # jeito principal
    pytest -v -s                        # a partir da raiz do projeto
    python back/tests/test_modelo.py    # executando o arquivo direto (ou pelo botão ▶ do VS Code)

Ideia: antes de colocar um modelo novo no ar, ele precisa passar por aqui.
Se alguma métrica ficar abaixo do mínimo (threshold), o teste falha e o
modelo não deve ser implantado.

Os dados usados são o "golden dataset": os 20% do holdout que o notebook
separou e que o modelo NUNCA viu no treino.
"""
import sys
from pathlib import Path

# A pasta back (onde ficam modelo.py, constantes.py e schemas.py) entra no caminho de importação,
# para o teste funcionar de qualquer pasta, e não só de dentro de back/
PASTA_BACK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_BACK))

import pandas as pd
import pytest
from pydantic import ValidationError
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score)

import constantes as const
from conftest import CHAVE_METRICAS
from modelo import avisos_de_faixa, carregar_metadados, carregar_modelo, montar_entrada
from schemas import AmostraSchema

CAMINHO_GOLDEN = Path(__file__).parent / "golden_dataset.csv"

ALVO = "bem_recebido"   # coluna com a resposta certa no golden dataset (0 = não, 1 = sim)
CLASSES = ["nao", "sim"]

# Requisitos de desempenho (thresholds) definidos para o Laudo Virtual.
# 2 classes: nota dos especialistas >= 6 (bem recebido, ~63%) ou < 6 (~37%), no dataset Wine Quality.
# Métricas em média macro: as duas classes pesam igual.
# Mínimos um pouco abaixo do resultado do modelo no teste, para tolerar variações
# se ele for treinado de novo.
# Modelo do notebook (SVM padronizado, C = 1, gamma = 0,1, seção 8). Ao trocar o modelo, ajuste os mínimos.
THRESHOLDS = {
    "acuracia": 0.73,   # modelo: 0,751 | o chute "sempre bem recebido" faz ~63%
    "precisao": 0.71,   # modelo: 0,735
    "recall": 0.70,     # modelo: 0,723
    "f1": 0.70,         # modelo: 0,728 | F1 macro: métrica principal
}

# Amostra válida (tinto com bastante álcool), usada nos testes de validação
AMOSTRA = {"tipo": "tinto", "acidez_fixa": 7.8, "acidez_volatil": 0.30, "acido_citrico": 0.45,
           "acucar_residual": 2.2, "cloretos": 0.060, "so2_livre": 15, "so2_total": 40,
           "densidade": 0.9950, "ph": 3.30, "sulfatos": 0.75, "alcool": 13.0}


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
    assert metadados["classes"] == CLASSES  # o modelo em ml_model/ é o de bem recebido / não
    assert len(X) > 0


def test_api_monta_a_entrada_como_o_notebook(dados, metadados):
    # A API recebe o tipo em texto ("tinto") e manda 1 para o modelo, nas colunas e na ordem do treino
    entrada = montar_entrada([AMOSTRA])
    assert list(entrada.columns) == metadados["atributos"]
    assert entrada["tipo"].iloc[0] == 1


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


def test_amostra_sem_alguma_medida_e_recusada():
    # Todas as medidas são obrigatórias: o modelo foi treinado com as 12 juntas
    incompleta = {k: v for k, v in AMOSTRA.items() if k != "ph"}
    with pytest.raises(ValidationError):
        AmostraSchema.model_validate(incompleta)


def test_so2_livre_maior_que_o_total_e_recusado():
    with pytest.raises(ValidationError):
        AmostraSchema.model_validate({**AMOSTRA, "so2_livre": 50, "so2_total": 40})


def test_medida_fora_da_faixa_do_treino_gera_aviso(metadados):
    _, maximo = metadados["faixas"]["alcool"]
    assert avisos_de_faixa(AMOSTRA) == []
    avisos = avisos_de_faixa({**AMOSTRA, "alcool": maximo + 1})
    assert len(avisos) == 1 and avisos[0].startswith("alcool")


def test_teor_de_vinho_fortificado_gera_aviso_proprio():
    # Porto: até 22% de álcool é aceito, mas acima de 17% a resposta avisa que a previsão não vale
    AmostraSchema.model_validate({**AMOSTRA, "alcool": 22})
    avisos = avisos_de_faixa({**AMOSTRA, "alcool": 20})
    assert len(avisos) == 2 and "fortificado" in avisos[1]
    with pytest.raises(ValidationError):
        AmostraSchema.model_validate({**AMOSTRA, "alcool": 23})


if __name__ == "__main__":
    # Executando o arquivo direto: roda o pytest neste arquivo, com a tabela de métricas no final
    sys.exit(pytest.main([__file__, "-v", "-s"]))

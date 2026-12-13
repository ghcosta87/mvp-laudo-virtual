"""Carga do modelo de machine learning e regras da recomendação.

Este arquivo não sabe nada de HTTP: recebe dicionários e devolve dicionários.
Assim as rotas ficam curtas e as funções podem ser testadas com PyTest.
"""
import json
import logging
import pickle

import pandas as pd

import constantes as const

logger = logging.getLogger(__name__)


def carregar_modelo(caminho=const.CAMINHO_MODELO):
    """Carrega o pipeline (escala + classificador) exportado pelo notebook."""
    with open(caminho, "rb") as arquivo:
        modelo = pickle.load(arquivo)
    logger.info("Modelo carregado de %s", caminho)
    return modelo


def carregar_metadados(caminho=const.CAMINHO_METADADOS):
    """Carrega atributos, métricas e desvios padrão salvos no treino."""
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


# Carregados uma única vez, quando o servidor sobe (modelo embarcado)
MODELO = carregar_modelo()
METADADOS = carregar_metadados()
ATRIBUTOS = METADADOS["atributos"]


def montar_entrada(vinho):
    """Monta a linha de entrada do modelo. Campos não informados viram NaN:
    o primeiro passo do pipeline (KNNImputer) completa com vinhos parecidos.

    Retorna o DataFrame e a lista dos campos que serão estimados.
    """
    linha = {a: vinho.get(a) for a in ATRIBUTOS}
    campos_estimados = [a for a, valor in linha.items() if valor is None]
    entrada = pd.DataFrame([linha], columns=ATRIBUTOS).astype(float)
    return entrada, campos_estimados


def prever_qualidade(entrada):
    """Retorna (alta_qualidade, confianca) para a linha de entrada."""
    classe = int(MODELO.predict(entrada)[0])

    confianca = None
    if hasattr(MODELO, "predict_proba"):
        confianca = round(float(MODELO.predict_proba(entrada)[0][classe]), 3)
    return classe == 1, confianca


def calcular_afinidade(vinho, favoritos):
    """Mede o quanto o vinho se parece com o favorito mais próximo (0 a 1).

    Compara só os atributos informados nos dois vinhos, em "desvios padrão"
    de distância, para que álcool (~10) e cloretos (~0,05) pesem igual.
    Afinidade = 1 / (1 + distância média).
    """
    if not favoritos:
        return None

    desvios = METADADOS["desvios"]
    menor_distancia = None
    for favorito in favoritos:
        comuns = [a for a in ATRIBUTOS
                  if vinho.get(a) is not None and favorito.get(a) is not None]
        diferencas = [abs(vinho[a] - favorito[a]) / desvios[a] for a in comuns]
        distancia = sum(diferencas) / len(diferencas)  # "tipo" sempre está nos dois
        if menor_distancia is None or distancia < menor_distancia:
            menor_distancia = distancia

    return round(1 / (1 + menor_distancia), 3)


def montar_veredito(alta_qualidade, afinidade):
    """Junta a predição do modelo com o gosto do usuário em uma resposta simples."""
    if afinidade is None:
        if alta_qualidade:
            return "boa_aposta", "O modelo prevê alta qualidade. Marque vinhos que você gostou para uma resposta personalizada."
        return "comum", "O modelo prevê qualidade comum. Marque vinhos que você gostou para uma resposta personalizada."

    parecido = afinidade >= const.AFINIDADE_MINIMA
    if alta_qualidade and parecido:
        return "vai_gostar", "Você provavelmente vai gostar: é bem avaliado e parecido com seus favoritos."
    if alta_qualidade:
        return "vale_arriscar", "É bem avaliado, mas diferente do que você costuma gostar. Vale arriscar!"
    if parecido:
        return "talvez", "Parecido com seus favoritos, mas o modelo prevê qualidade comum."
    return "nao_e_pra_voce", "Provavelmente não é para você: qualidade comum e diferente dos seus favoritos."


def avaliar_vinho(vinho, favoritos):
    """Fluxo completo usado pela rota /predicao."""
    entrada, campos_estimados = montar_entrada(vinho)
    alta_qualidade, confianca = prever_qualidade(entrada)
    afinidade = calcular_afinidade(vinho, favoritos)
    veredito, mensagem = montar_veredito(alta_qualidade, afinidade)

    return {
        "alta_qualidade": alta_qualidade,
        "confianca": confianca,
        "afinidade": afinidade,
        "veredito": veredito,
        "mensagem": mensagem,
        "campos_estimados": campos_estimados,
    }

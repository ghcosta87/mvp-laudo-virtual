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

# Nome de cada classe, na ordem do número que o modelo devolve.
# Modelo de 3 faixas: ["baixa", "media", "alta"]. Modelo antigo (binário), sem "classes"
# nos metadados: 0 = comum, 1 = alta. Assim o app funciona com os dois.
CLASSES = METADADOS.get("classes", ["comum", "alta"])
DESCRICAO_FAIXA = {
    "baixa": "baixa qualidade",
    "media": "qualidade média",
    "comum": "qualidade comum",
    "alta": "alta qualidade",
}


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
    """Retorna (faixa, confianca) para a linha de entrada.
    faixa é o nome da classe prevista: "baixa", "media" ou "alta" (ou "comum"/"alta" no modelo binário)."""
    classe = int(MODELO.predict(entrada)[0])

    confianca = None
    if hasattr(MODELO, "predict_proba"):
        posicao = list(MODELO.classes_).index(classe)
        confianca = round(float(MODELO.predict_proba(entrada)[0][posicao]), 3)
    return CLASSES[classe], confianca


def avaliar_qualidade(vinho):
    """Roda o modelo para um vinho e devolve faixa, confiança e campos estimados."""
    entrada, campos_estimados = montar_entrada(vinho)
    faixa, confianca = prever_qualidade(entrada)
    return {
        "faixa": faixa,
        "alta_qualidade": faixa == "alta",
        "confianca": confianca,
        "campos_estimados": campos_estimados,
    }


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


def montar_veredito(faixa, afinidade,
                    com_referencia="seus favoritos", de_referencia="dos seus favoritos"):
    """Junta a predição do modelo com o gosto do usuário em uma resposta simples.

    `com_referencia` e `de_referencia` são como o texto chama os vinhos de comparação,
    já com a preposição certa ("com seus favoritos" / "diferente dos seus favoritos"
    na /predicao, "com o vinho" / "diferente do vinho que você aprecia" na /comparacao).
    """
    descricao = DESCRICAO_FAIXA.get(faixa, faixa)
    if afinidade is None:
        if faixa == "alta":
            return "boa_aposta", "O modelo prevê alta qualidade. Marque vinhos que você gostou para uma resposta personalizada."
        return "comum", f"O modelo prevê {descricao}. Marque vinhos que você gostou para uma resposta personalizada."

    parecido = afinidade >= const.AFINIDADE_MINIMA
    if faixa == "alta" and parecido:
        return "vai_gostar", f"Você provavelmente vai gostar: é bem avaliado e parecido com {com_referencia}."
    if faixa == "alta":
        return "vale_arriscar", f"É bem avaliado, mas diferente {de_referencia}. Vale arriscar!"
    if parecido and faixa != "baixa":
        return "talvez", f"Parecido com {com_referencia}, mas o modelo prevê {descricao}."
    if parecido:
        return "nao_e_pra_voce", f"Parecido com {com_referencia}, mas o modelo prevê {descricao}: melhor evitar."
    return "nao_e_pra_voce", f"Provavelmente não é para você: {descricao} e diferente {de_referencia}."


def comparar_atributos(apreciado, experimentar):
    """Lista lado a lado os atributos informados em pelo menos um dos vinhos.
    Os dados que costumam estar no rótulo vêm primeiro."""
    do_rotulo = ["tipo", "alcool", "acucar_residual"]
    ordem = do_rotulo + [a for a in ATRIBUTOS if a not in do_rotulo]
    linhas = []
    for atributo in ordem:
        valor_apreciado = apreciado.get(atributo)
        valor_experimentar = experimentar.get(atributo)
        if valor_apreciado is None and valor_experimentar is None:
            continue
        linhas.append({
            "atributo": atributo,
            "apreciado": valor_apreciado,
            "experimentar": valor_experimentar,
        })
    return linhas


def comparar_vinhos(apreciado, experimentar):
    """Fluxo da rota /comparacao: avalia os dois vinhos com o modelo e mede
    o quanto o vinho a experimentar se parece com o vinho que o usuário aprecia."""
    avaliacoes = {"apreciado": avaliar_qualidade(apreciado),
                  "experimentar": avaliar_qualidade(experimentar)}

    afinidade = calcular_afinidade(experimentar, [apreciado])
    veredito, mensagem = montar_veredito(avaliacoes["experimentar"]["faixa"], afinidade,
                                         com_referencia="o vinho que você aprecia",
                                         de_referencia="do vinho que você aprecia")

    return {
        **avaliacoes,
        "afinidade": afinidade,
        "veredito": veredito,
        "mensagem": mensagem,
        "atributos": comparar_atributos(apreciado, experimentar),
    }


def avaliar_vinho(vinho, favoritos):
    """Fluxo completo usado pela rota /predicao."""
    avaliacao = avaliar_qualidade(vinho)
    afinidade = calcular_afinidade(vinho, favoritos)
    veredito, mensagem = montar_veredito(avaliacao["faixa"], afinidade)

    return {
        **avaliacao,
        "afinidade": afinidade,
        "veredito": veredito,
        "mensagem": mensagem,
    }

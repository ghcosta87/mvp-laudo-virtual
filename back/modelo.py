"""Carga do modelo de machine learning e montagem das respostas da análise.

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
    """Carrega atributos, classes, faixas das medidas, medianas e métricas salvos no treino."""
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


# Carregados uma única vez, quando o servidor sobe (modelo embarcado)
MODELO = carregar_modelo()
METADADOS = carregar_metadados()
ATRIBUTOS = METADADOS["atributos"]   # as 11 medidas + tipo, na ordem do treino
MEDIDAS = [a for a in ATRIBUTOS if a != "tipo"]
CLASSES = METADADOS["classes"]       # posição = número que o modelo devolve: 0 = "nao", 1 = "sim"


def montar_entrada(amostras):
    """Monta o DataFrame de entrada do modelo, uma linha por amostra, com o tipo em número (1 = tinto)."""
    linhas = [{**{m: a[m] for m in MEDIDAS}, "tipo": const.TIPOS[a["tipo"]]} for a in amostras]
    return pd.DataFrame(linhas, columns=ATRIBUTOS)


def numero_br(valor):
    """Número com vírgula decimal, como a tela mostra: 14.2 -> "14,2"."""
    return f"{valor:g}".replace(".", ",")


def avisos_de_faixa(amostra):
    """Medidas fora da faixa vista no treino: o modelo nunca viu um vinho assim, então a previsão vale menos."""
    avisos = []
    for medida in MEDIDAS:
        minimo, maximo = METADADOS["faixas"][medida]
        valor = amostra[medida]
        if not minimo <= valor <= maximo:
            avisos.append(const.MSG_FORA_DA_FAIXA.format(atributo=medida, valor=numero_br(valor),
                                                         minimo=numero_br(minimo), maximo=numero_br(maximo)))
    return avisos


def comparar_com_referencia(amostra):
    """Cada medida da amostra ao lado da mediana dos vinhos do mesmo tipo bem recebidos e dos demais
    (no treino). Ajuda o laboratório a ver o que afasta a amostra dos vinhos bem recebidos."""
    medianas = METADADOS["medianas"][amostra["tipo"]]
    return [{"atributo": m, "valor": amostra[m],
             "mediana_bem_recebidos": medianas["sim"][m], "mediana_demais": medianas["nao"][m]}
            for m in MEDIDAS]


def classificar(amostras):
    """Roda o modelo de uma vez para todas as amostras. Devolve [(classe, confianca)];
    a confiança só existe se o algoritmo calcular probabilidades (o SVM exportado não calcula)."""
    entrada = montar_entrada(amostras)
    classes = [int(c) for c in MODELO.predict(entrada)]
    if not hasattr(MODELO, "predict_proba"):
        return [(CLASSES[c], None) for c in classes]
    probabilidades = MODELO.predict_proba(entrada)
    posicoes = list(MODELO.classes_)
    return [(CLASSES[c], round(float(p[posicoes.index(c)]), 3)) for c, p in zip(classes, probabilidades)]


def resultado(amostra, classe, confianca):
    return {
        "identificacao": amostra.get("identificacao"),
        "classe": classe,
        "bem_recebido": classe == "sim",
        "confianca": confianca,
        "avisos": avisos_de_faixa(amostra),
    }


def analisar_amostra(amostra):
    """Fluxo da rota /predicao: previsão, explicação, avisos e comparação com as medianas."""
    classe, confianca = classificar([amostra])[0]
    return {
        **resultado(amostra, classe, confianca),
        "descricao": const.DESCRICAO_CLASSE[classe],
        "comparacao": comparar_com_referencia(amostra),
    }


def analisar_lote(amostras):
    """Fluxo da rota /predicao/lote: uma previsão por amostra e o resumo do lote."""
    resultados = [resultado(a, classe, confianca) for a, (classe, confianca) in zip(amostras, classificar(amostras))]
    bem_recebidas = sum(r["bem_recebido"] for r in resultados)
    return {
        "total": len(resultados),
        "bem_recebidas": bem_recebidas,
        "nao_bem_recebidas": len(resultados) - bem_recebidas,
        "resultados": resultados,
    }

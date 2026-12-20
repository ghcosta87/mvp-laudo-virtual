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
    """Carrega atributos, classes, faixas das medidas e métricas salvos no treino."""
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
    """Medidas fora da faixa vista no treino: o modelo nunca viu um vinho assim, então a previsão vale menos.
    Teor de vinho fortificado (acima de 17% de álcool) recebe um aviso a mais."""
    avisos = []
    for medida in MEDIDAS:
        minimo, maximo = METADADOS["faixas"][medida]
        valor = amostra[medida]
        if not minimo <= valor <= maximo:
            avisos.append(const.MSG_FORA_DA_FAIXA.format(atributo=medida, valor=numero_br(valor),
                                                         minimo=numero_br(minimo), maximo=numero_br(maximo)))
    if amostra["alcool"] > const.ALCOOL_FORTIFICADO:
        avisos.append(const.MSG_FORTIFICADO.format(valor=numero_br(amostra["alcool"])))
    return avisos


def analisar_amostra(amostra):
    """Fluxo da rota /predicao: classe prevista ("sim" = tende a ser bem recebido), explicação e avisos."""
    classe = CLASSES[int(MODELO.predict(montar_entrada([amostra]))[0])]
    return {
        "classe": classe,
        "descricao": const.DESCRICAO_CLASSE[classe],
        "avisos": avisos_de_faixa(amostra),
    }

"""Carga do modelo de machine learning e regras da recomendação.

Este arquivo não sabe nada de HTTP: recebe dicionários e devolve dicionários.
Assim as rotas ficam curtas e as funções podem ser testadas com PyTest.
"""
import json
import logging
import pickle
import re
import unicodedata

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

# Faixas de qualidade, na ordem do número que o modelo devolve: 0 = baixa, 1 = media, 2 = alta
CLASSES = METADADOS["classes"]
DESCRICAO_FAIXA = {"baixa": "baixa qualidade", "media": "qualidade média", "alta": "alta qualidade"}


def classificacao_acucar(*textos):
    """Procura a classificação de doçura no texto: "Miolo Tinto Seco" -> "seco".
    Devolve "seco", "meio seco", "suave" (suave ou doce) ou None.
    "Extra seco", "brut" e "meio doce" são termos de espumante e ficam de fora."""
    texto = " ".join(str(t) for t in textos if t)
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    texto = re.sub(r"[^a-z]+", " ", texto)
    if re.search(r"\bmeio seco\b", texto):
        return "meio seco"
    if re.search(r"(?<!meio )\b(suave|doce)\b", texto):
        return "suave"
    if re.search(r"(?<!extra )(?<!meio )\bseco\b", texto):
        return "seco"
    return None


def acucar_pela_classificacao(*textos):
    """Açúcar residual típico (g/L) da classificação de doçura encontrada no texto, ou None."""
    return const.ACUCAR_POR_CLASSIFICACAO.get(classificacao_acucar(*textos))


def montar_entrada(vinho):
    """Monta a linha de entrada do modelo. Campos não informados viram NaN:
    o primeiro passo do pipeline (KNNImputer) completa com vinhos parecidos.
    Se o açúcar não foi informado mas o nome diz "seco", "meio seco" ou "suave",
    usa o valor típico dessa classificação (continua contando como estimado).

    Retorna o DataFrame e a lista dos campos que serão estimados.
    """
    linha = {a: vinho.get(a) for a in ATRIBUTOS}
    campos_estimados = [a for a, valor in linha.items() if valor is None]
    if linha.get("acucar_residual") is None:
        linha["acucar_residual"] = acucar_pela_classificacao(vinho.get("classificacao_acucar"),
                                                             vinho.get("nome"))
    entrada = pd.DataFrame([linha], columns=ATRIBUTOS).astype(float)
    return entrada, campos_estimados


def prever_qualidade(entrada):
    """Retorna (faixa, confianca) para a linha de entrada.
    faixa é o nome da classe prevista: "baixa", "media" ou "alta"."""
    classe = int(MODELO.predict(entrada)[0])

    confianca = None
    if hasattr(MODELO, "predict_proba"):
        posicao = list(MODELO.classes_).index(classe)
        confianca = round(float(MODELO.predict_proba(entrada)[0][posicao]), 3)
    return CLASSES[classe], confianca


def tem_medida(vinho):
    """O vinho tem pelo menos uma medida (álcool, açúcar, acidez ou pH) ou a classificação
    de doçura do rótulo? Só com o tipo o modelo daria a mesma resposta para qualquer vinho."""
    medidas = [a for a in ATRIBUTOS if a != "tipo"]
    return (any(vinho.get(a) is not None for a in medidas)
            or acucar_pela_classificacao(vinho.get("classificacao_acucar"), vinho.get("nome")) is not None)


def motivo_sem_classificacao(vinho):
    """Diz por que o modelo NÃO deve classificar o vinho, ou None se ele pode classificar.
    Vale para a busca (onde chegam rosés, espumantes, vinhos sem álcool e culinários) e a comparação."""
    if vinho.get("tipo") is None:
        return "Tipo desconhecido (rosé, espumante, sem álcool ou sem informação): o dataset só tem tintos e brancos."
    if not tem_medida(vinho):
        return const.MSG_SEM_MEDIDAS
    alcool = vinho.get("alcool")
    if alcool is not None and not const.ALCOOL_MINIMO <= alcool <= const.ALCOOL_MAXIMO:
        return (f"Álcool de {alcool:g}% fora da faixa do dataset ({const.ALCOOL_MINIMO:g}% a "
                f"{const.ALCOOL_MAXIMO:g}%): vinho sem álcool, culinário ou fortificado.")
    return None


def estimar_valores(entrada, campos_estimados):
    """Valores que o primeiro passo do pipeline (KNNImputer) usou no lugar dos campos vazios,
    para a tela mostrar o número estimado e não só a palavra "estimado"."""
    if not campos_estimados:
        return {}
    completa = MODELO[0].transform(entrada)[0]
    return {a: round(float(completa[ATRIBUTOS.index(a)]), 2) for a in campos_estimados}


def avaliar_qualidade(vinho):
    """Roda o modelo para um vinho e devolve faixa, confiança e os campos estimados (com o valor usado)."""
    entrada, campos_estimados = montar_entrada(vinho)
    faixa, confianca = prever_qualidade(entrada)
    return {
        "faixa": faixa,
        "confianca": confianca,
        "campos_estimados": campos_estimados,
        "valores_estimados": estimar_valores(entrada, campos_estimados),
    }


def calcular_afinidade(vinho, favoritos):
    """Mede o quanto o vinho se parece com o favorito mais próximo (0 a 1).

    Compara só os atributos informados nos dois vinhos, em "desvios padrão"
    de distância, para que álcool (~12) e pH (~3,3) pesem igual.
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
    descricao = DESCRICAO_FAIXA[faixa]
    if afinidade is None:
        return "sem_favoritos", f"O modelo prevê {descricao}. Marque vinhos que você gostou para uma resposta personalizada."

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
    """Lista lado a lado todos os atributos do modelo (vazio = o modelo estimou).
    Os dados que costumam estar no rótulo vêm primeiro."""
    do_rotulo = ["tipo", "alcool", "acucar_residual"]
    ordem = do_rotulo + [a for a in ATRIBUTOS if a not in do_rotulo]
    return [{"atributo": a, "apreciado": apreciado.get(a), "experimentar": experimentar.get(a)} for a in ordem]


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

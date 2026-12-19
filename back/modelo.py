"""Carga do modelo de machine learning e regras da recomendação.

Este arquivo não sabe nada de HTTP: recebe dicionários e devolve dicionários.
Assim as rotas ficam curtas e as funções podem ser testadas com PyTest.
"""
import json
import logging
import pickle
import re
import unicodedata

import numpy as np
import pandas as pd

import constantes as const

logger = logging.getLogger(__name__)


def carregar_modelo(caminho=const.CAMINHO_MODELO):
    """Carrega o pipeline (completar + codificar + escala + classificador) exportado pelo notebook."""
    with open(caminho, "rb") as arquivo:
        modelo = pickle.load(arquivo)
    logger.info("Modelo carregado de %s", caminho)
    return modelo


def carregar_metadados(caminho=const.CAMINHO_METADADOS):
    """Carrega atributos, categorias, métricas e desvios padrão salvos no treino."""
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


# Carregados uma única vez, quando o servidor sobe (modelo embarcado)
MODELO = carregar_modelo()
METADADOS = carregar_metadados()
ATRIBUTOS = METADADOS["atributos"]
CATEGORICOS = METADADOS["categoricos"]   # tipo, pais, uva, elaboracao: viram colunas 0/1 no pipeline
NUMERICOS = METADADOS["numericos"]       # alcool, corpo, acidez
CATEGORIAS = METADADOS["categorias"]     # valores que o modelo conhece em cada atributo categórico

# Classes, na ordem do número que o modelo devolve: 0 = abaixo da média, 1 = acima da média
CLASSES = METADADOS["classes"]


def normalizar(texto):
    """Minúsculas, sem acentos e sem pontuação: "Château Margaux!" -> "chateau margaux"."""
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def nomes_da_uva(uva):
    """Nomes que valem para uma uva do dataset: "Syrah/Shiraz" -> ["syrah shiraz", "syrah", "shiraz"]."""
    return [normalizar(uva)] + [normalizar(nome) for nome in uva.split("/")]


def normalizar_uva(texto):
    """Encontra a uva do dataset no texto: "Shiraz" -> "Syrah/Shiraz", "Malbec Reserva" -> "Malbec".
    Uva que o modelo não conhece vira "outros"; texto vazio, None."""
    texto = normalizar(texto)
    if not texto:
        return None
    achadas = []
    for uva in CATEGORIAS["uva"]:
        for nome in nomes_da_uva(uva):
            if nome and re.search(rf"\b{re.escape(nome)}\b", texto):
                achadas.append((len(nome), uva))
    # o nome mais longo ganha: "cabernet franc" não pode virar "Cabernet Sauvignon"
    return max(achadas)[1] if achadas else const.OUTROS


def normalizar_pais(valor):
    """Código do país que o modelo conhece: "ar", "AR" ou "Argentina" -> "AR".
    País que o modelo não conhece vira "outros"; vazio, None."""
    texto = str(valor or "").strip()
    if not texto:
        return None
    if texto.upper() in CATEGORIAS["pais"]:
        return texto.upper()
    for codigo, nome in METADADOS["nomes_paises"].items():
        if normalizar(nome) == normalizar(texto):
            return codigo
    return const.OUTROS


def normalizar_categoria(atributo, valor):
    """Deixa o valor de um atributo categórico como o modelo conhece (ou None, se vazio)."""
    if atributo == "uva":
        return normalizar_uva(valor)
    if atributo == "pais":
        return normalizar_pais(valor)
    return valor if valor in CATEGORIAS[atributo] else None


def estimar_acidez(uva, tipo):
    """Acidez média da uva no treino (cada uva tem uma tendência: Riesling quase sempre alta,
    Merlot mais média). Sem a uva, ou com uva que o modelo não conhece, usa a média do tipo de vinho."""
    por_uva = METADADOS["acidez_por_uva"]
    if uva in por_uva and uva != "outros":
        return por_uva[uva]
    return METADADOS["acidez_por_tipo"].get(tipo)


def montar_entrada(vinho):
    """Monta a linha de entrada do modelo. Campos não informados viram NaN, com uma exceção:
    a acidez vazia recebe a média da uva (ou do tipo). Depois, o primeiro passo do pipeline completa
    álcool e corpo com a média de vinhos parecidos (KNNImputer) e marca as categorias vazias
    como "desconhecido" (o modelo decide só com o resto).

    Retorna o DataFrame e a lista dos números que serão estimados.
    """
    linha = {}
    for atributo in ATRIBUTOS:
        valor = vinho.get(atributo)
        if atributo in CATEGORICOS:
            valor = normalizar_categoria(atributo, valor)
        linha[atributo] = np.nan if valor is None else valor
    if vinho.get("acidez") is None:
        acidez = estimar_acidez(linha["uva"], linha["tipo"])
        linha["acidez"] = np.nan if acidez is None else acidez
    campos_estimados = [a for a in NUMERICOS if vinho.get(a) is None]
    entrada = pd.DataFrame([linha], columns=ATRIBUTOS)
    entrada[NUMERICOS] = entrada[NUMERICOS].astype(float)
    return entrada, campos_estimados


def prever_qualidade(entrada):
    """Retorna (faixa, confianca) para a linha de entrada.
    faixa é o nome da classe prevista: "abaixo" ou "acima" (da média das notas)."""
    classe = int(MODELO.predict(entrada)[0])

    confianca = None
    if hasattr(MODELO, "predict_proba"):
        posicao = list(MODELO.classes_).index(classe)
        confianca = round(float(MODELO.predict_proba(entrada)[0][posicao]), 3)
    return CLASSES[classe], confianca


def tem_medida(vinho):
    """O vinho tem pelo menos uma característica além do tipo? Só com o tipo,
    o modelo daria a mesma resposta para qualquer tinto (ou branco, rosé...)."""
    return any(vinho.get(a) is not None for a in ATRIBUTOS if a != "tipo")


def motivo_sem_classificacao(vinho):
    """Diz por que o modelo NÃO deve classificar o vinho, ou None se ele pode classificar.
    Vale para a busca (onde chegam vinhos sem álcool e culinários) e para a comparação."""
    if vinho.get("tipo") is None:
        return "Tipo desconhecido (vinho sem álcool, culinário ou sem informação): escolha o tipo do vinho."
    if not tem_medida(vinho):
        return const.MSG_SEM_MEDIDAS
    alcool = vinho.get("alcool")
    minimo, maximo = METADADOS["faixa_alcool"]
    if alcool is not None and not minimo <= alcool <= maximo:
        return (f"Álcool de {alcool:g}% fora da faixa do dataset ({minimo:g}% a {maximo:g}%): "
                "bebida sem álcool, culinária ou que não é vinho.")
    return None


def estimar_valores(entrada, campos_estimados):
    """Valores usados no lugar dos números vazios (acidez pela uva; álcool e corpo pelo KNNImputer,
    primeiro passo do pipeline), para a tela mostrar o número estimado e não só a palavra "estimado"."""
    if not campos_estimados:
        return {}
    completa = MODELO[0].transform(entrada)
    return {a: round(float(completa[a].iloc[0]), 2) for a in campos_estimados}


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


def diferenca(atributo, valor, outro):
    """Diferença entre dois vinhos num atributo, na mesma escala para todos:
    números em "desvios padrão" (para que álcool ~13 e acidez 1 a 3 pesem igual);
    categorias valem 0 (iguais) ou DIFERENCA_CATEGORIA (diferentes)."""
    if atributo in NUMERICOS:
        return abs(valor - outro) / METADADOS["desvios"][atributo]
    iguais = normalizar_categoria(atributo, valor) == normalizar_categoria(atributo, outro)
    return 0.0 if iguais else const.DIFERENCA_CATEGORIA


def calcular_afinidade(vinho, favoritos):
    """Mede o quanto o vinho se parece com o favorito mais próximo (0 a 1).

    Compara só os atributos informados nos dois vinhos.
    Afinidade = 1 / (1 + diferença média).
    """
    if not favoritos:
        return None

    menor_distancia = None
    for favorito in favoritos:
        comuns = [a for a in ATRIBUTOS
                  if vinho.get(a) is not None and favorito.get(a) is not None]
        diferencas = [diferenca(a, vinho[a], favorito[a]) for a in comuns]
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
    descricao = const.DESCRICAO_FAIXA[faixa]
    if afinidade is None:
        return "sem_favoritos", f"O modelo prevê {descricao}. Marque vinhos que você gostou para uma resposta personalizada."

    parecido = afinidade >= const.AFINIDADE_MINIMA
    if faixa == "acima" and parecido:
        return "vai_gostar", f"Você provavelmente vai gostar: tende a ficar acima da média e é parecido com {com_referencia}."
    if faixa == "acima":
        return "vale_arriscar", f"Tende a ficar acima da média, mas é diferente {de_referencia}. Vale arriscar!"
    if parecido:
        return "talvez", f"Parecido com {com_referencia}, mas o modelo prevê {descricao}."
    return "nao_e_pra_voce", f"Provavelmente não é para você: {descricao} e diferente {de_referencia}."


def comparar_atributos(apreciado, experimentar):
    """Lista lado a lado todos os atributos do modelo, na ordem do notebook
    (vazio = o modelo estimou ou ignorou)."""
    return [{"atributo": a, "apreciado": apreciado.get(a), "experimentar": experimentar.get(a)}
            for a in ATRIBUTOS]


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

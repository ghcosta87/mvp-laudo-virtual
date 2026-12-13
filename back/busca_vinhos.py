"""Busca de dados do vinho em fontes externas.

- Código de barras -> Open Food Facts (base pública e gratuita, sem chave).
- Foto do rótulo -> Google Gemini (lê o texto do rótulo e devolve JSON).
  Sem GEMINI_API_KEY no .env, devolve uma leitura simulada para o MVP
  continuar funcionando (o front mostra o aviso).
"""
import json
import logging
import os

import requests

import constantes as const

logger = logging.getLogger(__name__)


class ErroBusca(Exception):
    """Erro ao consultar um serviço externo (vira 502/504 na rota)."""


def tipo_pelas_categorias(categorias):
    """Converte as categorias do Open Food Facts em 1 (tinto) / 0 (branco)."""
    if any("red-wine" in c for c in categorias):
        return 1
    if any("white-wine" in c for c in categorias):
        return 0
    return None


def buscar_por_codigo(codigo):
    """Consulta o Open Food Facts pelo código de barras.

    Retorna um dicionário no formato do VinhoEncontradoSchema ou None
    se o produto não existir na base.
    """
    url = const.URL_OPEN_FOOD_FACTS.format(codigo=codigo)
    try:
        resposta = requests.get(
            url,
            headers={"User-Agent": const.USER_AGENT},
            params={"fields": "product_name,brands,countries,categories_tags,nutriments"},
            timeout=const.TIMEOUT_API_SEGUNDOS,
        )
    except requests.Timeout as erro:
        raise ErroBusca("timeout") from erro
    except requests.RequestException as erro:
        raise ErroBusca(str(erro)) from erro

    if resposta.status_code == 404:
        return None
    if not resposta.ok:
        raise ErroBusca(f"Open Food Facts respondeu {resposta.status_code}")

    dados = resposta.json()
    if dados.get("status") != 1:
        return None

    produto = dados.get("product", {})
    nutrientes = produto.get("nutriments", {})

    # Açúcar vem em g/100 mL; o dataset usa g/L (multiplica por 10)
    acucar = nutrientes.get("sugars_100g")
    acucar = round(float(acucar) * 10, 2) if acucar is not None else None

    alcool = nutrientes.get("alcohol_100g", nutrientes.get("alcohol"))
    alcool = float(alcool) if alcool not in (None, "") else None

    return {
        "nome": produto.get("product_name") or None,
        "produtor": produto.get("brands") or None,
        "pais": produto.get("countries") or None,
        "tipo": tipo_pelas_categorias(produto.get("categories_tags", [])),
        "alcool": alcool,
        "acucar_residual": acucar,
        "fonte": "Open Food Facts",
    }


PROMPT_ROTULO = """
Você recebe a foto do rótulo de uma garrafa de vinho.
Responda SOMENTE um JSON com as chaves:
nome (string), produtor (string), pais (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null se rosé/espumante/desconhecido),
alcool (número, % vol.), acucar_residual (número em g/L, só se estiver escrito).
Use null para o que não estiver visível no rótulo. Não invente valores.
"""


def ler_rotulo(imagem_bytes, mime_type):
    """Lê o rótulo com o Gemini. Sem chave configurada, devolve dados simulados."""
    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        logger.warning("GEMINI_API_KEY ausente: usando leitura simulada")
        return leitura_simulada()

    # Import aqui dentro para o app subir mesmo sem a biblioteca instalada
    from google import genai
    from google.genai import types

    try:
        cliente = genai.Client(api_key=chave)
        resposta = cliente.models.generate_content(
            model=const.MODELO_GEMINI,
            contents=[
                types.Part.from_bytes(data=imagem_bytes, mime_type=mime_type),
                PROMPT_ROTULO,
            ],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        dados = json.loads(resposta.text)
    except json.JSONDecodeError as erro:
        raise ErroBusca("resposta do Gemini não é JSON") from erro
    except Exception as erro:  # o SDK lança vários tipos de erro de rede/API
        logger.exception("Erro ao chamar o Gemini")
        raise ErroBusca(str(erro)) from erro

    chaves = ["nome", "produtor", "pais", "safra", "tipo", "alcool", "acucar_residual"]
    vinho = {chave: dados.get(chave) for chave in chaves}
    vinho["fonte"] = "Leitura do rótulo (Gemini)"
    return vinho


def leitura_simulada():
    """Resposta fixa usada quando não há chave do Gemini (demonstração)."""
    return {
        "nome": "Vinho de demonstração",
        "produtor": "Prova Virtual",
        "pais": "Portugal",
        "safra": 2022,
        "tipo": 1,
        "alcool": 13.5,
        "acucar_residual": None,
        "fonte": "Simulação",
        "simulado": True,
        "aviso": const.MSG_DADOS_SIMULADOS,
    }

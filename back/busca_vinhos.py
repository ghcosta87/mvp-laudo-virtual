"""Busca de dados do vinho em fontes externas.

- Código de barras -> Open Food Facts (base pública e gratuita, sem chave). Com a chave do Gemini,
  busca a ficha técnica do vinho encontrado e, se o Open Food Facts não conhecer o código,
  pesquisa o código na internet para identificar o vinho.
- Vinho digitado (rota /vinhos/ficha) -> ficha técnica, antes de o modelo estimar os dados.
- Foto do rótulo -> Google Gemini (lê o texto do rótulo e devolve JSON) e, em seguida,
  Gemini + Google Search procuram a ficha técnica do vinho para preencher os dados de laboratório.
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
        return identificar_por_codigo(codigo)
    if not resposta.ok:
        raise ErroBusca(f"Open Food Facts respondeu {resposta.status_code}")

    dados = resposta.json()
    if dados.get("status") != 1:
        return identificar_por_codigo(codigo)

    produto = dados.get("product", {})
    nutrientes = produto.get("nutriments", {})

    # Açúcar vem em g/100 mL; o dataset usa g/L (multiplica por 10)
    acucar = nutrientes.get("sugars_100g")
    acucar = round(float(acucar) * 10, 2) if acucar is not None else None

    alcool = nutrientes.get("alcohol_100g", nutrientes.get("alcohol"))
    alcool = float(alcool) if alcool not in (None, "") else None

    vinho = {
        "nome": produto.get("product_name") or None,
        "produtor": produto.get("brands") or None,
        "pais": produto.get("countries") or None,
        "tipo": tipo_pelas_categorias(produto.get("categories_tags", [])),
        "alcool": alcool,
        "acucar_residual": acucar,
        "fonte": "Open Food Facts",
    }
    # O Open Food Facts quase nunca traz análise laboratorial: busca a ficha técnica do vinho
    return completar_com_ficha_tecnica(vinho, extras={"codigo_barras": codigo})


# Atributos de laboratório do dataset (Wine Quality), com as unidades que o modelo espera
CAMPOS_LABORATORIO = [
    "acidez_fixa", "acidez_volatil", "acido_citrico", "acucar_residual", "cloretos",
    "so2_livre", "so2_total", "densidade", "ph", "sulfatos",
]

PROMPT_ROTULO = """
Você recebe a foto do rótulo de uma garrafa de vinho.
Responda SOMENTE um JSON com as chaves:
nome (string), produtor (string), pais (string), regiao (string), uva (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null se rosé/espumante/desconhecido),
alcool (número, % vol.), acucar_residual (número em g/L, só se estiver escrito).
Use null para o que não estiver visível no rótulo. Não invente valores.
"""

PROMPT_PESQUISA_FICHA = """
Pesquise no Google a ficha técnica (análise laboratorial) deste vinho e diga quais valores ela publica:
{descricao}

Faça pelo menos duas pesquisas, por exemplo "<nome> <safra> ficha técnica" e
"<nome> <safra> technical sheet pH residual sugar". Priorize o site do produtor e PDFs de ficha técnica.
Se não achar a safra informada, use a safra mais próxima do mesmo vinho e diga qual foi.

Relate, para cada valor encontrado, o número, a unidade exatamente como publicada e a página de onde veio:
teor alcoólico, acidez total ou fixa, acidez volátil, ácido cítrico, açúcar residual, cloretos,
SO2 livre, SO2 total, densidade, pH e sulfatos. Não estime nem use valores de outros vinhos.
"""

PROMPT_EXTRAIR_FICHA = """
Abaixo está um relatório de pesquisa sobre a ficha técnica de um vinho.
Extraia SOMENTE os valores que o relatório afirma terem sido publicados para este vinho
e responda SOMENTE um JSON com as chaves abaixo, convertendo para estas unidades:
- alcool: % vol.
- acidez_fixa: g/L de ácido tartárico. Se só houver "acidez total", use esse valor.
  Se a acidez estiver em g/L de ácido sulfúrico (H2SO4), multiplique por 1,53.
- acidez_volatil: g/L de ácido acético.
- acido_citrico: g/L.
- acucar_residual: g/L.
- cloretos: g/L de cloreto de sódio (se estiver em mg/L, divida por 1000).
- so2_livre: mg/L.
- so2_total: mg/L.
- densidade: g/cm³.
- ph: pH.
- sulfatos: g/L de sulfato de potássio.
- safra_encontrada: inteiro, a safra da ficha técnica usada (ou null).
- observacao: frase curta dizendo de onde vieram os dados ou por que não foram encontrados.
Use null para todo valor que o relatório não traga. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{relatorio}
"""


PROMPT_IDENTIFICAR_CODIGO = """
Pesquise no Google o código de barras (EAN/GTIN) {codigo} e descubra a qual produto ele pertence.
Se for um vinho, diga o nome completo, o produtor, o país, a safra (se houver), se é tinto, branco,
rosé ou espumante, e o teor alcoólico, citando as páginas onde encontrou. Se o código não for de um vinho
ou não for encontrado, diga isso claramente. Não adivinhe.
"""

PROMPT_EXTRAIR_IDENTIFICACAO = """
Abaixo está um relatório de pesquisa sobre um código de barras.
Responda SOMENTE um JSON com as chaves:
e_vinho (true/false), nome (string), produtor (string), pais (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null para rosé/espumante/desconhecido), alcool (número, % vol.).
Use null para o que o relatório não trouxer. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{relatorio}
"""


def extrair_json(texto):
    """Extrai o primeiro objeto JSON de um texto (o modelo às vezes responde em bloco ```json)."""
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fim <= inicio:
        raise ErroBusca("resposta do Gemini não tem JSON")
    try:
        return json.loads(texto[inicio:fim + 1])
    except json.JSONDecodeError as erro:
        raise ErroBusca("resposta do Gemini não é JSON") from erro


def limites_do_schema(campo):
    """Lê os limites (ge/le) que o VinhoSchema aceita para um campo."""
    from schemas import VinhoSchema  # import local: evita dependência circular na carga

    minimo = maximo = None
    for regra in VinhoSchema.model_fields[campo].metadata:
        minimo = getattr(regra, "ge", minimo)
        maximo = getattr(regra, "le", maximo)
    return minimo, maximo


def para_numero(valor):
    """Converte 6.49, "6.49" ou "6,49" em float. Retorna None para o que não for número."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, str):
        try:
            return float(valor.strip().replace(",", "."))
        except ValueError:
            return None
    return None


def validar_laboratorio(dados):
    """Mantém só os valores numéricos dentro dos limites aceitos pelo modelo.
    Um número fora da faixa (ex.: pH 35) é descartado em vez de ir para a predição."""
    validos = {}
    for campo in CAMPOS_LABORATORIO + ["alcool"]:
        valor = para_numero(dados.get(campo))
        if valor is None:
            continue
        minimo, maximo = limites_do_schema(campo)
        if (minimo is not None and valor < minimo) or (maximo is not None and valor > maximo):
            logger.warning("Valor fora da faixa descartado: %s=%s", campo, valor)
            continue
        validos[campo] = round(float(valor), 4)
    return validos


def descrever_vinho(vinho):
    """Monta a descrição usada na busca da ficha técnica."""
    partes = [
        f"Nome: {vinho.get('nome')}",
        f"Produtor: {vinho.get('produtor') or 'desconhecido'}",
        f"País: {vinho.get('pais') or 'desconhecido'}",
        f"Região: {vinho.get('regiao') or 'desconhecida'}",
        f"Uva: {vinho.get('uva') or 'desconhecida'}",
        f"Safra: {vinho.get('safra') or 'desconhecida'}",
        f"Tipo: {dict([(1, 'tinto'), (0, 'branco')]).get(vinho.get('tipo'), 'desconhecido')}",
    ]
    if vinho.get("codigo_barras"):
        partes.append(f"Código de barras (EAN): {vinho['codigo_barras']}")
    return "\n".join(partes)


def fontes_da_busca(resposta):
    """Lista as páginas que o Google Search devolveu para embasar a resposta."""
    fontes = []
    try:
        trechos = resposta.candidates[0].grounding_metadata.grounding_chunks or []
    except (AttributeError, IndexError, TypeError):
        return fontes
    for trecho in trechos:
        web = getattr(trecho, "web", None)
        if web and web.uri and web.uri.startswith("https://"):
            fontes.append({"titulo": web.title or web.domain or "fonte", "url": web.uri})
    return fontes[:const.MAX_FONTES_FICHA]


def buscar_ficha_tecnica(cliente, types, vinho):
    """Busca os dados de laboratório do vinho em duas etapas:
    1) pesquisa com Google Search (texto livre: pedir JSON aqui faz o modelo pular a busca);
    2) extração do relatório para JSON, sem internet, só com o que o relatório traz.
    Retorna (valores validados, fontes, observação)."""
    pesquisa = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_PESQUISA_FICHA.format(descricao=descrever_vinho(vinho)),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    fontes = fontes_da_busca(pesquisa)
    if not fontes:
        # Sem páginas de fonte, a resposta veio da "memória" do modelo: não confiamos nos números
        logger.warning("Ficha técnica sem fontes da busca: valores descartados")
        return {}, [], None

    extracao = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_EXTRAIR_FICHA.format(relatorio=pesquisa.text or ""),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    dados = extrair_json(extracao.text or "")
    return validar_laboratorio(dados), fontes, dados.get("observacao")


def completar_com_ficha_tecnica(vinho, cliente=None, types=None, extras=None):
    """Preenche os dados de laboratório de um vinho já identificado (pelo rótulo ou pelo
    código de barras) com a ficha técnica encontrada na internet.

    O que já está no vinho tem prioridade: a ficha só preenche campos vazios.
    Sem chave do Gemini, sem nome do vinho ou com a busca desligada, devolve o vinho como veio.
    """
    vinho.setdefault("campos_ficha_tecnica", [])
    vinho.setdefault("fontes", [])
    vinho.setdefault("ficha_consultada", False)
    if not const.BUSCAR_FICHA_TECNICA or not vinho.get("nome"):
        return vinho

    if cliente is None:
        cliente, types = criar_cliente_gemini()
        if cliente is None:
            return vinho

    vinho["ficha_consultada"] = True
    contexto = {**vinho, **(extras or {})}
    try:
        laboratorio, fontes, observacao = buscar_ficha_tecnica(cliente, types, contexto)
    except Exception:  # a busca é um extra: se falhar, os dados já encontrados continuam valendo
        logger.exception("Erro ao buscar a ficha técnica")
        vinho["aviso"] = const.MSG_FICHA_NAO_ENCONTRADA
        return vinho

    for campo, valor in laboratorio.items():
        if vinho.get(campo) is None:
            vinho[campo] = valor
            vinho["campos_ficha_tecnica"].append(campo)
    vinho["fontes"] = fontes
    # O aviso só fala em "dados de laboratório" se algum deles veio mesmo da ficha
    if any(campo in CAMPOS_LABORATORIO for campo in vinho["campos_ficha_tecnica"]):
        vinho["aviso"] = const.MSG_FICHA_ENCONTRADA
    elif vinho["campos_ficha_tecnica"]:
        vinho["aviso"] = const.MSG_FICHA_SO_ALCOOL
    else:
        vinho["aviso"] = observacao or const.MSG_FICHA_NAO_ENCONTRADA
    logger.info("Ficha técnica: %d campos preenchidos, %d fontes",
                len(vinho["campos_ficha_tecnica"]), len(fontes))
    return vinho


def criar_cliente_gemini():
    """Retorna (cliente, types) do Gemini, ou (None, None) se não houver chave."""
    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        return None, None
    from google import genai
    from google.genai import types
    return genai.Client(api_key=chave), types


def identificar_por_codigo(codigo):
    """Quando o Open Food Facts não conhece o código, pesquisa o código no Google (via Gemini)
    para descobrir qual vinho é e, se achar, busca a ficha técnica dele.
    Retorna None se não houver chave, se nada for encontrado ou se o produto não for vinho."""
    cliente, types = criar_cliente_gemini()
    if cliente is None:
        return None
    try:
        pesquisa = cliente.models.generate_content(
            model=const.MODELO_GEMINI,
            contents=PROMPT_IDENTIFICAR_CODIGO.format(codigo=codigo),
            config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
        )
        fontes = fontes_da_busca(pesquisa)
        if not fontes:
            logger.info("Código %s: busca sem fontes, vinho não identificado", codigo)
            return None
        extracao = cliente.models.generate_content(
            model=const.MODELO_GEMINI,
            contents=PROMPT_EXTRAIR_IDENTIFICACAO.format(relatorio=pesquisa.text or ""),
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        dados = extrair_json(extracao.text or "")
    except Exception:  # sem identificação, a rota responde "não encontrado"
        logger.exception("Erro ao identificar o código de barras com o Gemini")
        return None

    if not dados.get("e_vinho") or not dados.get("nome"):
        return None
    tipo = dados.get("tipo") if dados.get("tipo") in (0, 1) else None
    vinho = {
        "nome": dados.get("nome"),
        "produtor": dados.get("produtor"),
        "pais": dados.get("pais"),
        "safra": dados.get("safra") if isinstance(dados.get("safra"), int) else None,
        "tipo": tipo,
        "alcool": validar_laboratorio({"alcool": dados.get("alcool")}).get("alcool"),
        "fonte": "Busca do código de barras na internet (Gemini)",
    }
    vinho = completar_com_ficha_tecnica(vinho, cliente, types, extras={"codigo_barras": codigo})
    # As páginas que identificaram o vinho também são fontes
    vinho["fontes"] = (fontes + vinho["fontes"])[:const.MAX_FONTES_FICHA]
    return vinho


def buscar_ficha(vinho):
    """Busca só a ficha técnica de um vinho digitado pelo usuário (rota /vinhos/ficha).
    É chamada antes de comparar, quando o vinho não tem nenhum dado de laboratório."""
    resultado = {chave: vinho.get(chave) for chave in ("nome", "produtor", "safra", "tipo", "alcool")}
    resultado["fonte"] = "Ficha técnica (Gemini)"
    resultado = completar_com_ficha_tecnica(resultado)
    if not resultado["ficha_consultada"]:
        resultado["aviso"] = const.MSG_SEM_CHAVE_FICHA
    return resultado


def ler_rotulo(imagem_bytes, mime_type):
    """Lê o rótulo com o Gemini e, se achar o nome do vinho, busca a ficha técnica
    (dados de laboratório) na internet. Sem chave configurada, devolve dados simulados."""
    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        logger.warning("GEMINI_API_KEY ausente: usando leitura simulada")
        return leitura_simulada()

    # Import aqui dentro para o app subir mesmo sem a biblioteca instalada
    from google import genai
    from google.genai import types

    # 1) Leitura do rótulo (só o que está escrito na garrafa)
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
        dados = extrair_json(resposta.text or "")
    except ErroBusca:
        raise
    except Exception as erro:  # o SDK lança vários tipos de erro de rede/API
        logger.exception("Erro ao chamar o Gemini")
        raise ErroBusca(str(erro)) from erro

    chaves = ["nome", "produtor", "pais", "safra", "tipo", "alcool", "acucar_residual"]
    vinho = {chave: dados.get(chave) for chave in chaves}
    vinho["fonte"] = "Leitura do rótulo (Gemini)"

    # 2) Ficha técnica: completa os dados de laboratório que o rótulo não traz
    extras = {"regiao": dados.get("regiao"), "uva": dados.get("uva")}
    return completar_com_ficha_tecnica(vinho, cliente, types, extras)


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

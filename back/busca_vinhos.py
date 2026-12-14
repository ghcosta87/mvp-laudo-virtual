"""Busca de dados do vinho em fontes externas.

- Código de barras -> Open Food Facts (base pública e gratuita, sem chave). Com a chave do Gemini,
  busca a ficha técnica do vinho encontrado e, se o Open Food Facts não conhecer o código,
  pesquisa o código na internet para identificar o vinho.
- Vinho digitado (rota /vinhos/ficha) -> ficha técnica, antes de o modelo estimar os dados.
- Texto (rota /vinhos/busca, tela "Procurar vinhos") -> Open Food Facts + Gemini com Google Search,
  sem repetidos; a rota classifica cada vinho com o modelo.
- Foto do rótulo -> Google Gemini (lê o texto do rótulo e devolve JSON) e, em seguida,
  Gemini + Google Search procuram a ficha técnica do vinho para preencher os dados de laboratório.
  Sem GEMINI_API_KEY no .env, devolve uma leitura simulada para o MVP
  continuar funcionando (o front mostra o aviso).
"""
import json
import logging
import os
import re
import time
import unicodedata
from urllib.parse import urlparse

import requests

import constantes as const
import modelo

logger = logging.getLogger(__name__)


class ErroBusca(Exception):
    """Erro ao consultar um serviço externo (vira 502/504 na rota)."""


# Palavras que indicam a cor do vinho no nome ou nas categorias (sem acentos, minúsculas).
# Rosé e espumante ficam sem tipo de propósito: o dataset só tem tintos e brancos.
PALAVRAS_TINTO = {"tinto", "tinta", "red", "rouge", "rosso", "malbec", "cabernet", "merlot", "syrah", "shiraz",
                  "tannat", "carmenere", "tempranillo", "sangiovese", "nebbiolo", "zinfandel", "primitivo",
                  "touriga", "bonarda", "montepulciano", "grenache", "garnacha", "pinotage", "vinhao", "barbera"}
PALAVRAS_BRANCO = {"branco", "white", "blanc", "bianco", "blanco", "chardonnay", "riesling", "alvarinho",
                   "albarino", "loureiro", "viognier", "chenin", "moscato", "torrontes", "gewurztraminer",
                   "grigio", "gris", "semillon", "verdejo", "arinto", "trebbiano"}
PALAVRAS_FORA_DO_DATASET = {"rose", "rosado", "rosato", "espumante", "sparkling", "prosecco", "champagne",
                            "cava", "frisante", "spumante", "cremant", "dealcoholized", "dealcoholised",
                            "desalcoolizado", "alkoholfrei", "gluhwein", "gluehwein", "culinario", "cooking"}
FRASES_SEM_ALCOOL = ("alcohol free", "sem alcool", "sin alcohol", "non alcoholic", "zero alcool")


def tipo_pelo_texto(*textos):
    """Deduz 1 (tinto) / 0 (branco) pelo nome e pelas categorias do vinho.
    Retorna None se for rosé/espumante, se não houver pista ou se as pistas se contradisserem."""
    texto = normalizar(" ".join(str(t) for t in textos if t))
    palavras = set(texto.split())
    if palavras & PALAVRAS_FORA_DO_DATASET or any(frase in texto for frase in FRASES_SEM_ALCOOL):
        return None
    tinto, branco = bool(palavras & PALAVRAS_TINTO), bool(palavras & PALAVRAS_BRANCO)
    if tinto != branco:
        return 1 if tinto else 0
    # Vinho verde sem cor no nome: a grande maioria é branco (é também a região do dataset)
    if not tinto and "vinho verde" in texto:
        return 0
    return None


def tipo_pelas_categorias(categorias, nome=None):
    """Converte as categorias do Open Food Facts em 1 (tinto) / 0 (branco).
    Muitos produtos só têm a categoria genérica "en:wines": aí a cor vem do nome."""
    if any("red-wine" in c for c in categorias):
        return 1
    if any("white-wine" in c for c in categorias):
        return 0
    # "en:rose-wines" vira "en rose wines": as palavras soltas entram na busca por pistas
    return tipo_pelo_texto(nome, *[c.replace("-", " ") for c in categorias])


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
        "tipo": tipo_pelas_categorias(produto.get("categories_tags", []), produto.get("product_name")),
        "alcool": alcool,
        "acucar_residual": acucar,
        "fonte": "Open Food Facts",
    }
    # O Open Food Facts quase nunca traz análise laboratorial: busca a ficha técnica do vinho
    return estimar_acucar(completar_com_ficha_tecnica(vinho, extras={"codigo_barras": codigo}))


# Atributos de laboratório do dataset (Wine Quality), com as unidades que o modelo espera
CAMPOS_LABORATORIO = ["acucar_residual", "acidez_fixa", "ph"]

PROMPT_ROTULO = """
Você recebe a foto do rótulo de uma garrafa de vinho.
Responda SOMENTE um JSON com as chaves:
nome (string), produtor (string), pais (string), regiao (string), uva (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null se rosé/espumante/desconhecido),
alcool (número, % vol.), acucar_residual (número em g/L, só se estiver escrito),
classificacao_acucar (string: "seco", "meio seco", "suave" ou "doce", exatamente como escrito no rótulo).
Use null para o que não estiver visível no rótulo. Não invente valores.
"""

PROMPT_PESQUISA_FICHA = """
Pesquise no Google a ficha técnica (análise laboratorial) deste vinho e diga quais valores ela publica:
{descricao}

Faça pelo menos duas pesquisas, por exemplo "<nome> <safra> ficha técnica" e
"<nome> <safra> technical sheet pH residual sugar". Priorize o site do produtor e PDFs de ficha técnica.
Se não achar a safra informada, use a safra mais próxima do mesmo vinho e diga qual foi.

Relate, para cada valor encontrado, o número, a unidade exatamente como publicada e a página de onde veio:
teor alcoólico, açúcar residual, acidez total e pH. Não estime nem use valores de outros vinhos.
Se alguma página publicar a nota média dada pelo público (consumidores) a este vinho, como a do Vivino,
relate a nota, a escala (ex.: de 1 a 5) e o site.
"""

PROMPT_EXTRAIR_FICHA = """
Abaixo está um relatório de pesquisa sobre a ficha técnica de um vinho.
Extraia SOMENTE os valores que o relatório afirma terem sido publicados para este vinho
e responda SOMENTE um JSON com as chaves abaixo, convertendo para estas unidades:
- alcool: % vol.
- acidez_fixa: g/L de ácido tartárico. Se só houver "acidez total", use esse valor.
  Se a acidez estiver em g/L de ácido sulfúrico (H2SO4), multiplique por 1,53.
- acucar_residual: g/L.
- ph: pH.
- safra_encontrada: inteiro, a safra da ficha técnica usada (ou null).
- nota_publico: número, a nota média dada pelo público (ex.: Vivino), ou null.
- nota_publico_escala: 5 ou 100, a nota máxima da escala usada.
- nota_publico_fonte: string, o nome do site da nota (ex.: "Vivino").
- observacao: frase curta dizendo de onde vieram os dados ou por que não foram encontrados.
Use null para todo valor que o relatório não traga. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{relatorio}
"""


PROMPT_IDENTIFICAR_CODIGO = """
Pesquise no Google o código de barras (EAN/GTIN) {codigo} e descubra a qual produto ele pertence.
Se for um vinho, diga o nome completo, o produtor, o país, a safra (se houver), se é tinto, branco,
rosé ou espumante, se é seco, meio seco ou suave, e o teor alcoólico, citando as páginas onde encontrou. Se o código não for de um vinho
ou não for encontrado, diga isso claramente. Não adivinhe.
"""

PROMPT_EXTRAIR_IDENTIFICACAO = """
Abaixo está um relatório de pesquisa sobre um código de barras.
Responda SOMENTE um JSON com as chaves:
e_vinho (true/false), nome (string), produtor (string), pais (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null para rosé/espumante/desconhecido), alcool (número, % vol.),
classificacao_acucar (string: "seco", "meio seco", "suave" ou "doce", se o relatório disser).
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


def validar_nota_publico(dados):
    """Nota do público (ex.: Vivino 3,9 de 5) só se vier com escala conhecida, dentro dela e com o site."""
    nota = para_numero(dados.get("nota_publico"))
    escala = para_numero(dados.get("nota_publico_escala"))
    fonte = dados.get("nota_publico_fonte")
    if nota is None or escala not in const.ESCALAS_NOTA_PUBLICO or not 0 < nota <= escala:
        return {}
    if not isinstance(fonte, str) or not fonte.strip():
        return {}
    return {"nota_publico": round(nota, 1), "nota_publico_escala": int(escala),
            "nota_publico_fonte": fonte.strip()[:40]}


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
    Retorna (valores validados, fontes, observação, nota do público)."""
    pesquisa = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_PESQUISA_FICHA.format(descricao=descrever_vinho(vinho)),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    fontes = fontes_da_busca(pesquisa)
    if not fontes:
        # Sem páginas de fonte, a resposta veio da "memória" do modelo: não confiamos nos números
        logger.warning("Ficha técnica sem fontes da busca: valores descartados")
        return {}, [], None, {}

    extracao = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_EXTRAIR_FICHA.format(relatorio=pesquisa.text or ""),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    dados = extrair_json(extracao.text or "")
    return validar_laboratorio(dados), fontes, dados.get("observacao"), validar_nota_publico(dados)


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
        laboratorio, fontes, observacao, nota = buscar_ficha_tecnica(cliente, types, contexto)
    except Exception:  # a busca é um extra: se falhar, os dados já encontrados continuam valendo
        logger.exception("Erro ao buscar a ficha técnica")
        vinho["aviso"] = const.MSG_FICHA_NAO_ENCONTRADA
        return vinho

    for campo, valor in laboratorio.items():
        if vinho.get(campo) is None:
            vinho[campo] = valor
            vinho["campos_ficha_tecnica"].append(campo)
    vinho["fontes"] = fontes
    vinho.update(nota)  # nota do público, se alguma página publicou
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


def estimar_acucar(vinho, classificacao=None):
    """Depois da ficha técnica: se o açúcar continua vazio e o rótulo (ou o nome) traz a
    classificação de doçura, preenche o valor típico dela e avisa que é uma estimativa."""
    if vinho.get("acucar_residual") is not None:
        return vinho
    encontrada = modelo.classificacao_acucar(classificacao, vinho.get("nome"))
    if encontrada is None:
        return vinho
    valor = const.ACUCAR_POR_CLASSIFICACAO[encontrada]
    vinho["acucar_residual"] = valor
    aviso = const.MSG_ACUCAR_PELA_CLASSIFICACAO.format(valor=valor, classificacao=encontrada)
    vinho["aviso"] = f"{vinho['aviso']} {aviso}" if vinho.get("aviso") else aviso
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
    vinho = estimar_acucar(vinho, dados.get("classificacao_acucar"))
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
    vinho = completar_com_ficha_tecnica(vinho, cliente, types, extras)
    return estimar_acucar(vinho, dados.get("classificacao_acucar"))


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
        "aviso": const.MSG_DADOS_SIMULADOS,
    }


# ---------------------------------------------------------------------------
# Busca por texto (tela "Procurar vinhos")
# ---------------------------------------------------------------------------

PROMPT_PESQUISA_LISTA = """
Pesquise no Google vinhos reais, tintos ou brancos, que correspondam a esta busca: "{termo}".
Liste até {limite} vinhos diferentes. Para cada um, diga o nome completo, o produtor, o país, a safra,
se é tinto ou branco, se é seco, meio seco ou suave, o teor alcoólico e o endereço (URL completa) da página oficial do vinho no site do
produtor ou de uma loja onde ele é vendido. Procure também a ficha técnica do produtor e relate os valores de
laboratório publicados (açúcar residual, acidez total e pH), com a unidade exatamente como publicada,
e a nota média dada pelo público (consumidores), como a do Vivino, com a escala e o site.
Não invente vinhos nem valores: só o que as páginas encontradas trazem.
"""

PROMPT_EXTRAIR_LISTA = """
Abaixo está um relatório de pesquisa com uma lista de vinhos.
Responda SOMENTE um JSON no formato {{"vinhos": [ ... ]}}, um objeto por vinho, com as chaves:
nome (string), produtor (string), pais (string), safra (inteiro),
tipo (1 para tinto, 0 para branco, null para rosé/espumante/desconhecido), alcool (% vol.),
classificacao_acucar (string: "seco", "meio seco", "suave" ou "doce", se o relatório disser),
acucar_residual (g/L), acidez_fixa (g/L de ácido tartárico; se só houver "acidez total", use esse valor;
se estiver em g/L de H2SO4, multiplique por 1,53), ph,
url_compra (string: a URL completa, começando com https://, da página do vinho no produtor ou numa loja,
exatamente como está no relatório),
nota_publico (número: nota média dada pelo público, ex.: Vivino), nota_publico_escala (5 ou 100),
nota_publico_fonte (string: nome do site da nota).
Use null para todo valor que o relatório não traga. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{relatorio}
"""

# Cache em memória: {termo normalizado: (momento, resultado)}. Some quando o servidor reinicia.
_CACHE_BUSCA = {}


def normalizar(texto):
    """Minúsculas, sem acentos e sem pontuação: "Château Margaux!" -> "chateau margaux"."""
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", texto.lower()).strip()


def sem_prefixo(valor):
    """O Open Food Facts devolve "xx:tesco-finest" / "en:united-states": vira "tesco finest"."""
    return valor.split(":", 1)[-1].replace("-", " ").strip()


def safra_no_nome(nome):
    """Procura um ano (1900 a 2099) no nome do vinho, ex.: "Malbec Reserva 2021" -> 2021."""
    achado = re.search(r"\b(19\d{2}|20\d{2})\b", nome or "")
    return int(achado.group(1)) if achado else None


def buscar_open_food_facts(termo, limite):
    """Busca vinhos por texto no Open Food Facts (serviço de busca novo, que não exige login)."""
    try:
        resposta = requests.get(
            const.URL_BUSCA_OPEN_FOOD_FACTS,
            headers={"User-Agent": const.USER_AGENT},
            params={
                "q": f'{termo} categories:"en:wines"',  # só produtos da categoria vinhos
                "page_size": limite,
                "fields": "product_name,brands,categories,nutriments,countries",
            },
            timeout=const.TIMEOUT_API_SEGUNDOS,
        )
        resposta.raise_for_status()
        produtos = resposta.json().get("hits", [])
    except (requests.RequestException, ValueError) as erro:
        raise ErroBusca(str(erro)) from erro

    vinhos = []
    for produto in produtos:
        nome = (produto.get("product_name") or "").strip()
        if not nome:
            continue
        nutrientes = produto.get("nutriments") or {}
        acucar = para_numero(nutrientes.get("sugars_100g"))
        vinho = {
            "nome": nome,
            "produtor": ", ".join(sem_prefixo(m) for m in produto.get("brands") or []) or None,
            "pais": ", ".join(sem_prefixo(p).title() for p in produto.get("countries") or []) or None,
            "safra": safra_no_nome(nome),
            "tipo": tipo_pelas_categorias(produto.get("categories") or [], nome),
            "fonte": "Open Food Facts",
            # açúcar vem em g/100 mL; o dataset usa g/L
            **validar_laboratorio({"alcool": nutrientes.get("alcohol_100g"),
                                   "acucar_residual": acucar * 10 if acucar is not None else None}),
        }
        vinhos.append(vinho)
    return vinhos


def paginas_da_busca(resposta):
    """Todas as páginas que o Google Search consultou: {domínio: url}.
    O título do trecho costuma ser o domínio (ex.: "kaikenwines.com"); a url é um
    redirecionamento do Google que leva à página."""
    paginas = {}
    try:
        trechos = resposta.candidates[0].grounding_metadata.grounding_chunks or []
    except (AttributeError, IndexError, TypeError):
        return paginas
    for trecho in trechos:
        web = getattr(trecho, "web", None)
        if not web or not (web.uri or "").startswith("https://"):
            continue
        for valor in (getattr(web, "domain", None), getattr(web, "title", None)):
            if valor and "." in valor and " " not in valor:
                paginas.setdefault(valor.lower().removeprefix("www."), web.uri)
    return paginas


# Palavras comuns em nomes de vinícolas: não servem para reconhecer o site do produtor
PALAVRAS_GENERICAS = {"vinhos", "vinho", "wines", "wine", "winery", "bodega", "bodegas", "vina", "vinos",
                      "quinta", "adega", "estate", "vineyard", "vineyards", "cellars", "domaine", "chateau"}


def site_do_produtor(produtor, paginas):
    """Procura, entre as páginas consultadas, uma do site do produtor
    (ex.: produtor "Kaiken" -> kaikenwines.com). Retorna a url ou None."""
    palavras = [p for p in normalizar(produtor).split() if len(p) >= 4 and p not in PALAVRAS_GENERICAS]
    if not palavras:
        return None
    juntas = "".join(normalizar(produtor).split())
    for dominio, url in paginas.items():
        nome_site = dominio.split(".")[0].replace("-", "")
        if juntas in nome_site or any(p in nome_site for p in palavras):
            return url
    return None


def validar_url_compra(url, dominios):
    """Aceita o link de compra só se for https e de um site que a busca consultou.
    Um endereço que não veio da busca pode ter sido inventado pelo modelo: vira None
    e a tela usa a pesquisa do Google no lugar."""
    if not isinstance(url, str) or not url.startswith("https://") or len(url) > 500:
        return None
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if any(host == d or host.endswith("." + d) for d in dominios):
        return url
    return None


def buscar_internet(cliente, types, termo, limite):
    """Pede ao Gemini, com Google Search, uma lista de vinhos reais com a ficha técnica.
    Retorna (vinhos, fontes). Sem páginas de fonte, a lista é descartada (pode ser inventada)."""
    pesquisa = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_PESQUISA_LISTA.format(termo=termo, limite=limite),
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    fontes = fontes_da_busca(pesquisa)
    if not fontes:
        return None, []

    extracao = cliente.models.generate_content(
        model=const.MODELO_GEMINI,
        contents=PROMPT_EXTRAIR_LISTA.format(relatorio=pesquisa.text or ""),
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    lista = extrair_json(extracao.text or "").get("vinhos") or []
    paginas = paginas_da_busca(pesquisa)

    vinhos = []
    for dados in lista[:limite]:
        if not isinstance(dados, dict) or not dados.get("nome"):
            continue
        safra = para_numero(dados.get("safra"))
        vinhos.append({
            "nome": str(dados["nome"])[:120],
            "produtor": dados.get("produtor") or None,
            "pais": dados.get("pais") or None,
            "safra": int(safra) if safra and 1900 <= safra <= 2100 else None,
            "tipo": dados.get("tipo") if dados.get("tipo") in (0, 1) else tipo_pelo_texto(dados["nome"]),
            "fonte": "Internet (Gemini)",
            # o modelo usa para estimar o açúcar quando ele não vem na ficha
            "classificacao_acucar": modelo.classificacao_acucar(dados.get("classificacao_acucar")),
            # 1º o link citado no relatório (se for de um site consultado); 2º o site do produtor
            "url_compra": (validar_url_compra(dados.get("url_compra"), paginas)
                           or site_do_produtor(dados.get("produtor"), paginas)),
            **validar_laboratorio(dados),
            **validar_nota_publico(dados),
        })
    return vinhos, fontes


def chave_vinho(vinho):
    """Identifica repetidos: mesmo nome, produtor e safra (sem acento/maiúscula)."""
    return (normalizar(vinho.get("nome")), normalizar(vinho.get("produtor")), vinho.get("safra"))


def juntar_sem_repetidos(*listas):
    """Junta as listas das fontes. Se o mesmo vinho aparecer duas vezes, fica o primeiro
    e ele ganha os campos que só o segundo tinha (ex.: código de barras + dados de laboratório)."""
    unicos = {}
    for lista in listas:
        for vinho in lista:
            chave = chave_vinho(vinho)
            if chave not in unicos:
                unicos[chave] = dict(vinho)
                continue
            existente = unicos[chave]
            for campo, valor in vinho.items():
                if existente.get(campo) is None and valor is not None:
                    existente[campo] = valor
    return list(unicos.values())


def procurar_vinhos(termo, limite=const.LIMITE_BUSCA_PADRAO):
    """Busca vinhos por texto no Open Food Facts e na internet (Gemini + Google Search).

    Uma fonte que falhar não derruba a outra: o problema vira um aviso.
    Retorna {"vinhos": [...], "fontes": [...], "avisos": [...]} (sem a classificação do modelo).
    """
    chave_cache = (normalizar(termo), limite)
    guardado = _CACHE_BUSCA.get(chave_cache)
    if guardado and time.time() - guardado[0] < const.CACHE_BUSCA_SEGUNDOS:
        return guardado[1]

    avisos = []
    try:
        do_off = buscar_open_food_facts(termo, limite)
    except ErroBusca as erro:
        logger.warning("Busca no Open Food Facts falhou: %s", erro)
        do_off = []
        avisos.append(const.MSG_BUSCA_OFF_FALHOU)

    da_internet, fontes = [], []
    cliente, types = criar_cliente_gemini()
    if cliente is None:
        avisos.append(const.MSG_BUSCA_SEM_CHAVE)
    else:
        try:
            da_internet, fontes = buscar_internet(cliente, types, termo, limite)
            if da_internet is None:
                da_internet = []
                avisos.append(const.MSG_BUSCA_SEM_FONTES)
        except Exception:  # o SDK lança vários tipos de erro de rede/API
            logger.exception("Busca na internet falhou")
            avisos.append(const.MSG_BUSCA_INTERNET_FALHOU)

    # A internet vem primeiro: costuma ter mais dados de laboratório
    resultado = {"vinhos": juntar_sem_repetidos(da_internet, do_off), "fontes": fontes, "avisos": avisos}
    logger.info("Busca: %d do Open Food Facts, %d da internet, %d sem repetidos",
                len(do_off), len(da_internet), len(resultado["vinhos"]))

    # Só guarda no cache se nenhuma fonte falhou (senão a próxima tentativa já repetiria a falha)
    if not avisos or avisos == [const.MSG_BUSCA_SEM_CHAVE]:
        if len(_CACHE_BUSCA) >= const.CACHE_BUSCA_MAXIMO:
            _CACHE_BUSCA.pop(next(iter(_CACHE_BUSCA)))  # remove a busca mais antiga
        _CACHE_BUSCA[chave_cache] = (time.time(), resultado)
    return resultado

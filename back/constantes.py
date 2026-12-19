"""Constantes e mensagens usadas no back-end do Prova Virtual, separadas por assunto."""
from pathlib import Path

# ==========================================
# 1. MODELO DE MACHINE LEARNING
# ==========================================

# Caminhos dos arquivos do modelo (exportados pelo notebook do Colab)
PASTA_BASE = Path(__file__).resolve().parent
CAMINHO_MODELO = PASTA_BASE / "ml_model" / "modelo_vinho.pkl"
CAMINHO_METADADOS = PASTA_BASE / "ml_model" / "metadados_modelo.json"

# Valores que o modelo conhece (os mesmos do notebook, seção 4.1).
# Tipos: o X-Wines tem tintos, brancos, rosés, espumantes, de sobremesa e fortificados (Porto).
TIPOS = ("tinto", "branco", "rose", "espumante", "sobremesa", "fortificado")
ELABORACOES = ("varietal", "blend")  # uma uva só ou corte de várias uvas
CORPO_MAXIMO = 5                     # 1 = muito leve ... 5 = muito encorpado
ACIDEZ_MAXIMA = 3                    # 1 = baixa, 2 = média, 3 = alta
OUTROS = "outros"                    # país ou uva que o modelo não conhece (agrupados no treino)

# Como o veredito descreve cada classe do modelo (nota do público acima ou abaixo da média)
DESCRICAO_FAIXA = {"abaixo": "nota abaixo da média", "acima": "nota acima da média"}


# ==========================================
# 2. REGRAS DA RECOMENDAÇÃO
# ==========================================

AFINIDADE_MINIMA = 0.5        # a partir daqui o vinho é "parecido" com o que o usuário aprecia
# Na semelhança, um tipo, país, uva ou elaboração diferente pesa como 2 desvios padrão de um número
# (ex.: 2,6 pontos de álcool): senão um tinto e um espumante de uvas e países diferentes ficariam "parecidos"
DIFERENCA_CATEGORIA = 2.0
ESCALAS_NOTA_PUBLICO = (5, 100)  # nota do público aceita: de 1 a 5 (Vivino) ou de 0 a 100
MAX_FAVORITOS = 50            # limite de favoritos aceitos por requisição


# ==========================================
# 3. FOTO DO RÓTULO (UPLOAD)
# ==========================================

TAMANHO_MAXIMO_IMAGEM = 5 * 1024 * 1024  # 5 MB
TIPOS_IMAGEM_PERMITIDOS = {"image/jpeg", "image/png", "image/webp"}


# ==========================================
# 4. OPEN FOOD FACTS (CÓDIGO DE BARRAS E BUSCA POR TEXTO)
# ==========================================

URL_OPEN_FOOD_FACTS = "https://world.openfoodfacts.org/api/v2/product/{codigo}.json"
USER_AGENT = "ProvaVirtual/1.0 (projeto academico)"
TIMEOUT_API_SEGUNDOS = 10
URL_BUSCA_OPEN_FOOD_FACTS = "https://search.openfoodfacts.org/search"  # busca por texto, sem login


# ==========================================
# 5. GOOGLE GEMINI (RÓTULO, FICHA DO VINHO E BUSCA NA INTERNET)
# ==========================================

MODELO_GEMINI = "gemini-3.1-flash-lite"
BUSCAR_FICHA_TECNICA = True   # depois de ler o rótulo, busca a ficha do vinho na internet
MAX_FONTES_FICHA = 5          # quantas páginas de fonte mostrar na tela

# Tela "Procurar vinhos"
LIMITE_BUSCA_PADRAO = 12      # vinhos por fonte na tela "Procurar vinhos"
LIMITE_BUSCA_MAXIMO = 30
CACHE_BUSCA_SEGUNDOS = 3600   # repete a mesma busca sem gastar cota do Gemini por 1 hora
CACHE_BUSCA_MAXIMO = 100      # buscas guardadas em memória


# ==========================================
# 6. TIPO DO VINHO PELO TEXTO (NOME E CATEGORIAS)
# ==========================================

# Palavras que indicam o tipo do vinho no nome ou nas categorias (sem acentos, minúsculas).
# Conferidas nesta ordem: "espumante rosé" é espumante e "porto tawny" é fortificado.
PALAVRAS_TIPO = {
    "espumante": {"espumante", "sparkling", "prosecco", "champagne", "cava", "frisante", "spumante", "cremant",
                  "brut", "asti"},
    "fortificado": {"porto", "port", "tawny", "madeira", "marsala", "jerez", "sherry", "xerez", "fortificado",
                    "fortified", "licoroso"},
    "sobremesa": {"sobremesa", "dessert", "sauternes", "tokaji", "icewine", "eiswein", "passito"},
    "rose": {"rose", "rosado", "rosato"},
}
FRASES_SOBREMESA = ("colheita tardia", "late harvest", "vendange tardive")
PALAVRAS_TINTO = {"tinto", "tinta", "red", "rouge", "rosso", "malbec", "cabernet", "merlot", "syrah", "shiraz",
                  "tannat", "carmenere", "tempranillo", "sangiovese", "nebbiolo", "zinfandel", "primitivo",
                  "touriga", "bonarda", "montepulciano", "grenache", "garnacha", "pinotage", "vinhao", "barbera"}
PALAVRAS_BRANCO = {"branco", "white", "blanc", "bianco", "blanco", "chardonnay", "riesling", "alvarinho",
                   "albarino", "loureiro", "viognier", "chenin", "moscato", "torrontes", "gewurztraminer",
                   "grigio", "gris", "semillon", "verdejo", "arinto", "trebbiano"}
PALAVRAS_FORA_DO_DATASET = {"dealcoholized", "dealcoholised", "desalcoolizado", "alkoholfrei", "gluhwein",
                            "gluehwein", "culinario", "cooking"}
FRASES_SEM_ALCOOL = ("alcohol free", "sem alcool", "sin alcohol", "non alcoholic", "zero alcool")

# Categorias do Open Food Facts, na mesma ordem de conferência (ex.: "en:sparkling-wines")
CATEGORIAS_OPEN_FOOD_FACTS = {"sparkling-wines": "espumante", "fortified-wines": "fortificado",
                              "dessert-wines": "sobremesa", "rose-wines": "rose",
                              "red-wines": "tinto", "white-wines": "branco"}

# Palavras comuns em nomes de vinícolas: não servem para reconhecer o site do produtor
PALAVRAS_GENERICAS = {"vinhos", "vinho", "wines", "wine", "winery", "bodega", "bodegas", "vina", "vinos",
                      "quinta", "adega", "estate", "vineyard", "vineyards", "cellars", "domaine", "chateau"}


# ==========================================
# 7. PROMPTS DO GEMINI
# ==========================================

# Como o Gemini deve responder cada característica (igual ao notebook, seção 4.1)
FORMATO_CARACTERISTICAS = """
- pais: código ISO de 2 letras do país onde o vinho foi produzido (ex.: "AR", "BR", "FR").
- uva: nome da uva principal (ex.: "Malbec").
- elaboracao: "varietal" se for feito de uma uva só, "blend" se for um corte de uvas.
- alcool: teor alcoólico, % vol.
- corpo: 1 (muito leve), 2 (leve), 3 (médio), 4 (encorpado) ou 5 (muito encorpado).
- acidez: 1 (baixa), 2 (média) ou 3 (alta).
"""

TIPOS_GEMINI = '"tinto", "branco", "rose", "espumante", "sobremesa" ou "fortificado"'

# Leitura da foto do rótulo
PROMPT_ROTULO = f"""
Você recebe a foto do rótulo de uma garrafa de vinho.
Responda SOMENTE um JSON com as chaves:
nome (string), produtor (string), regiao (string), safra (inteiro),
tipo ({TIPOS_GEMINI}; null se não for vinho, se for sem álcool ou desconhecido)
e as características abaixo:
{FORMATO_CARACTERISTICAS}
Use null para o que não estiver visível no rótulo. Não invente valores.
"""

# Ficha do vinho: 1) pesquisa com Google Search; 2) extração do relatório para JSON
PROMPT_PESQUISA_FICHA = """
Pesquise no Google este vinho e diga quais características as páginas sobre ele publicam:
{descricao}

Faça pelo menos duas pesquisas, por exemplo "<nome> <safra> ficha técnica" e "<nome> vivino".
Priorize o site do produtor, fichas técnicas e páginas de lojas e do Vivino sobre este vinho.

Relate, para cada característica encontrada, o valor exatamente como publicado e a página de onde veio:
país de origem, uva principal, se é varietal (uma uva) ou blend (corte de uvas), teor alcoólico,
corpo (de muito leve a muito encorpado) e acidez (baixa, média ou alta). Não estime nem use dados de outros vinhos.
Se alguma página publicar a nota média dada pelo público (consumidores) a este vinho, como a do Vivino,
relate a nota, a escala (ex.: de 1 a 5) e o site.
"""

PROMPT_EXTRAIR_FICHA = """
Abaixo está um relatório de pesquisa sobre as características de um vinho.
Extraia SOMENTE os valores que o relatório afirma terem sido publicados para este vinho
e responda SOMENTE um JSON com as chaves abaixo:
{formato}
- nota_publico: número, a nota média dada pelo público (ex.: Vivino), ou null.
- nota_publico_escala: 5 ou 100, a nota máxima da escala usada.
- nota_publico_fonte: string, o nome do site da nota (ex.: "Vivino").
- observacao: frase curta dizendo de onde vieram os dados ou por que não foram encontrados.
Use null para todo valor que o relatório não traga. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{relatorio}
"""

# Código de barras que o Open Food Facts não conhece
PROMPT_IDENTIFICAR_CODIGO = """
Pesquise no Google o código de barras (EAN/GTIN) {codigo} e descubra a qual produto ele pertence.
Se for um vinho, diga o nome completo, o produtor, o país de origem, a uva principal, a safra (se houver),
se é tinto, branco, rosé, espumante, de sobremesa ou fortificado (como o vinho do Porto) e o teor alcoólico,
citando as páginas onde encontrou. Se o código não for de um vinho ou não for encontrado, diga isso claramente.
Não adivinhe.
"""

PROMPT_EXTRAIR_IDENTIFICACAO = f"""
Abaixo está um relatório de pesquisa sobre um código de barras.
Responda SOMENTE um JSON com as chaves:
e_vinho (true/false), nome (string), produtor (string), safra (inteiro),
tipo ({TIPOS_GEMINI}; null se desconhecido),
pais (código ISO de 2 letras do país de origem), uva (string, a uva principal), alcool (número, % vol.).
Use null para o que o relatório não trouxer. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{{relatorio}}
"""

# Busca por texto (tela "Procurar vinhos")
PROMPT_PESQUISA_LISTA = """
Pesquise no Google vinhos reais que correspondam a esta busca: "{termo}".
Liste até {limite} vinhos diferentes. Para cada um, diga o nome completo, o produtor, o país de origem, a safra,
se é tinto, branco, rosé, espumante, de sobremesa ou fortificado, e o endereço (URL completa) da página oficial
do vinho no site do produtor ou de uma loja onde ele é vendido. Relate também as características publicadas:
uva principal, se é varietal (uma uva) ou blend (corte), teor alcoólico, corpo (de muito leve a muito encorpado)
e acidez (baixa, média ou alta), e a nota média dada pelo público (consumidores), como a do Vivino,
com a escala e o site.
Não invente vinhos nem valores: só o que as páginas encontradas trazem.
"""

PROMPT_EXTRAIR_LISTA = f"""
Abaixo está um relatório de pesquisa com uma lista de vinhos.
Responda SOMENTE um JSON no formato {{{{"vinhos": [ ... ]}}}}, um objeto por vinho, com as chaves:
nome (string), produtor (string), safra (inteiro),
tipo ({TIPOS_GEMINI}; null se desconhecido),
url_compra (string: a URL completa, começando com https://, da página do vinho no produtor ou numa loja,
exatamente como está no relatório),
nota_publico (número: nota média dada pelo público, ex.: Vivino), nota_publico_escala (5 ou 100),
nota_publico_fonte (string: nome do site da nota)
e as características abaixo:
{FORMATO_CARACTERISTICAS}
Use null para todo valor que o relatório não traga. Não acrescente nada que não esteja no relatório.

RELATÓRIO:
{{relatorio}}
"""


# ==========================================
# 8. MENSAGENS
# ==========================================

MSG_SEM_MEDIDAS = ("Só o tipo não basta para o modelo classificar: informe pelo menos mais uma característica "
                   "(álcool, corpo, acidez, uva, país ou elaboração).")
MSG_DADOS_INVALIDOS = "Dados inválidos. Confira os campos"
MSG_CODIGO_INVALIDO = "Código de barras inválido. Use só números (8 a 14 dígitos)."
MSG_VINHO_NAO_ENCONTRADO = "Vinho não encontrado na base pública. Preencha os dados manualmente."
MSG_API_INDISPONIVEL = "Serviço de busca de vinhos indisponível no momento."
MSG_IMAGEM_INVALIDA = "Envie uma imagem JPG, PNG ou WEBP de até 5 MB."
MSG_ROTULO_NAO_LIDO = "Não foi possível ler o rótulo. Tente outra foto ou digite os dados."
MSG_FICHA_ENCONTRADA = ("Características preenchidas a partir da ficha do vinho encontrada na internet. "
                        "Confira as fontes.")
MSG_SEM_CHAVE_FICHA = ("Sem GEMINI_API_KEY no .env: a ficha do vinho não foi consultada e "
                       "o que faltar será estimado pelo modelo.")
MSG_FICHA_NAO_ENCONTRADA = "Ficha do vinho não encontrada: o que faltar será estimado pelo modelo."
MSG_BUSCA_SEM_CHAVE = ("Sem GEMINI_API_KEY no .env: a busca na internet foi pulada e "
                       "só aparecem vinhos do Open Food Facts.")
MSG_BUSCA_OFF_FALHOU = "O Open Food Facts não respondeu: só aparecem vinhos da internet."
MSG_BUSCA_INTERNET_FALHOU = "A busca na internet (Gemini) falhou: só aparecem vinhos do Open Food Facts."
MSG_BUSCA_SEM_FONTES = "A busca na internet não trouxe páginas de fonte: os vinhos dela foram descartados."
MSG_DADOS_SIMULADOS = "Leitura simulada: configure GEMINI_API_KEY no .env para ler rótulos de verdade."

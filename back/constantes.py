"""Constantes e mensagens usadas no back-end do Prova Virtual."""
from pathlib import Path

# Caminhos dos arquivos do modelo (exportados pelo notebook do Colab)
PASTA_BASE = Path(__file__).resolve().parent
CAMINHO_MODELO = PASTA_BASE / "ml_model" / "modelo_vinho.pkl"
CAMINHO_METADADOS = PASTA_BASE / "ml_model" / "metadados_modelo.json"

# Regras da recomendação
AFINIDADE_MINIMA = 0.5        # a partir daqui o vinho é "parecido" com o que o usuário aprecia
# Na semelhança, um tipo, país, uva ou elaboração diferente pesa como 2 desvios padrão de um número
# (ex.: 2,6 pontos de álcool): senão um tinto e um espumante de uvas e países diferentes ficariam "parecidos"
DIFERENCA_CATEGORIA = 2.0
ESCALAS_NOTA_PUBLICO = (5, 100)  # nota do público aceita: de 1 a 5 (Vivino) ou de 0 a 100
MAX_FAVORITOS = 50            # limite de favoritos aceitos por requisição

# Valores que o modelo conhece (os mesmos do notebook, seção 4.1).
# Tipos: o X-Wines tem tintos, brancos, rosés, espumantes, de sobremesa e fortificados (Porto).
TIPOS = ("tinto", "branco", "rose", "espumante", "sobremesa", "fortificado")
ELABORACOES = ("varietal", "blend")  # uma uva só ou corte de várias uvas
CORPO_MAXIMO = 5                     # 1 = muito leve ... 5 = muito encorpado
ACIDEZ_MAXIMA = 3                    # 1 = baixa, 2 = média, 3 = alta
OUTROS = "outros"                    # país ou uva que o modelo não conhece (agrupados no treino)

# Upload de foto do rótulo
TAMANHO_MAXIMO_IMAGEM = 5 * 1024 * 1024  # 5 MB
TIPOS_IMAGEM_PERMITIDOS = {"image/jpeg", "image/png", "image/webp"}

# Serviços externos
URL_OPEN_FOOD_FACTS = "https://world.openfoodfacts.org/api/v2/product/{codigo}.json"
USER_AGENT = "ProvaVirtual/1.0 (projeto academico)"
TIMEOUT_API_SEGUNDOS = 10
MODELO_GEMINI = "gemini-3.1-flash-lite"
BUSCAR_FICHA_TECNICA = True   # depois de ler o rótulo, busca os dados de laboratório na internet
MAX_FONTES_FICHA = 5          # quantas páginas de fonte mostrar na tela
URL_BUSCA_OPEN_FOOD_FACTS = "https://search.openfoodfacts.org/search"  # busca por texto, sem login
LIMITE_BUSCA_PADRAO = 12      # vinhos por fonte na tela "Procurar vinhos"
LIMITE_BUSCA_MAXIMO = 30
CACHE_BUSCA_SEGUNDOS = 3600   # repete a mesma busca sem gastar cota do Gemini por 1 hora
CACHE_BUSCA_MAXIMO = 100      # buscas guardadas em memória

# Mensagens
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

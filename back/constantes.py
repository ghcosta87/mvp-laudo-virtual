"""Constantes e mensagens usadas no back-end do Prova Virtual."""
from pathlib import Path

# Caminhos dos arquivos do modelo (exportados pelo notebook do Colab)
PASTA_BASE = Path(__file__).resolve().parent
CAMINHO_MODELO = PASTA_BASE / "ml_model" / "modelo_vinho.pkl"
CAMINHO_METADADOS = PASTA_BASE / "ml_model" / "metadados_modelo.json"

# Regras da recomendação
AFINIDADE_MINIMA = 0.5        # a partir daqui o vinho é "parecido" com os favoritos
# O dataset só tem vinhos de 8% a 14,9% de álcool: fora disso (sem álcool, culinário,
# fortificado) o modelo estaria chutando. Um pouco de folga em cima para tintos encorpados.
ALCOOL_MINIMO = 8.0
ALCOOL_MAXIMO = 16.0
ESCALAS_NOTA_PUBLICO = (5, 100)  # nota do público aceita: de 1 a 5 (Vivino) ou de 0 a 100
MAX_FAVORITOS = 50            # limite de favoritos aceitos por requisição
# Rótulo brasileiro: a classificação de doçura é obrigatória e define uma faixa de açúcar residual
# (seco até 4 g/L, meio seco de 4 a 25 g/L, suave/doce acima de 25 g/L). Quando o açúcar não é
# informado, usamos um valor típico de cada faixa em vez de deixar o modelo adivinhar
# (suave: fichas reais de tintos suaves brasileiros trazem de 33 a 55 g/L).
ACUCAR_POR_CLASSIFICACAO = {"seco": 2.0, "meio seco": 14.0, "suave": 45.0}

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
MSG_SEM_MEDIDAS = ("Sem nenhuma medida (álcool, açúcar, acidez ou pH): só o tipo não basta para o modelo "
                   "classificar.")
MSG_DADOS_INVALIDOS = "Dados inválidos. Confira os campos"
MSG_CODIGO_INVALIDO = "Código de barras inválido. Use só números (8 a 14 dígitos)."
MSG_VINHO_NAO_ENCONTRADO = "Vinho não encontrado na base pública. Preencha os dados manualmente."
MSG_API_INDISPONIVEL = "Serviço de busca de vinhos indisponível no momento."
MSG_IMAGEM_INVALIDA = "Envie uma imagem JPG, PNG ou WEBP de até 5 MB."
MSG_ACUCAR_PELA_CLASSIFICACAO = "Açúcar estimado em {valor:g} g/L pela classificação \"{classificacao}\" do rótulo."
MSG_ROTULO_NAO_LIDO = "Não foi possível ler o rótulo. Tente outra foto ou digite os dados."
MSG_FICHA_ENCONTRADA = ("Dados de laboratório preenchidos a partir da ficha técnica encontrada na internet. "
                        "Confira as fontes: podem ser de outra safra.")
MSG_FICHA_SO_ALCOOL = ("A ficha técnica encontrada traz só o teor alcoólico: "
                       "os dados de laboratório serão estimados pelo modelo.")
MSG_SEM_CHAVE_FICHA = ("Sem GEMINI_API_KEY no .env: a ficha técnica não foi consultada e "
                       "os dados de laboratório serão estimados pelo modelo.")
MSG_FICHA_NAO_ENCONTRADA = "Ficha técnica não encontrada: os dados de laboratório serão estimados pelo modelo."
MSG_BUSCA_SEM_CHAVE = ("Sem GEMINI_API_KEY no .env: a busca na internet foi pulada e "
                       "só aparecem vinhos do Open Food Facts.")
MSG_BUSCA_OFF_FALHOU = "O Open Food Facts não respondeu: só aparecem vinhos da internet."
MSG_BUSCA_INTERNET_FALHOU = "A busca na internet (Gemini) falhou: só aparecem vinhos do Open Food Facts."
MSG_BUSCA_SEM_FONTES = "A busca na internet não trouxe páginas de fonte: os vinhos dela foram descartados."
MSG_DADOS_SIMULADOS = "Leitura simulada: configure GEMINI_API_KEY no .env para ler rótulos de verdade."

"""Constantes e mensagens usadas no back-end do Prova Virtual."""
from pathlib import Path

# Caminhos dos arquivos do modelo (exportados pelo notebook do Colab)
PASTA_BASE = Path(__file__).resolve().parent
CAMINHO_MODELO = PASTA_BASE / "ml_model" / "modelo_vinho.pkl"
CAMINHO_METADADOS = PASTA_BASE / "ml_model" / "metadados_modelo.json"

# Regras da recomendação
AFINIDADE_MINIMA = 0.5        # a partir daqui o vinho é "parecido" com os favoritos
MAX_FAVORITOS = 50            # limite de favoritos aceitos por requisição

# Upload de foto do rótulo
TAMANHO_MAXIMO_IMAGEM = 5 * 1024 * 1024  # 5 MB
TIPOS_IMAGEM_PERMITIDOS = {"image/jpeg", "image/png", "image/webp"}

# Serviços externos
URL_OPEN_FOOD_FACTS = "https://world.openfoodfacts.org/api/v2/product/{codigo}.json"
USER_AGENT = "ProvaVirtual/1.0 (projeto academico)"
TIMEOUT_API_SEGUNDOS = 10
MODELO_GEMINI = "gemini-3.1-flash-lite"

# Mensagens
MSG_CODIGO_INVALIDO = "Código de barras inválido. Use só números (8 a 14 dígitos)."
MSG_VINHO_NAO_ENCONTRADO = "Vinho não encontrado na base pública. Preencha os dados manualmente."
MSG_API_INDISPONIVEL = "Serviço de busca de vinhos indisponível no momento."
MSG_IMAGEM_INVALIDA = "Envie uma imagem JPG, PNG ou WEBP de até 5 MB."
MSG_ROTULO_NAO_LIDO = "Não foi possível ler o rótulo. Tente outra foto ou digite os dados."
MSG_DADOS_SIMULADOS = "Leitura simulada: configure GEMINI_API_KEY no .env para ler rótulos de verdade."

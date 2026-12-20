"""Constantes e mensagens usadas no back-end do Laudo Virtual, separadas por assunto."""
from pathlib import Path

# ==========================================
# 1. MODELO DE MACHINE LEARNING
# ==========================================

# Caminhos dos arquivos do modelo (exportados pelo notebook do Colab)
PASTA_BASE = Path(__file__).resolve().parent
CAMINHO_MODELO = PASTA_BASE / "ml_model" / "modelo_vinho.pkl"
CAMINHO_METADADOS = PASTA_BASE / "ml_model" / "metadados_modelo.json"

# Tipo do vinho: o modelo recebe 1 (tinto) ou 0 (branco), como no notebook
TIPOS = {"tinto": 1, "branco": 0}

# Como a resposta descreve cada classe do modelo (nota dos especialistas >= 6 ou não)
DESCRICAO_CLASSE = {
    "sim": "O perfil da amostra é parecido com o de vinhos que receberam nota 6 ou mais dos especialistas.",
    "nao": "O perfil da amostra é parecido com o de vinhos que receberam nota abaixo de 6 dos especialistas.",
}


# ==========================================
# 2. ANÁLISE EM LOTE
# ==========================================

MAX_AMOSTRAS_LOTE = 5000                 # amostras aceitas por envio (o arquivo de brancos da UCI tem 4.898)
TAMANHO_MAXIMO_REQUISICAO = 4 * 1024 * 1024  # 4 MB de JSON


# ==========================================
# 3. MENSAGENS
# ==========================================

MSG_DADOS_INVALIDOS = "Dados inválidos. Confira os campos"
MSG_REQUISICAO_GRANDE = f"Envio grande demais: mande até {MAX_AMOSTRAS_LOTE} amostras por vez."
MSG_FORA_DA_FAIXA = ("{atributo}: {valor} está fora da faixa dos vinhos do treino ({minimo} a {maximo}). "
                     "A previsão é menos confiável.")

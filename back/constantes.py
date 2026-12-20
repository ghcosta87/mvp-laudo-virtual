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
# 2. LIMITES
# ==========================================

TAMANHO_MAXIMO_REQUISICAO = 16 * 1024  # 16 KB: uma amostra tem menos de 1 KB de JSON

# A partir de 17% de álcool o modelo passa a derrubar a previsão: nos vinhos do teste, com 17% ainda 96% saem
# "bem recebido"; com 18%, 83%; com 19%, 34%; com 20% ou mais, nenhum. Também é o teor dos vinhos fortificados
# (com aguardente adicionada), como o Porto (19% a 22%), que o modelo não conheceu.
ALCOOL_FORTIFICADO = 17


# ==========================================
# 3. MENSAGENS
# ==========================================

MSG_DADOS_INVALIDOS = "Dados inválidos. Confira os campos"
MSG_REQUISICAO_GRANDE = "Envio grande demais: a API recebe uma amostra por vez."
MSG_FORA_DA_FAIXA = ("{atributo}: {valor} está fora da faixa dos vinhos do treino ({minimo} a {maximo}). "
                     "A previsão é menos confiável.")
MSG_FORTIFICADO = ("alcool: acima de 17%, o modelo entende que o excesso de álcool prejudica o vinho e tende a "
                   "prever que ele não será bem recebido (com 20% ou mais, sempre). É também o teor dos vinhos "
                   "fortificados, como o Porto (19% a 22%), que o modelo não conheceu.")

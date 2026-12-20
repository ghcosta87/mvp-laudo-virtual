"""API do Laudo Virtual: carrega o modelo e responde às previsões de laboratório."""
import logging
import os
from http import HTTPStatus
from logging.handlers import RotatingFileHandler

from flask import Flask, request
from flask_cors import CORS
from pydantic import ValidationError

import constantes as const
import modelo
from schemas import AmostraSchema, LoteSchema

# Logging em arquivo (rotativo) e avisos no console
os.makedirs("logs", exist_ok=True)
file_handler = RotatingFileHandler("logs/debug.log", maxBytes=5_000_000,
                                   backupCount=3, encoding="utf-8")
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.WARNING)
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
                    handlers=[file_handler, console_handler])
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = const.TAMANHO_MAXIMO_REQUISICAO
CORS(app)


@app.errorhandler(ValidationError)
def dados_invalidos(erro):
    """Entrada fora do schema (Pydantic): responde 422 com os campos errados, sem repetir o que foi enviado."""
    return {"error": f"{const.MSG_DADOS_INVALIDOS} ({descrever_erros(erro.errors())})"}, \
        HTTPStatus.UNPROCESSABLE_ENTITY


def descrever_erros(erros):
    """Texto curto dos erros: "ph", ou "amostra 4: ph" no lote. Erro que envolve mais de um campo
    (ex.: SO2 livre maior que o total) aparece com a mensagem do schema."""
    partes = []
    for e in erros[:5]:  # no lote, as 5 primeiras bastam para o usuário achar o problema
        loc = list(e["loc"])
        if loc == ["amostras"]:
            partes.append(f"envie de 1 a {const.MAX_AMOSTRAS_LOTE} amostras")
            continue
        amostra = f"amostra {loc[1] + 1}: " if len(loc) >= 2 and loc[0] == "amostras" and isinstance(loc[1], int) else ""
        campo = loc[-1] if loc and not isinstance(loc[-1], int) and loc[-1] != "amostras" else None
        partes.append(amostra + (str(campo) if campo else e["msg"].removeprefix("Value error, ")))
    return ", ".join(dict.fromkeys(partes))


@app.errorhandler(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
def requisicao_grande(_erro):
    return {"error": const.MSG_REQUISICAO_GRANDE}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE


@app.get("/modelo")
def info_modelo():
    """Informações do modelo embarcado: algoritmo, atributos, classes, nota de corte,
    faixa de cada medida no treino, limite do lote e métricas do teste (a tela mostra no rodapé e nos campos)."""
    meta = modelo.METADADOS
    return {
        "dataset": meta["dataset"],
        "algoritmo": meta["algoritmo"],
        "atributos": meta["atributos"],
        "classes": modelo.CLASSES,
        "nota_corte": meta["nota_corte"],
        "faixas": meta["faixas"],
        "max_amostras_lote": const.MAX_AMOSTRAS_LOTE,
        "metricas_teste": meta["metricas_teste"],
    }, HTTPStatus.OK


@app.post("/predicao")
def predicao():
    """Prevê se a amostra analisada no laboratório tende a ser bem recebida."""
    amostra = AmostraSchema.model_validate(request.get_json(silent=True) or {}).model_dump()
    resultado = modelo.analisar_amostra(amostra)
    # Loga só o resultado, nunca as medidas enviadas (ver docs/DETALHES.md, segurança)
    logger.info("Predição: %s (%d avisos)", resultado["classe"], len(resultado["avisos"]))
    return resultado, HTTPStatus.OK


@app.post("/predicao/lote")
def predicao_lote():
    """Prevê várias amostras de uma vez (ex.: um arquivo CSV com as análises do laboratório)."""
    lote = LoteSchema.model_validate(request.get_json(silent=True) or {})
    resultado = modelo.analisar_lote([a.model_dump() for a in lote.amostras])
    logger.info("Lote: %d amostras, %d bem recebidas", resultado["total"], resultado["bem_recebidas"])
    return resultado, HTTPStatus.OK


if __name__ == "__main__":
    app.run(debug=True, threaded=True)

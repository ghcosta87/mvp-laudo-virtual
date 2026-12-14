"""API do Prova Virtual: carrega o modelo e responde às predições."""
import logging
import os
from http import HTTPStatus
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv
from flask import Flask, request
from flask_cors import CORS
from pydantic import ValidationError

import busca_vinhos
import constantes as const
import modelo
from schemas import BuscaQuerySchema, ComparacaoSchema, FichaPedidoSchema, PredicaoSchema

load_dotenv()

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
app.config["MAX_CONTENT_LENGTH"] = const.TAMANHO_MAXIMO_IMAGEM
CORS(app)


@app.errorhandler(ValidationError)
def dados_invalidos(erro):
    """Entrada fora do schema (Pydantic): responde 422 com uma mensagem só, sem repetir o que foi enviado."""
    campos = ", ".join(dict.fromkeys(str(e["loc"][-1]) for e in erro.errors() if e["loc"]))
    return {"error": f"{const.MSG_DADOS_INVALIDOS} ({campos})" if campos else const.MSG_DADOS_INVALIDOS}, \
        HTTPStatus.UNPROCESSABLE_ENTITY


@app.get("/modelo")
def info_modelo():
    """Informações do modelo embarcado (algoritmo, atributos e métricas do teste)."""
    meta = modelo.METADADOS
    return {
        "algoritmo": meta["algoritmo"],
        "atributos": meta["atributos"],
        "classes": modelo.CLASSES,
        "metricas_teste": meta["metricas_teste"],
    }, HTTPStatus.OK


@app.post("/predicao")
def predicao():
    """Prevê a faixa de qualidade do vinho e compara com os favoritos do usuário."""
    body = PredicaoSchema.model_validate(request.get_json(silent=True) or {})
    vinho = body.vinho.model_dump()
    favoritos = [f.model_dump() for f in body.favoritos]

    motivo = modelo.motivo_sem_classificacao(vinho)
    if motivo:
        return {"error": motivo}, HTTPStatus.UNPROCESSABLE_ENTITY
    resultado = modelo.avaliar_vinho(vinho, favoritos)
    # Loga só o resultado, nunca os dados do usuário (ver README, seção de segurança)
    logger.info("Predição: %s (afinidade=%s, %d favoritos)",
                resultado["veredito"], resultado["afinidade"], len(favoritos))
    return resultado, HTTPStatus.OK


@app.post("/comparacao")
def comparacao():
    """Compara o vinho que o usuário aprecia com o vinho que ele quer experimentar."""
    body = ComparacaoSchema.model_validate(request.get_json(silent=True) or {})
    apreciado, experimentar = body.apreciado.model_dump(), body.experimentar.model_dump()
    # Sem nenhuma medida (ou com álcool fora do dataset) o modelo não deve opinar
    for nome_lado, vinho in (("Vinho que eu aprecio", apreciado), ("Vinho que quero experimentar", experimentar)):
        motivo = modelo.motivo_sem_classificacao(vinho)
        if motivo:
            return {"error": f"{nome_lado}: {motivo}"}, HTTPStatus.UNPROCESSABLE_ENTITY
    resultado = modelo.comparar_vinhos(apreciado, experimentar)
    # Loga só o resultado, nunca os dados do usuário (ver docs/DETALHES.md, segurança)
    logger.info("Comparação: %s (afinidade=%s)", resultado["veredito"], resultado["afinidade"])
    return resultado, HTTPStatus.OK


@app.get("/vinhos/busca")
def procurar_vinhos():
    """Procura vinhos por texto (Open Food Facts + internet) e classifica cada um com o modelo.
    Filtros e ordenação ficam na tela, para não repetir a busca a cada clique."""
    query = BuscaQuerySchema.model_validate(request.args.to_dict())
    termo = query.termo.strip()
    encontrados = busca_vinhos.procurar_vinhos(termo, query.limite)

    vinhos = []
    for vinho in encontrados["vinhos"]:
        # cópia: o resultado da busca fica no cache sem alteração
        motivo = modelo.motivo_sem_classificacao(vinho)
        classificado = {**vinho, "faixa": None, "confianca": None, "campos_estimados": [], "motivo": motivo,
                        # "seco", "meio seco" ou "suave", da ficha ou do nome (dá o açúcar quando ele falta)
                        "classificacao_acucar": modelo.classificacao_acucar(vinho.get("classificacao_acucar"),
                                                                            vinho.get("nome"))}
        if motivo is None:
            classificado.update(modelo.avaliar_qualidade(vinho))
        vinhos.append(classificado)

    logger.info("Busca por texto: %d vinhos", len(vinhos))  # o termo digitado não vai para o log
    return {
        "termo": termo,
        "total": len(vinhos),
        "faixas": modelo.CLASSES,
        "vinhos": vinhos,
        "fontes": encontrados["fontes"],
        "avisos": encontrados["avisos"],
    }, HTTPStatus.OK


@app.get("/vinhos/codigo/<codigo>")
def buscar_por_codigo(codigo):
    """Busca o vinho pelo código de barras no Open Food Facts (ou, se não estiver lá, na internet via Gemini)."""
    codigo = codigo.strip()
    if not codigo.isdigit() or not 8 <= len(codigo) <= 14:
        return {"error": const.MSG_CODIGO_INVALIDO}, HTTPStatus.BAD_REQUEST

    try:
        vinho = busca_vinhos.buscar_por_codigo(codigo)
    except busca_vinhos.ErroBusca as erro:
        logger.warning("Falha no Open Food Facts: %s", erro)
        if str(erro) == "timeout":
            return {"error": const.MSG_API_INDISPONIVEL}, HTTPStatus.GATEWAY_TIMEOUT
        return {"error": const.MSG_API_INDISPONIVEL}, HTTPStatus.BAD_GATEWAY

    if vinho is None:
        return {"error": const.MSG_VINHO_NAO_ENCONTRADO}, HTTPStatus.NOT_FOUND
    return vinho, HTTPStatus.OK


@app.post("/vinhos/ficha")
def buscar_ficha():
    """Pesquisa a ficha técnica (dados de laboratório) de um vinho digitado, antes de o modelo estimar."""
    body = FichaPedidoSchema.model_validate(request.get_json(silent=True) or {})
    return busca_vinhos.buscar_ficha(body.model_dump()), HTTPStatus.OK


@app.post("/vinhos/rotulo")
def ler_rotulo():
    """Lê a foto do rótulo e devolve os dados encontrados (nome, tipo, álcool...)."""
    imagem = request.files.get("imagem")
    if imagem is None or imagem.mimetype not in const.TIPOS_IMAGEM_PERMITIDOS:
        return {"error": const.MSG_IMAGEM_INVALIDA}, HTTPStatus.BAD_REQUEST

    # A imagem fica só em memória: não é gravada em disco
    try:
        vinho = busca_vinhos.ler_rotulo(imagem.read(), imagem.mimetype)
    except busca_vinhos.ErroBusca:
        return {"error": const.MSG_ROTULO_NAO_LIDO}, HTTPStatus.BAD_GATEWAY
    return vinho, HTTPStatus.OK


@app.errorhandler(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
def imagem_grande(_erro):
    return {"error": const.MSG_IMAGEM_INVALIDA}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE


if __name__ == "__main__":
    app.run(debug=True, threaded=True)

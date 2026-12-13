"""Testes da integração do modelo com a API (rodar dentro da pasta back: pytest -v)."""
import io
from http import HTTPStatus

import pytest

import busca_vinhos
from app import app


@pytest.fixture
def cliente():
    app.config["TESTING"] = True
    return app.test_client()


def test_predicao_so_com_tipo_e_alcool(cliente):
    resposta = cliente.post("/predicao", json={"vinho": {"tipo": 1, "alcool": 13.5}})
    assert resposta.status_code == HTTPStatus.OK
    dados = resposta.get_json()
    assert isinstance(dados["alta_qualidade"], bool)
    assert "alcool" not in dados["campos_estimados"]
    assert "ph" in dados["campos_estimados"]
    assert dados["afinidade"] is None


def test_vinho_igual_ao_favorito_tem_afinidade_maxima(cliente):
    vinho = {"tipo": 0, "alcool": 12.0, "acucar_residual": 2.0}
    resposta = cliente.post("/predicao", json={"vinho": vinho, "favoritos": [vinho]})
    assert resposta.get_json()["afinidade"] == 1.0


def test_predicao_rejeita_dados_invalidos(cliente):
    resposta = cliente.post("/predicao", json={"vinho": {"tipo": 5, "alcool": -1}})
    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_codigo_de_barras_invalido(cliente):
    resposta = cliente.get("/vinhos/codigo/abc")
    assert resposta.status_code == HTTPStatus.BAD_REQUEST


def test_comparacao_de_dois_vinhos(cliente):
    corpo = {
        "apreciado": {"nome": "Meu tinto", "tipo": 1, "alcool": 13.5},
        "experimentar": {"tipo": 1, "alcool": 12.0, "acucar_residual": 2.0},
    }
    resposta = cliente.post("/comparacao", json=corpo)
    assert resposta.status_code == HTTPStatus.OK
    dados = resposta.get_json()
    for lado in ("apreciado", "experimentar"):
        assert isinstance(dados[lado]["alta_qualidade"], bool)
    assert 0 < dados["afinidade"] <= 1
    assert "acucar_residual" not in dados["experimentar"]["campos_estimados"]
    assert "acucar_residual" in dados["apreciado"]["campos_estimados"]
    atributos = {linha["atributo"]: linha for linha in dados["atributos"]}
    assert atributos["alcool"] == {"atributo": "alcool", "apreciado": 13.5, "experimentar": 12.0}
    assert atributos["acucar_residual"]["apreciado"] is None


def test_comparacao_de_vinhos_iguais_tem_afinidade_maxima(cliente):
    vinho = {"tipo": 0, "alcool": 11.0}
    resposta = cliente.post("/comparacao", json={"apreciado": vinho, "experimentar": vinho})
    assert resposta.get_json()["afinidade"] == 1.0


def test_comparacao_exige_os_dois_vinhos(cliente):
    resposta = cliente.post("/comparacao", json={"apreciado": {"tipo": 1}})
    assert resposta.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


# ---------- Leitura do rótulo / ficha técnica (sem chamar a internet) ----------


def test_extrair_json_de_bloco_markdown():
    texto = 'Aqui está:\n```json\n{"ph": 3.4, "so2_total": 120}\n```'
    assert busca_vinhos.extrair_json(texto) == {"ph": 3.4, "so2_total": 120}


def test_extrair_json_sem_json_gera_erro():
    with pytest.raises(busca_vinhos.ErroBusca):
        busca_vinhos.extrair_json("não encontrei a ficha técnica")


def test_validar_laboratorio_descarta_valores_fora_da_faixa():
    dados = {"ph": 35, "so2_total": 120, "acidez_volatil": "0,4", "acucar_residual": "2.8",
             "cloretos": True, "densidade": 0.995, "sulfatos": "não informado"}
    assert busca_vinhos.validar_laboratorio(dados) == {
        "so2_total": 120.0, "acidez_volatil": 0.4, "acucar_residual": 2.8, "densidade": 0.995,
    }


def test_rotulo_sem_chave_usa_leitura_simulada(cliente, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    resposta = cliente.post("/vinhos/rotulo", data={"imagem": (io.BytesIO(b"x"), "r.png", "image/png")},
                            content_type="multipart/form-data")
    assert resposta.status_code == HTTPStatus.OK
    assert resposta.get_json()["simulado"] is True


class RespostaFalsa:
    """Imita a resposta do requests para o Open Food Facts."""
    status_code = 200
    ok = True

    def json(self):
        return {"status": 1, "product": {
            "product_name": "Vinho do Teste", "brands": "Adega X", "countries": "Portugal",
            "categories_tags": ["en:red-wines"], "nutriments": {"alcohol_100g": 13.0},
        }}


def test_codigo_de_barras_completa_com_a_ficha_tecnica(cliente, monkeypatch):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaFalsa())
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    contextos = []

    def ficha_falsa(_cliente, _types, contexto):
        contextos.append(contexto)
        # a ficha traz um álcool diferente: o do Open Food Facts deve ser mantido
        return {"ph": 3.4, "so2_total": 110.0, "alcool": 14.5}, [{"titulo": "produtor", "url": "https://x"}], None

    monkeypatch.setattr(busca_vinhos, "buscar_ficha_tecnica", ficha_falsa)
    dados = cliente.get("/vinhos/codigo/5601012011500").get_json()

    assert dados["fonte"] == "Open Food Facts"
    assert dados["ph"] == 3.4 and dados["so2_total"] == 110.0
    assert dados["alcool"] == 13.0
    assert sorted(dados["campos_ficha_tecnica"]) == ["ph", "so2_total"]
    assert dados["fontes"][0]["url"] == "https://x"
    assert contextos[0]["codigo_barras"] == "5601012011500"


def test_codigo_de_barras_sem_chave_traz_so_o_open_food_facts(cliente, monkeypatch):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaFalsa())
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    dados = cliente.get("/vinhos/codigo/5601012011500").get_json()
    assert dados["nome"] == "Vinho do Teste"
    assert dados["campos_ficha_tecnica"] == []
    assert dados.get("ph") is None


def test_ficha_so_com_alcool_nao_diz_que_achou_laboratorio(monkeypatch):
    monkeypatch.setattr(busca_vinhos, "buscar_ficha_tecnica",
                        lambda *a: ({"alcool": 12.5}, [{"titulo": "loja", "url": "https://x"}], None))
    vinho = busca_vinhos.completar_com_ficha_tecnica({"nome": "Vinho"}, cliente=object(), types=None)
    assert vinho["campos_ficha_tecnica"] == ["alcool"]
    assert vinho["aviso"] == busca_vinhos.const.MSG_FICHA_SO_ALCOOL


def test_ficha_de_vinho_digitado(cliente, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    monkeypatch.setattr(busca_vinhos, "buscar_ficha_tecnica",
                        lambda *a: ({"ph": 3.3, "acidez_fixa": 5.5}, [{"titulo": "produtor", "url": "https://x"}], None))
    resposta = cliente.post("/vinhos/ficha", json={"nome": "Vinho Digitado 2020", "tipo": 1})
    assert resposta.status_code == HTTPStatus.OK
    dados = resposta.get_json()
    assert dados["ficha_consultada"] is True
    assert dados["ph"] == 3.3 and sorted(dados["campos_ficha_tecnica"]) == ["acidez_fixa", "ph"]


def test_ficha_sem_chave_avisa_que_vai_estimar(cliente, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    dados = cliente.post("/vinhos/ficha", json={"nome": "Vinho Digitado"}).get_json()
    assert dados["ficha_consultada"] is False
    assert dados["aviso"] == busca_vinhos.const.MSG_SEM_CHAVE_FICHA


def test_ficha_exige_nome(cliente):
    assert cliente.post("/vinhos/ficha", json={"tipo": 1}).status_code == HTTPStatus.UNPROCESSABLE_ENTITY


class RespostaNaoEncontrada:
    status_code = 404
    ok = False


def test_codigo_fora_do_open_food_facts_tenta_identificar(cliente, monkeypatch):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaNaoEncontrada())
    chamados = []

    def identificar_falso(codigo):
        chamados.append(codigo)
        return {"nome": "Vinho Achado na Internet", "fonte": "Busca do código de barras na internet (Gemini)",
                "campos_ficha_tecnica": [], "fontes": [], "ficha_consultada": True}

    monkeypatch.setattr(busca_vinhos, "identificar_por_codigo", identificar_falso)
    resposta = cliente.get("/vinhos/codigo/7891234567895")
    assert resposta.status_code == HTTPStatus.OK
    assert resposta.get_json()["nome"] == "Vinho Achado na Internet"
    assert chamados == ["7891234567895"]


def test_codigo_nao_identificado_continua_404(cliente, monkeypatch):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaNaoEncontrada())
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert cliente.get("/vinhos/codigo/7891234567895").status_code == HTTPStatus.NOT_FOUND

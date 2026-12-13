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

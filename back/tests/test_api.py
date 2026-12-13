"""Testes da integração do modelo com a API (rodar dentro da pasta back: pytest -v)."""
from http import HTTPStatus

import pytest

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

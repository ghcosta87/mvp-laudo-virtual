"""Testes da integração do modelo com a API (rodar dentro da pasta back: pytest -v)."""
import io
from http import HTTPStatus

import pytest

import busca_vinhos
import modelo
from app import app


@pytest.fixture
def cliente():
    app.config["TESTING"] = True
    return app.test_client()


def test_predicao_so_com_tipo_e_alcool(cliente):
    resposta = cliente.post("/predicao", json={"vinho": {"tipo": 1, "alcool": 13.5}})
    assert resposta.status_code == HTTPStatus.OK
    dados = resposta.get_json()
    assert dados["faixa"] in modelo.CLASSES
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
        assert dados[lado]["faixa"] in modelo.CLASSES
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


# ---------- Procurar vinhos (sem chamar a internet) ----------


class RespostaBuscaOff:
    """Imita a resposta do serviço de busca do Open Food Facts."""
    status_code = 200
    ok = True

    def raise_for_status(self):
        pass

    def json(self):
        return {"hits": [
            {"code": "111", "product_name": "Malbec Reserva 2021", "brands": ["xx:adega-sul"],
             "countries": ["en:argentina"], "categories": ["en:wines", "en:red-wines"],
             "nutriments": {"alcohol_100g": 13.5, "sugars_100g": 0.3}},
            {"code": "222", "product_name": "Vinho sem tipo", "categories": ["en:wines"], "nutriments": {}},
            {"code": "333", "product_name": "", "categories": ["en:wines"]},  # sem nome: ignorado
        ]}


@pytest.fixture
def sem_cache():
    busca_vinhos._CACHE_BUSCA.clear()
    yield
    busca_vinhos._CACHE_BUSCA.clear()


def test_busca_sem_chave_traz_open_food_facts_classificado(cliente, monkeypatch, sem_cache):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaBuscaOff())
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    resposta = cliente.get("/vinhos/busca?termo=malbec")
    assert resposta.status_code == HTTPStatus.OK
    dados = resposta.get_json()

    assert dados["total"] == 2 and dados["faixas"] == modelo.CLASSES
    malbec, sem_tipo = dados["vinhos"]
    assert malbec["produtor"] == "adega sul" and malbec["pais"] == "Argentina"
    assert malbec["safra"] == 2021 and malbec["tipo"] == 1
    assert malbec["acucar_residual"] == 3.0  # 0,3 g/100 mL -> 3 g/L
    assert malbec["faixa"] in modelo.CLASSES and "alcool" not in malbec["campos_estimados"]
    assert sem_tipo["faixa"] is None and "Tipo desconhecido" in sem_tipo["motivo"]
    assert malbec["motivo"] is None
    assert busca_vinhos.const.MSG_BUSCA_SEM_CHAVE in dados["avisos"]


def test_busca_junta_internet_e_open_food_facts_sem_repetir(cliente, monkeypatch, sem_cache):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaBuscaOff())
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    da_internet = [
        # mesmo vinho do Open Food Facts, escrito diferente: deve virar um só
        {"nome": "MALBEC Reserva 2021", "produtor": "Adega-Sul", "safra": 2021, "tipo": 1,
         "ph": 3.6, "fonte": "Internet (Gemini)"},
        {"nome": "Branco da Serra", "produtor": "Serra", "safra": 2022, "tipo": 0, "fonte": "Internet (Gemini)"},
    ]
    monkeypatch.setattr(busca_vinhos, "buscar_internet",
                        lambda *a: (da_internet, [{"titulo": "loja", "url": "https://loja"}]))
    dados = cliente.get("/vinhos/busca?termo=malbec").get_json()

    assert dados["total"] == 3
    malbec = dados["vinhos"][0]
    assert malbec["ph"] == 3.6 and malbec["codigo_barras"] == "111"  # campos das duas fontes
    assert dados["fontes"][0]["url"] == "https://loja"
    assert dados["avisos"] == []


def test_busca_internet_sem_fontes_e_descartada(cliente, monkeypatch, sem_cache):
    monkeypatch.setattr(busca_vinhos.requests, "get", lambda *a, **k: RespostaBuscaOff())
    monkeypatch.setenv("GEMINI_API_KEY", "chave-de-teste")
    monkeypatch.setattr(busca_vinhos, "buscar_internet", lambda *a: (None, []))
    dados = cliente.get("/vinhos/busca?termo=malbec").get_json()
    assert dados["total"] == 2
    assert busca_vinhos.const.MSG_BUSCA_SEM_FONTES in dados["avisos"]


def test_busca_usa_cache_na_segunda_vez(cliente, monkeypatch, sem_cache):
    chamadas = []

    def get_falso(*a, **k):
        chamadas.append(1)
        return RespostaBuscaOff()

    monkeypatch.setattr(busca_vinhos.requests, "get", get_falso)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cliente.get("/vinhos/busca?termo=Malbec")
    cliente.get("/vinhos/busca?termo=malbec")  # mesmo termo, outra caixa: usa o cache
    assert len(chamadas) == 1


def test_busca_exige_termo(cliente):
    assert cliente.get("/vinhos/busca?termo=a").status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert cliente.get("/vinhos/busca").status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_veredito_das_tres_faixas():
    assert modelo.montar_veredito("alta", 0.9)[0] == "vai_gostar"
    assert modelo.montar_veredito("media", 0.9)[0] == "talvez"
    veredito, mensagem = modelo.montar_veredito("baixa", 0.9)
    assert veredito == "nao_e_pra_voce" and "baixa qualidade" in mensagem
    assert modelo.montar_veredito("baixa", None)[0] == "sem_favoritos"


def test_link_de_compra_so_de_site_consultado_pela_busca():
    dominios = {"lojadovinho.com.br", "bodega.com.ar"}
    assert busca_vinhos.validar_url_compra("https://www.lojadovinho.com.br/malbec", dominios)
    assert busca_vinhos.validar_url_compra("https://loja.bodega.com.ar/x", dominios)
    assert busca_vinhos.validar_url_compra("https://site-inventado.com/malbec", dominios) is None
    assert busca_vinhos.validar_url_compra("http://lojadovinho.com.br/malbec", dominios) is None  # só https
    assert busca_vinhos.validar_url_compra("javascript:alert(1)", dominios) is None


def test_site_do_produtor_entre_as_paginas_consultadas():
    paginas = {"kaikenwines.com": "https://redir/1", "casalgarcia.com": "https://redir/2",
               "lojadevinhos.com.br": "https://redir/3"}
    assert busca_vinhos.site_do_produtor("Kaiken", paginas) == "https://redir/1"
    assert busca_vinhos.site_do_produtor("Casal Garcia", paginas) == "https://redir/2"
    assert busca_vinhos.site_do_produtor("Viña Montes", paginas) is None
    assert busca_vinhos.site_do_produtor("Vinhos", paginas) is None  # palavra genérica não conta
    assert busca_vinhos.site_do_produtor(None, paginas) is None


@pytest.mark.parametrize("nome, esperado", [
    ("Malbec Reserva", 1), ("Vino Rosso", 1), ("Cabernet Sauvignon", 1),
    ("Sauvignon Blanc", 0), ("Alvarinho 2023", 0), ("Pinot Grigio", 0),
    ("Rosé Vinho Verde", None), ("Prosecco Brut", None), ("Vinho Verde", 0), ("Vinho Verde Tinto", 1),
    ("Alcohol free red wine", None), ("Glühwein", None),
])
def test_tipo_deduzido_pelo_nome(nome, esperado):
    assert busca_vinhos.tipo_pelas_categorias(["en:wines"], nome) == esperado


@pytest.mark.parametrize("vinho, classifica", [
    ({"tipo": 1, "alcool": 13.5}, True),
    ({"tipo": None, "alcool": 13.5}, False),   # rosé/espumante
    ({"tipo": 1}, True),                       # sem álcool informado: classifica só pelo tipo
    ({"tipo": 1, "alcool": 0.5}, False),       # vinho sem álcool
    ({"tipo": 0, "alcool": 19.0}, False),      # fortificado
])
def test_so_classifica_vinho_parecido_com_o_dataset(vinho, classifica):
    assert (modelo.motivo_sem_classificacao(vinho) is None) == classifica

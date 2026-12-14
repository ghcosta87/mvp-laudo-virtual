"""Schemas (Pydantic) de entrada e saída das rotas."""
from typing import Optional

from flask_openapi3 import FileStorage
from pydantic import BaseModel, ConfigDict, Field

import constantes as const


class VinhoSchema(BaseModel):
    """Dados de um vinho. Só o tipo é obrigatório: o que faltar o modelo
    completa com a média de vinhos parecidos do dataset (KNNImputer)."""
    nome: Optional[str] = Field(None, max_length=120, examples=["Quinta do Exemplo Tinto"])
    tipo: int = Field(..., ge=0, le=1, description="1 = tinto, 0 = branco")
    alcool: Optional[float] = Field(None, ge=0, le=25, description="% vol.", examples=[13.0])
    acucar_residual: Optional[float] = Field(None, ge=0, le=100, description="g/L")
    acidez_fixa: Optional[float] = Field(None, ge=0, le=20, description="g/L ácido tartárico")
    acidez_volatil: Optional[float] = Field(None, ge=0, le=3, description="g/L ácido acético")
    acido_citrico: Optional[float] = Field(None, ge=0, le=3, description="g/L")
    cloretos: Optional[float] = Field(None, ge=0, le=1, description="g/L cloreto de sódio")
    so2_livre: Optional[float] = Field(None, ge=0, le=300, description="mg/L")
    so2_total: Optional[float] = Field(None, ge=0, le=500, description="mg/L")
    densidade: Optional[float] = Field(None, ge=0.98, le=1.05, description="g/cm³")
    ph: Optional[float] = Field(None, ge=2, le=5)
    sulfatos: Optional[float] = Field(None, ge=0, le=3, description="g/L sulfato de potássio")


class PredicaoSchema(BaseModel):
    """Vinho a avaliar + vinhos que o usuário marcou que gostou.
    Os favoritos ficam guardados só no navegador do usuário."""
    vinho: VinhoSchema
    favoritos: list[VinhoSchema] = Field(default_factory=list, max_length=const.MAX_FAVORITOS)

    model_config = ConfigDict(openapi_extra={"example": {
        "vinho": {"nome": "Tinto da casa", "tipo": 1, "alcool": 13.5},
        "favoritos": [{"nome": "Meu tinto preferido", "tipo": 1, "alcool": 13.0, "acucar_residual": 2.0}],
    }})


class ResultadoPredicaoSchema(BaseModel):
    faixa: str = Field(..., description='faixa de qualidade prevista: "baixa", "media" ou "alta"')
    confianca: Optional[float] = Field(None, description="probabilidade da classe prevista (0 a 1)")
    afinidade: Optional[float] = Field(None, description="semelhança com os favoritos (0 a 1)")
    veredito: str
    mensagem: str
    campos_estimados: list[str]


class ComparacaoSchema(BaseModel):
    """Vinho que o usuário já aprecia (referência) e vinho que ele quer experimentar."""
    apreciado: VinhoSchema
    experimentar: VinhoSchema

    model_config = ConfigDict(openapi_extra={"example": {
        "apreciado": {"nome": "Meu tinto preferido", "tipo": 1, "alcool": 13.5, "ph": 3.5},
        "experimentar": {"nome": "Branco novo", "tipo": 0, "alcool": 11.0, "acucar_residual": 4.0},
    }})


class AvaliacaoVinhoSchema(BaseModel):
    faixa: str = Field(..., description='faixa de qualidade prevista: "baixa", "media" ou "alta"')
    confianca: Optional[float] = Field(None, description="probabilidade da classe prevista (0 a 1)")
    campos_estimados: list[str]


class AtributoComparadoSchema(BaseModel):
    atributo: str
    apreciado: Optional[float] = None
    experimentar: Optional[float] = None


class ResultadoComparacaoSchema(BaseModel):
    apreciado: AvaliacaoVinhoSchema
    experimentar: AvaliacaoVinhoSchema
    afinidade: float = Field(..., description="semelhança entre os dois vinhos (0 a 1)")
    veredito: str
    mensagem: str
    atributos: list[AtributoComparadoSchema]


class FichaPedidoSchema(BaseModel):
    """Vinho digitado pelo usuário cuja ficha técnica deve ser pesquisada."""
    nome: str = Field(..., min_length=2, max_length=120, examples=["Esporão Reserva Branco 2022"])
    produtor: Optional[str] = Field(None, max_length=120)
    safra: Optional[int] = Field(None, ge=1900, le=2100)
    tipo: Optional[int] = Field(None, ge=0, le=1, description="1 = tinto, 0 = branco")
    alcool: Optional[float] = Field(None, ge=0, le=25)

    model_config = ConfigDict(openapi_extra={
        "example": {"nome": "Esporão Reserva Branco 2022", "produtor": "Herdade do Esporão", "tipo": 0},
    })


class CodigoPathSchema(BaseModel):
    codigo: str = Field(..., description="código de barras (EAN/UPC) lido da garrafa",
                        json_schema_extra={"example": "7804320559001"})


class RotuloFormSchema(BaseModel):
    imagem: FileStorage


class FonteSchema(BaseModel):
    titulo: str
    url: str


class VinhoEncontradoSchema(BaseModel):
    """Dados que conseguimos extrair do rótulo, da base pública ou da ficha técnica."""
    nome: Optional[str] = None
    produtor: Optional[str] = None
    pais: Optional[str] = None
    safra: Optional[int] = None
    tipo: Optional[int] = None
    alcool: Optional[float] = None
    acucar_residual: Optional[float] = None
    acidez_fixa: Optional[float] = None
    acidez_volatil: Optional[float] = None
    acido_citrico: Optional[float] = None
    cloretos: Optional[float] = None
    so2_livre: Optional[float] = None
    so2_total: Optional[float] = None
    densidade: Optional[float] = None
    ph: Optional[float] = None
    sulfatos: Optional[float] = None
    campos_ficha_tecnica: list[str] = Field(default_factory=list,
                                            description="campos preenchidos pela ficha técnica da internet")
    fontes: list[FonteSchema] = Field(default_factory=list, description="páginas usadas na busca")
    ficha_consultada: bool = Field(False, description="a ficha técnica foi pesquisada no Gemini")
    fonte: str
    simulado: bool = False
    aviso: Optional[str] = None


class BuscaQuerySchema(BaseModel):
    """Texto da busca: nome, uva, região, produtor... (ex.: "malbec mendoza")."""
    termo: str = Field(..., min_length=2, max_length=80, json_schema_extra={"example": "malbec"})
    limite: int = Field(const.LIMITE_BUSCA_PADRAO, ge=1, le=const.LIMITE_BUSCA_MAXIMO,
                        description="máximo de vinhos por fonte")


class VinhoBuscaSchema(BaseModel):
    """Vinho encontrado na busca, já classificado pelo modelo."""
    nome: str
    produtor: Optional[str] = None
    pais: Optional[str] = None
    safra: Optional[int] = None
    tipo: Optional[int] = Field(None, description="1 = tinto, 0 = branco, vazio = desconhecido")
    codigo_barras: Optional[str] = None
    alcool: Optional[float] = None
    acucar_residual: Optional[float] = None
    acidez_fixa: Optional[float] = None
    acidez_volatil: Optional[float] = None
    acido_citrico: Optional[float] = None
    cloretos: Optional[float] = None
    so2_livre: Optional[float] = None
    so2_total: Optional[float] = None
    densidade: Optional[float] = None
    ph: Optional[float] = None
    sulfatos: Optional[float] = None
    url_compra: Optional[str] = Field(None, description="página oficial ou loja do vinho, só de sites que a busca consultou")
    fonte: str = Field(..., description='"Open Food Facts" ou "Internet (Gemini)"')
    faixa: Optional[str] = Field(None, description="faixa prevista pelo modelo (vazio se o tipo for desconhecido)")
    confianca: Optional[float] = None
    campos_estimados: list[str] = Field(default_factory=list,
                                        description="atributos que o modelo estimou por falta de dado")
    motivo: Optional[str] = Field(None, description="por que o modelo não classificou (vazio se classificou)")


class ResultadoBuscaSchema(BaseModel):
    termo: str
    total: int
    faixas: list[str] = Field(..., description="faixas que o modelo usa, da pior para a melhor")
    vinhos: list[VinhoBuscaSchema]
    fontes: list[FonteSchema] = Field(default_factory=list, description="páginas usadas pela busca na internet")
    avisos: list[str] = Field(default_factory=list)


class InfoModeloSchema(BaseModel):
    algoritmo: str
    atributos: list[str]
    classes: list[str] = Field(..., description="nome de cada classe, na ordem do número previsto")
    metricas_teste: dict[str, float]


class ErroSchema(BaseModel):
    error: str

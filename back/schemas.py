"""Schemas (Pydantic) que validam a entrada das rotas: o que vier fora deles recebe erro 422."""
from typing import Optional

from pydantic import BaseModel, Field

import constantes as const


class VinhoSchema(BaseModel):
    """Dados de um vinho: os que as fichas técnicas costumam publicar. Só o tipo é obrigatório:
    o que faltar o modelo completa com a média de vinhos parecidos do dataset (KNNImputer)."""
    nome: Optional[str] = Field(None, max_length=120)
    tipo: int = Field(..., ge=0, le=1, description="1 = tinto, 0 = branco")
    alcool: Optional[float] = Field(None, ge=0, le=25, description="% vol.")
    acucar_residual: Optional[float] = Field(None, ge=0, le=100, description="g/L")
    acidez_fixa: Optional[float] = Field(None, ge=0, le=20, description="acidez total, g/L de ácido tartárico")
    ph: Optional[float] = Field(None, ge=2, le=5)


class PredicaoSchema(BaseModel):
    """Vinho a avaliar + vinhos que o usuário marcou que gostou.
    Os favoritos ficam guardados só no navegador do usuário."""
    vinho: VinhoSchema
    favoritos: list[VinhoSchema] = Field(default_factory=list, max_length=const.MAX_FAVORITOS)


class ComparacaoSchema(BaseModel):
    """Vinho que o usuário já aprecia (referência) e vinho que ele quer experimentar."""
    apreciado: VinhoSchema
    experimentar: VinhoSchema


class FichaPedidoSchema(BaseModel):
    """Vinho digitado pelo usuário cuja ficha técnica deve ser pesquisada."""
    nome: str = Field(..., min_length=2, max_length=120)
    produtor: Optional[str] = Field(None, max_length=120)
    safra: Optional[int] = Field(None, ge=1900, le=2100)
    tipo: Optional[int] = Field(None, ge=0, le=1, description="1 = tinto, 0 = branco")
    alcool: Optional[float] = Field(None, ge=0, le=25)


class BuscaQuerySchema(BaseModel):
    """Texto da busca: nome, uva, região, produtor... (ex.: "malbec mendoza")."""
    termo: str = Field(..., min_length=2, max_length=80)
    limite: int = Field(const.LIMITE_BUSCA_PADRAO, ge=1, le=const.LIMITE_BUSCA_MAXIMO,
                        description="máximo de vinhos por fonte")

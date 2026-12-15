"""Schemas (Pydantic) que validam a entrada das rotas: o que vier fora deles recebe erro 422."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

import constantes as const

# Valores aceitos em tipo e elaboração (os mesmos que o modelo conhece)
Tipo = Literal[const.TIPOS]
Elaboracao = Literal[const.ELABORACOES]


class VinhoSchema(BaseModel):
    """Características de um vinho: as que o rótulo e as fichas de venda costumam trazer. Só o tipo é obrigatório:
    os números que faltarem o modelo completa com a média de vinhos parecidos do dataset (KNNImputer)."""
    nome: Optional[str] = Field(None, max_length=120)
    tipo: Tipo = Field(..., description="tinto, branco, rose, espumante, sobremesa ou fortificado")
    pais: Optional[str] = Field(None, pattern=r"^([A-Za-z]{2}|outros)$", description="código do país (ex.: BR)")
    uva: Optional[str] = Field(None, max_length=60, description="uva principal (ex.: Malbec)")
    elaboracao: Optional[Elaboracao] = Field(None, description="varietal (uma uva) ou blend (corte)")
    alcool: Optional[float] = Field(None, ge=0, le=25, description="% vol.")
    corpo: Optional[int] = Field(None, ge=1, le=const.CORPO_MAXIMO, description="1 = muito leve ... 5 = muito encorpado")
    acidez: Optional[int] = Field(None, ge=1, le=const.ACIDEZ_MAXIMA, description="1 = baixa, 2 = média, 3 = alta")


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
    """Vinho digitado pelo usuário cuja ficha deve ser pesquisada na internet."""
    nome: str = Field(..., min_length=2, max_length=120)
    produtor: Optional[str] = Field(None, max_length=120)
    safra: Optional[int] = Field(None, ge=1900, le=2100)
    tipo: Optional[Tipo] = None
    pais: Optional[str] = Field(None, pattern=r"^([A-Za-z]{2}|outros)$")
    uva: Optional[str] = Field(None, max_length=60)
    alcool: Optional[float] = Field(None, ge=0, le=25)


class BuscaQuerySchema(BaseModel):
    """Texto da busca: nome, uva, região, produtor... (ex.: "malbec mendoza")."""
    termo: str = Field(..., min_length=2, max_length=80)
    limite: int = Field(const.LIMITE_BUSCA_PADRAO, ge=1, le=const.LIMITE_BUSCA_MAXIMO,
                        description="máximo de vinhos por fonte")

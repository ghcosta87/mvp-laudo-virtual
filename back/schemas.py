"""Schemas (Pydantic) que validam a entrada das rotas: o que vier fora deles recebe erro 422.

Todas as medidas da análise de laboratório são obrigatórias: o modelo foi treinado com as 12 juntas.
Os limites abaixo são os fisicamente possíveis para um vinho (um pouco mais largos que os do dataset);
valores dentro deles, mas fora da faixa do treino, são aceitos e recebem um aviso na resposta.
"""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

import constantes as const


class AmostraSchema(BaseModel):
    """Resultado da análise de laboratório de uma amostra de vinho."""
    tipo: Literal[tuple(const.TIPOS)] = Field(..., description="tinto ou branco")
    acidez_fixa: float = Field(..., ge=0, le=20, description="g/L de ácido tartárico")
    acidez_volatil: float = Field(..., ge=0, le=2, description="g/L de ácido acético")
    acido_citrico: float = Field(..., ge=0, le=2, description="g/L")
    acucar_residual: float = Field(..., ge=0, le=100, description="g/L")
    cloretos: float = Field(..., ge=0, le=1, description="g/L de cloreto de sódio")
    so2_livre: float = Field(..., ge=0, le=300, description="mg/L de dióxido de enxofre livre")
    so2_total: float = Field(..., ge=0, le=500, description="mg/L de dióxido de enxofre total")
    densidade: float = Field(..., ge=0.98, le=1.05, description="g/cm³")
    ph: float = Field(..., ge=2.5, le=4.5)
    sulfatos: float = Field(..., ge=0, le=2.5, description="g/L de sulfato de potássio")
    # De vinhos leves (~5%) até os fortificados, como o Porto (até 22%). Acima de 17% a resposta traz um aviso.
    alcool: float = Field(..., ge=5, le=22, description="% vol.")

    @model_validator(mode="after")
    def so2_livre_dentro_do_total(self):
        # O SO2 livre é uma parte do SO2 total: maior que o total indica erro de digitação
        if self.so2_livre > self.so2_total:
            raise ValueError("so2_livre maior que so2_total")
        return self


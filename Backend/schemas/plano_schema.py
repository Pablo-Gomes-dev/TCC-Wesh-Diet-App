from typing import List, Optional
from pydantic import BaseModel, Field


class ItemAlimento(BaseModel):
    codigo_taco: Optional[int] = Field(default=None, gt=0, strict=True)
    alimento: str
    quantidade: float = Field(gt=0, allow_inf_nan=False, strict=True)
    unidade: str
    observacao: Optional[str] = None


class Substituicao(BaseModel):
    indice_item_original: Optional[int] = Field(default=None, ge=0, strict=True)
    codigo_taco_substituto: Optional[int] = Field(default=None, gt=0, strict=True)
    alimento_original: str
    alimento_substituto: str
    quantidade_substituto: float = Field(gt=0, allow_inf_nan=False, strict=True)
    unidade_substituto: str
    justificativa: str
    equivalencia_nutricional: str


class Refeicao(BaseModel):
    nome: str
    horario_sugerido: Optional[str] = None
    itens: List[ItemAlimento]
    substituicoes: List[Substituicao]


class PlanoAlimentar(BaseModel):
    objetivo_nutricional: str
    refeicoes: List[Refeicao]
    observacoes: List[str]
    restricoes_consideradas: List[str]
    requer_revisao_profissional: bool


# A leitura de planos antigos continua permissiva; novas respostas da IA exigem identificação.
class ItemGerado(ItemAlimento):
    codigo_taco: int = Field(gt=0, strict=True)


class SubstituicaoGerada(Substituicao):
    indice_item_original: int = Field(ge=0, strict=True)
    codigo_taco_substituto: int = Field(gt=0, strict=True)


class RefeicaoGerada(Refeicao):
    itens: List[ItemGerado]
    substituicoes: List[SubstituicaoGerada]


class PlanoGerado(PlanoAlimentar):
    refeicoes: List[RefeicaoGerada]


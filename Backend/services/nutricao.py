"""Cálculos determinísticos por porção. Nenhum total recebido é reutilizado."""
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from psycopg.errors import UndefinedColumn, UndefinedTable

from scripts.importar_taco import COLUNAS

NUTRIENTES = tuple(nome for nome, _ in COLUNAS)
VERSAO = "taco-porcoes-1"
AVISO_CALCULO = "Não foi possível calcular os valores nutricionais. O plano permanece disponível para revisão e aprovação do nutricionista."


def plano_sem_calculo(plano):
    # O schema descarta todos os totais anteriores, inclusive os recebidos do cliente.
    conteudo = plano.model_dump()
    for refeicao in conteudo['refeicoes']:
        for sub in refeicao['substituicoes']:
            sub['equivalencia_nutricional'] = 'Equivalência nutricional não calculada. Requer revisão profissional.'
    conteudo['nutricao'] = {'status': 'erro', 'aviso': AVISO_CALCULO,
                            'valores': None, 'completo': False,
                            'versao_calculo': VERSAO}
    return conteudo


def carregar_catalogo(cur):
    campos = ','.join('c.' + n for n in NUTRIENTES)
    try:
        cur.execute(f"""SELECT i.id,a.codigo_taco,a.nome,a.categoria,a.unidade_referencia,
                           c.alimento_id,{campos}
                    FROM taco_importacoes i JOIN taco_alimentos a ON a.importacao_id=i.id
                    LEFT JOIN taco_composicao c ON c.alimento_id=a.id
                    WHERE i.status='aprovada' AND i.fonte='TACO'
                    ORDER BY i.id,a.codigo_taco""")
    except (UndefinedTable, UndefinedColumn) as erro:
        raise HTTPException(422, "Estrutura TACO incompleta. Aplique a migração TACO e importe os dados.") from erro
    catalogo = {}
    for r in cur.fetchall():
        if r[1] in catalogo:
            raise HTTPException(422, "Há mais de uma importação TACO aprovada. Revise o catálogo.")
        if not r[4] or r[4].strip().lower() != '100 g' or r[5] is None:
            raise HTTPException(422, "Catálogo TACO sem composição por 100 g. Revise a importação.")
        valores = dict(zip(NUTRIENTES, r[6:]))
        if any(v is not None and (not Decimal(str(v)).is_finite() or Decimal(str(v)) < 0)
               for v in valores.values()):
            raise HTTPException(422, "Catálogo TACO contém valores nutricionais inválidos.")
        catalogo[r[1]] = dict(importacao_id=r[0], nome=r[2], categoria=r[3], nutrientes=valores)
    if not catalogo:
        raise HTTPException(422, "Importe e aprove um catálogo TACO antes de calcular o plano.")
    return catalogo


def _resumo(valores):
    ausentes = [n for n, v in valores.items() if v is None]
    return {
        'valores': {n: float(v.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                    if v is not None else None for n, v in valores.items()},
        'nutrientes_indisponiveis': ausentes,
        'completo': not ausentes,
    }


def _somar(porcoes):
    # Se qualquer porção não informa um nutriente, não apresentar soma parcial como total.
    return {n: None if any(p[n] is None for p in porcoes)
            else sum((p[n] for p in porcoes), Decimal(0)) for n in NUTRIENTES}


def _porcao(catalogo, codigo, quantidade, unidade):
    if codigo is None or codigo not in catalogo:
        raise HTTPException(422, "Informe um código TACO válido da importação aprovada em cada alimento.")
    if unidade.strip().lower() not in {'g', 'grama', 'gramas'}:
        raise HTTPException(422, "Informe todas as porções em gramas (g); medidas caseiras não têm conversão cadastrada.")
    gramas = Decimal(str(quantidade))
    if not gramas.is_finite() or gramas <= 0:
        raise HTTPException(422, "A quantidade em gramas deve ser finita e maior que zero.")
    alimento = catalogo[codigo]
    valores = {n: Decimal(str(v)) * gramas / Decimal(100) if v is not None else None
               for n, v in alimento['nutrientes'].items()}
    return alimento, valores


def calcular_plano(plano, catalogo):
    conteudo = plano.model_dump()  # campos calculados enviados pelo cliente/IA são descartados pelo schema
    todas_porcoes = []
    importacoes = set()
    for refeicao in conteudo['refeicoes']:
        if not refeicao['itens']:
            raise HTTPException(422, "Cada refeição precisa conter ao menos um alimento.")
        porcoes = []
        for item in refeicao['itens']:
            alimento, valores = _porcao(catalogo, item['codigo_taco'], item['quantidade'], item['unidade'])
            item.update(alimento=alimento['nome'], unidade='g', nutricao=_resumo(valores))
            importacoes.add(alimento['importacao_id'])
            porcoes.append(valores)
        refeicao['nutricao'] = _resumo(_somar(porcoes))
        todas_porcoes.extend(porcoes)
        for sub in refeicao['substituicoes']:
            indice = sub['indice_item_original']
            if indice is None or indice >= len(porcoes):
                raise HTTPException(422, "Cada substituição deve indicar o índice do item original na refeição (iniciando em 0).")
            alimento, valores = _porcao(catalogo, sub['codigo_taco_substituto'],
                                       sub['quantidade_substituto'], sub['unidade_substituto'])
            importacoes.add(alimento['importacao_id'])
            diferenca = {n: valores[n] - porcoes[indice][n]
                         if valores[n] is not None and porcoes[indice][n] is not None else None
                         for n in NUTRIENTES}
            sub.update(alimento_original=refeicao['itens'][indice]['alimento'],
                       alimento_substituto=alimento['nome'], unidade_substituto='g',
                       nutricao=_resumo(valores), diferenca_nutricional=_resumo(diferenca),
                       equivalencia_nutricional='Compare os nutrientes e as diferenças calculadas em relação ao item original. A equivalência exige revisão profissional.')
    if not todas_porcoes:
        raise HTTPException(422, "O plano precisa conter alimentos para o cálculo.")
    conteudo['nutricao'] = {**_resumo(_somar(todas_porcoes)), 'status': 'calculado', 'versao_calculo': VERSAO,
                            'importacoes_taco': sorted(importacoes), 'referencia': '100 g',
                            'substituicoes_incluidas': False}
    return conteudo

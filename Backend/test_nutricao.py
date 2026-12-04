from copy import deepcopy
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from schemas.plano_schema import PlanoAlimentar, PlanoGerado
from services.nutricao import NUTRIENTES, calcular_plano, carregar_catalogo


def catalogo():
    def alimento(nome, energia, proteina):
        nutrientes = {n: Decimal('0') for n in NUTRIENTES}
        nutrientes.update(energia_kcal=Decimal(energia), proteina_g=Decimal(proteina),
                          carboidratos_g=Decimal('20'), calcio_mg=None)
        return dict(importacao_id=1, nome=nome, categoria='Teste', nutrientes=nutrientes)
    return {1: alimento('Arroz TACO', '100', '2'), 2: alimento('Feijão TACO', '80', '6')}


def dados():
    return dict(objetivo_nutricional='Teste', requer_revisao_profissional=True,
                observacoes=[], restricoes_consideradas=[], refeicoes=[dict(
                    nome='Almoço', itens=[dict(codigo_taco=1, alimento='Nome inventado',
                        quantidade=150, unidade='g')], substituicoes=[dict(
                        indice_item_original=0, codigo_taco_substituto=2,
                        alimento_original='Inventado', alimento_substituto='Inventado',
                        quantidade_substituto=100, unidade_substituto='g',
                        justificativa='Opção', equivalencia_nutricional='Inventado') for _ in range(2)])])


def test_porcoes_totais_substituicoes_e_ausencias():
    entrada = dados()
    entrada['refeicoes'].append(deepcopy(entrada['refeicoes'][0]))
    resultado = calcular_plano(PlanoGerado.model_validate(entrada), catalogo())
    refeicao = resultado['refeicoes'][0]
    assert refeicao['itens'][0]['alimento'] == 'Arroz TACO'
    assert refeicao['nutricao']['valores']['energia_kcal'] == 150
    assert refeicao['nutricao']['valores']['proteina_g'] == 3
    assert resultado['nutricao']['valores']['energia_kcal'] == 300
    assert resultado['nutricao']['valores']['carboidratos_g'] == 60
    assert resultado['nutricao']['valores']['calcio_mg'] is None
    assert not resultado['nutricao']['completo']
    assert 'calcio_mg' in resultado['nutricao']['nutrientes_indisponiveis']
    sub = refeicao['substituicoes'][0]
    assert sub['alimento_original'] == 'Arroz TACO'
    assert sub['nutricao']['valores']['energia_kcal'] == 80
    assert sub['diferenca_nutricional']['valores']['energia_kcal'] == -70
    assert sub['diferenca_nutricional']['valores']['proteina_g'] == 3
    assert sub['diferenca_nutricional']['valores']['calcio_mg'] is None
    assert sub['equivalencia_nutricional'] != 'Inventado'


def test_soma_antes_de_arredondar_e_nao_reutiliza_totais():
    entrada = dados()
    item = entrada['refeicoes'][0]['itens'][0]
    item.update(quantidade=0.004, nutricao={'valores': {'energia_kcal': 999}})
    entrada['refeicoes'][0]['itens'] = [deepcopy(item) for _ in range(3)]
    entrada['nutricao'] = {'valores': {'energia_kcal': 999}}
    resultado = calcular_plano(PlanoAlimentar.model_validate(entrada), catalogo())
    assert resultado['refeicoes'][0]['itens'][0]['nutricao']['valores']['energia_kcal'] == 0
    assert resultado['nutricao']['valores']['energia_kcal'] == 0.01


def test_todos_os_nutrientes_sao_proporcionais_e_zero_nao_e_ausencia():
    base = catalogo()
    base[1]['nutrientes'] = {n: Decimal('1.25') for n in NUTRIENTES}
    base[1]['nutrientes']['sodio_mg'] = Decimal(0)
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0]['quantidade'] = 40
    resultado = calcular_plano(PlanoAlimentar.model_validate(entrada), base)
    total = resultado['nutricao']
    assert total['completo']
    assert total['nutrientes_indisponiveis'] == []
    assert all(valor == (0 if n == 'sodio_mg' else 0.5) for n, valor in total['valores'].items())


def test_nutriente_parcial_nao_e_apresentado_como_total():
    entrada = dados()
    entrada['refeicoes'][0]['itens'].append(dict(codigo_taco=2, alimento='Feijão', quantidade=100, unidade='g'))
    base = catalogo()
    base[1]['nutrientes']['calcio_mg'] = Decimal('10')
    resultado = calcular_plano(PlanoAlimentar.model_validate(entrada), base)
    assert resultado['refeicoes'][0]['itens'][0]['nutricao']['valores']['calcio_mg'] == 15
    assert resultado['nutricao']['valores']['calcio_mg'] is None


@pytest.mark.parametrize('campo,valor', [('codigo_taco', None), ('codigo_taco', 999), ('unidade', 'colher')])
def test_rejeita_alimento_sem_identificacao_ou_conversao(campo, valor):
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0][campo] = valor
    with pytest.raises(HTTPException) as erro:
        calcular_plano(PlanoAlimentar.model_validate(entrada), catalogo())
    assert erro.value.status_code == 422


@pytest.mark.parametrize('valor', [0, -1, float('nan'), float('inf'), True])
def test_rejeita_quantidades_invalidas(valor):
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0]['quantidade'] = valor
    with pytest.raises(ValidationError):
        PlanoGerado.model_validate(entrada)


@pytest.mark.parametrize('campo,valor', [('indice_item_original', None), ('indice_item_original', 1),
                                      ('codigo_taco_substituto', 999), ('unidade_substituto', 'unidade')])
def test_rejeita_substituicao_incalculavel(campo, valor):
    entrada = dados()
    entrada['refeicoes'][0]['substituicoes'][0][campo] = valor
    with pytest.raises(HTTPException):
        calcular_plano(PlanoAlimentar.model_validate(entrada), catalogo())


def test_legado_pode_ser_lido_mas_nao_calculado_sem_identificacao():
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0].pop('codigo_taco')
    legado = PlanoAlimentar.model_validate(entrada)
    assert legado.refeicoes[0].itens[0].codigo_taco is None
    with pytest.raises(HTTPException):
        calcular_plano(legado, catalogo())
    with pytest.raises(ValidationError):
        PlanoGerado.model_validate(entrada)


def test_catalogo_exige_base_aprovada_unica_com_composicao():
    cur = MagicMock()
    cur.fetchall.return_value = []
    with pytest.raises(HTTPException):
        carregar_catalogo(cur)
    linha = (1, 1, 'Arroz', 'Cereais', '100 g', 10, *([Decimal('1')] * len(NUTRIENTES)))
    cur.fetchall.return_value = [linha]
    assert carregar_catalogo(cur)[1]['nutrientes']['energia_kcal'] == 1
    assert "i.status='aprovada'" in cur.execute.call_args.args[0]
    cur.fetchall.return_value = [linha, (2, *linha[1:])]
    with pytest.raises(HTTPException):
        carregar_catalogo(cur)
    cur.fetchall.return_value = [(*linha[:5], None, *linha[6:])]
    with pytest.raises(HTTPException):
        carregar_catalogo(cur)


@pytest.fixture
def rotas(monkeypatch):
    from routers import planos
    conexao = MagicMock()
    cur = conexao.__enter__.return_value.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(planos, 'get_db_connection', lambda: conexao)
    monkeypatch.setattr(planos, 'carregar_catalogo', lambda _: catalogo())
    monkeypatch.setattr(planos.auditoria, 'registrar', lambda *a: None)
    return planos, cur


def test_edicao_recalcula_e_sobrescreve_totais(rotas):
    planos, cur = rotas
    cur.fetchone.return_value = (4,)
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0]['quantidade'] = 200
    entrada['nutricao'] = {'valores': {'energia_kcal': 999}}
    resposta = planos.editar_plano(4, planos.EditarPlanoRequest(conteudo=entrada), {'id': 7})
    assert resposta['conteudo']['nutricao']['valores']['energia_kcal'] == 200
    assert '200.0' in cur.execute.call_args.args[1][0]


def test_aprovacao_recalcula_e_persiste(rotas):
    planos, cur = rotas
    cur.fetchone.return_value = (3, dados(), 'rascunho')
    resposta = planos.aprovar_plano(4, {'id': 7})
    assert resposta['conteudo']['nutricao']['valores']['energia_kcal'] == 150
    sql, params = cur.execute.call_args.args
    assert 'conteudo_json=%s::jsonb' in sql
    assert 'versao_calculo' in params[0]


def test_geracao_calcula_antes_de_salvar(rotas, monkeypatch):
    from datetime import datetime
    planos, cur = rotas
    monkeypatch.setattr(planos, '_contexto', lambda *a: dict(objetivo='', restricoes='', observacoes='', dados_iniciais={}, ultima_evolucao=None))
    monkeypatch.setattr(planos.consentimento, 'exigir_consentimento_ia', lambda *a: None)
    gerar = MagicMock(return_value=SimpleNamespace(dados=PlanoGerado.model_validate(dados()), modelo='teste'))
    monkeypatch.setattr(planos.openai_service, 'gerar_estruturado', gerar)
    cur.fetchone.return_value = (4, datetime.now(), datetime.now())
    resposta = planos.gerar_plano(planos.GerarPlanoRequest(paciente_id=3), {'id': 7})
    assert resposta['conteudo']['nutricao']['valores']['energia_kcal'] == 150
    assert gerar.call_args.kwargs['schema'] is PlanoGerado
    assert 'versao_calculo' in cur.execute.call_args.args[1][2]


def test_sem_catalogo_gera_e_salva_plano_com_aviso(rotas, monkeypatch):
    from datetime import datetime
    planos, cur = rotas
    monkeypatch.setattr(planos, '_contexto', lambda *a: dict(objetivo='', restricoes='', observacoes='', dados_iniciais={}, ultima_evolucao=None))
    monkeypatch.setattr(planos.consentimento, 'exigir_consentimento_ia', lambda *a: None)
    def sem_catalogo(cur):
        raise HTTPException(422, 'Catálogo ausente')
    monkeypatch.setattr(planos, 'carregar_catalogo', sem_catalogo)
    gerar = MagicMock(return_value=SimpleNamespace(dados=PlanoAlimentar.model_validate(dados()), modelo='teste'))
    monkeypatch.setattr(planos.openai_service, 'gerar_estruturado', gerar)
    cur.fetchone.return_value = (4, datetime.now(), datetime.now())
    resposta = planos.gerar_plano(planos.GerarPlanoRequest(paciente_id=3), {'id': 7})
    assert resposta['status'] == 'rascunho'
    assert resposta['conteudo']['nutricao']['status'] == 'erro'
    assert resposta['conteudo']['nutricao']['valores'] is None
    assert 'Não foi possível calcular' in resposta['conteudo']['nutricao']['aviso']
    assert gerar.call_args.kwargs['schema'] is PlanoAlimentar
    assert gerar.call_args.kwargs['dados']['catalogo_taco_aprovado'] == []
    assert 'INSERT INTO planos_alimentares' in cur.execute.call_args.args[0]


def test_aprovacao_de_legado_sem_codigo_grava_com_aviso(rotas):
    planos, cur = rotas
    entrada = dados()
    entrada['refeicoes'][0]['itens'][0].pop('codigo_taco')
    cur.fetchone.return_value = (3, entrada, 'rascunho')
    resposta = planos.aprovar_plano(4, {'id': 7})
    assert resposta['status'] == 'aprovado'
    assert resposta['conteudo']['nutricao']['status'] == 'erro'
    assert 'conteudo_json=%s::jsonb' in cur.execute.call_args.args[0]
    assert 'aviso' in cur.execute.call_args.args[1][0]


@pytest.mark.parametrize('falha', [HTTPException(422, 'TACO inválida'), ArithmeticError('Falha numérica')])
def test_edicao_com_falha_descarta_totais_anteriores_e_preserva_alimentos(rotas, monkeypatch, falha):
    planos, cur = rotas
    cur.fetchone.return_value = (4,)
    entrada = dados()
    entrada['nutricao'] = {'valores': {'energia_kcal': 999}}
    entrada['refeicoes'][0]['nutricao'] = {'valores': {'energia_kcal': 999}}
    entrada['refeicoes'][0]['itens'][0]['nutricao'] = {'valores': {'energia_kcal': 999}}
    entrada['refeicoes'][0]['substituicoes'][0]['nutricao'] = {'valores': {'energia_kcal': 999}}
    def falhar(*a):
        raise falha
    monkeypatch.setattr(planos, 'calcular_plano', falhar)
    resposta = planos.editar_plano(4, planos.EditarPlanoRequest(conteudo=entrada), {'id': 7})
    conteudo = resposta['conteudo']
    assert conteudo['nutricao']['status'] == 'erro'
    assert conteudo['nutricao']['valores'] is None
    refeicao = conteudo['refeicoes'][0]
    assert 'nutricao' not in refeicao
    assert 'nutricao' not in refeicao['itens'][0]
    assert 'nutricao' not in refeicao['substituicoes'][0]
    assert refeicao['itens'][0]['quantidade'] == 150
    assert refeicao['itens'][0]['alimento'] == 'Nome inventado'
    assert 'UPDATE planos_alimentares' in cur.execute.call_args.args[0]


def test_erro_sql_de_calculo_reverte_savepoint_e_permite_aprovacao(rotas, monkeypatch):
    from psycopg.errors import UndefinedTable
    planos, cur = rotas
    conn = planos.get_db_connection().__enter__.return_value
    cur.fetchone.return_value = (3, dados(), 'rascunho')
    def falhar(cur):
        raise UndefinedTable('Composição ausente')
    monkeypatch.setattr(planos, 'carregar_catalogo', falhar)
    resposta = planos.aprovar_plano(4, {'id': 7})
    assert resposta['status'] == 'aprovado'
    assert resposta['conteudo']['nutricao']['status'] == 'erro'
    assert conn.transaction.return_value.__exit__.call_args.args[0] is UndefinedTable
    assert 'conteudo_json=%s::jsonb' in cur.execute.call_args.args[0]


def test_falha_na_gravacao_continua_sendo_erro(rotas):
    planos, cur = rotas
    cur.execute.side_effect = RuntimeError('Falha de gravação')
    with pytest.raises(RuntimeError):
        planos.editar_plano(4, planos.EditarPlanoRequest(conteudo=dados()), {'id': 7})


def test_nova_tentativa_bem_sucedida_remove_aviso(rotas):
    planos, cur = rotas
    entrada = dados()
    entrada['nutricao'] = {'status': 'erro', 'aviso': 'Aviso anterior', 'valores': None}
    cur.fetchone.return_value = (4,)
    resposta = planos.editar_plano(4, planos.EditarPlanoRequest(conteudo=entrada), {'id': 7})
    assert resposta['conteudo']['nutricao']['status'] == 'calculado'
    assert 'aviso' not in resposta['conteudo']['nutricao']


def test_estrutura_taco_ausente_retorna_erro_claro():
    from psycopg.errors import UndefinedTable
    cur = MagicMock()
    cur.execute.side_effect = UndefinedTable('Tabela ausente')
    with pytest.raises(HTTPException) as erro:
        carregar_catalogo(cur)
    assert erro.value.status_code == 422
    assert 'migração' in erro.value.detail

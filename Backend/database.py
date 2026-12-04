# ==============================================================================
# MÓDULO DE CONEXÃO COM O BANCO DE DADOS POSTGRESQL - WISHDIET
# ==============================================================================
# Este módulo centraliza a criação e o gerenciamento seguro de conexões
# com o banco de dados PostgreSQL utilizando o driver psycopg 3.
# ==============================================================================


import os
from contextlib import contextmanager

import psycopg
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env durante o desenvolvimento local.
# No Render, serão utilizadas as variáveis configuradas no próprio serviço.
load_dotenv()


def obter_config_banco():
    senha = os.getenv("DB_PASSWORD")

    if senha is None or senha == "":
        raise RuntimeError(
            "CONFIGURAÇÃO INSEGURA: A variável de ambiente DB_PASSWORD "
            "não está configurada. Defina uma senha segura para o banco de dados."
        )

    config = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "dbname": os.getenv("DB_NAME", "Wish_Diet_app"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": senha,
        "connect_timeout": 5
    }

    # O Supabase exige conexão protegida por SSL.
    # Localmente, se DB_SSLMODE não estiver definido,
    # o comportamento original será preservado.
    sslmode = os.getenv("DB_SSLMODE")

    if sslmode:
        config["sslmode"] = sslmode

    return config


@contextmanager
def get_db_connection():
    config = obter_config_banco()
    conexao = psycopg.connect(**config)

    try:
        yield conexao
        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        conexao.close()

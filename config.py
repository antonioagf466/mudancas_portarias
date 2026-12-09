"""
config.py
Carrega as configurações do projeto a partir do arquivo .env.

O .env fica na mesma pasta deste arquivo e NÃO vai para o GitHub.
Use o .env.example como modelo.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Procura o .env ao lado do config.py, independente da pasta de onde o script é chamado
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _caminho(nome):
    """Lê uma variável obrigatória do .env e devolve como Path."""
    valor = os.getenv(nome)
    if not valor or not valor.strip():
        print(f"ERRO: a variável {nome} não foi definida no .env ({BASE_DIR / '.env'})")
        print("Copie o .env.example para .env e preencha os caminhos.")
        sys.exit(1)
    return Path(valor.strip())


def _inteiro(nome, padrao):
    """Lê uma variável numérica opcional do .env. Usa o padrão se não existir."""
    valor = os.getenv(nome)
    if not valor or not valor.strip():
        return padrao
    try:
        return int(valor)
    except ValueError:
        print(f"ERRO: a variável {nome} deve ser um número inteiro (valor atual: {valor!r})")
        sys.exit(1)


# === cortador_de_txt_doe.py ===
ARQUIVO_CSV_DA_VEZ = _caminho("ARQUIVO_CSV_DA_VEZ")
PASTA_TXT_ENVIAR = _caminho("PASTA_TXT_ENVIAR")
THRESHOLD = _inteiro("THRESHOLD", 1900)
TAMANHO_CORTE = _inteiro("TAMANHO_CORTE", 1800)

# === merge_respostas_doe.py ===
PASTA_TXT_RESPOSTA = _caminho("PASTA_TXT_RESPOSTA")
PASTA_JSON_SAIDA = _caminho("PASTA_JSON_SAIDA")
PASTA_LOGS = _caminho("PASTA_LOGS")

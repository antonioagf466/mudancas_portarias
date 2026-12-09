import os
import sys

from config import ARQUIVO_CSV_DA_VEZ as ARQUIVO_ENTRADA
from config import PASTA_TXT_ENVIAR as PASTA_SAIDA
from config import THRESHOLD, TAMANHO_CORTE


def limpar_pasta_saida(pasta):
    if not os.path.exists(pasta):
        return
    arquivos = [f for f in os.listdir(pasta) if os.path.isfile(os.path.join(pasta, f))]
    if not arquivos:
        print("[LIMPEZA] Pasta de saída já está vazia.")
        return
    print(f"[LIMPEZA] Deletando {len(arquivos)} arquivo(s) da pasta de saída...")
    for nome in arquivos:
        caminho = os.path.join(pasta, nome)
        try:
            os.remove(caminho)
            print(f"  [OK] Deletado: {nome}")
        except Exception as e:
            print(f"  [ERRO] Erro ao deletar {nome}: {e}")
    print("[LIMPEZA] Concluída.\n")


def encontrar_ponto_de_corte(texto, limite):
    if len(texto) <= limite:
        return len(texto)
    pos_quebra = texto.rfind("\n", 0, limite)
    if pos_quebra != -1:
        return pos_quebra + 1
    pos_espaco = texto.rfind(" ", 0, limite)
    if pos_espaco != -1:
        return pos_espaco + 1
    return limite


def dividir_e_salvar(caminho_arquivo, pasta_destino, tamanho_corte):
    try:
        with open(caminho_arquivo, "r", encoding="utf-8") as f:
            conteudo = f.read()
    except UnicodeDecodeError:
        with open(caminho_arquivo, "r", encoding="latin-1") as f:
            conteudo = f.read()
        print("[AVISO] Arquivo lido como latin-1 (não era UTF-8)")

    primeira_quebra = conteudo.find("\n")
    if primeira_quebra == -1:
        print("[AVISO] Arquivo contém apenas uma linha (nome de origem). Nada a dividir.")
        return

    nome_origem = conteudo[:primeira_quebra].strip()
    corpo = conteudo[primeira_quebra + 1:]
    nome_base_origem, ext_origem = os.path.splitext(nome_origem)

    # O nome dos .txt de saída usa o nome do CSV original (e não "csv_da_vez")
    extensao_txt = ".txt"

    print(f"Arquivo de origem indicado na 1ª linha: '{nome_origem}'")
    print(f"Tamanho total do corpo: {len(corpo)} caracteres")

    if len(conteudo) <= THRESHOLD:
        nome_saida_unico = f"{nome_base_origem}{extensao_txt}"
        caminho_saida = os.path.join(pasta_destino, nome_saida_unico)
        with open(caminho_saida, "w", encoding="utf-8") as f:
            f.write(conteudo)
        print(f"[COPIADO] '{nome_saida_unico}' — {len(conteudo)} chars (dentro do limite, sem divisão)")
        return

    partes = []
    restante = corpo
    while restante:
        ponto = encontrar_ponto_de_corte(restante, tamanho_corte)
        partes.append(restante[:ponto])
        restante = restante[ponto:]

    for idx, parte in enumerate(partes, start=1):
        novo_nome_origem = f"{nome_base_origem}_parte{idx}{ext_origem}"
        nome_parte_txt = f"{nome_base_origem}_parte{idx}{extensao_txt}"
        caminho_saida = os.path.join(pasta_destino, nome_parte_txt)

        with open(caminho_saida, "w", encoding="utf-8") as f:
            f.write(novo_nome_origem + "\n")
            f.write(parte)

        print(f"[CRIADO] '{nome_parte_txt}' — 1ª linha: '{novo_nome_origem}' — {len(parte)} chars de corpo")

    print(f"→ Dividido em {len(partes)} partes.")


def main():
    if not os.path.isfile(ARQUIVO_ENTRADA):
        print(f"ERRO: Arquivo não encontrado: {ARQUIVO_ENTRADA}")
        return

    os.makedirs(PASTA_SAIDA, exist_ok=True)

    limpar_pasta_saida(PASTA_SAIDA)

    print(f"Processando: {ARQUIVO_ENTRADA}")
    print(f"Saída em: {PASTA_SAIDA}")
    print("=" * 50)

    dividir_e_salvar(ARQUIVO_ENTRADA, PASTA_SAIDA, TAMANHO_CORTE)

    print("=" * 50)
    print("CONCLUÍDO!")


if __name__ == "__main__":
    main()
    sys.exit(0)

import sys
import json
import shutil
from datetime import datetime

from config import PASTA_TXT_RESPOSTA as PASTA_ENTRADA
from config import PASTA_JSON_SAIDA as PASTA_SAIDA
from config import PASTA_LOGS


def main():

    print("=" * 60)
    print("   MERGE DE RESPOSTAS — DIÁRIO OFICIAL")
    print("=" * 60)
    print()

    # -----------------------------------------------------------------
    # 1. Verificar se a pasta de entrada existe
    # -----------------------------------------------------------------
    if not PASTA_ENTRADA.exists():
        print(f"❌ A pasta de entrada não existe: {PASTA_ENTRADA}")
        print("   Verifique PASTA_TXT_RESPOSTA no .env e tente novamente.")
        return

    # -----------------------------------------------------------------
    # 2. Criar as pastas de saída e logs caso ainda não existam
    # -----------------------------------------------------------------
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    print(f"📂 Pasta de entrada : {PASTA_ENTRADA}")
    print(f"📂 Pasta de saída   : {PASTA_SAIDA}")
    print(f"📂 Pasta de logs    : {PASTA_LOGS}")
    print()

    # -----------------------------------------------------------------
    # 3. Listar todos os arquivos .txt na pasta de entrada
    # -----------------------------------------------------------------
    arquivos_txt = sorted(PASTA_ENTRADA.glob("*.txt"))

    if not arquivos_txt:
        print("⚠️  Nenhum arquivo .txt encontrado na pasta de entrada.")
        print("   Nada a processar.")
        return

    print(f"📄 {len(arquivos_txt)} arquivo(s) .txt encontrado(s).")
    print()

    # -----------------------------------------------------------------
    # 4. Processar cada arquivo .txt
    # -----------------------------------------------------------------

    # Lista principal que vai acumular todos os registros JSON válidos
    registros_consolidados = []

    # Listas para controle
    arquivos_processados = []      # .txt que tinham JSON válido
    arquivos_nao_relevantes = []   # .txt que tinham "NÃO RELEVANTE"
    arquivos_com_erro = []         # .txt que deram erro no parse

    for arquivo in arquivos_txt:
        print(f"  🔍 Processando: {arquivo.name} ... ", end="")

        try:
            # utf-8-sig ignora o BOM que pode vir no início do arquivo
            conteudo = arquivo.read_text(encoding="utf-8-sig").strip()

            # Caso 1: arquivo vazio
            if not conteudo:
                print("vazio → será movido para logs.")
                arquivos_nao_relevantes.append(arquivo)
                continue

            # Caso 2: resposta "NÃO RELEVANTE"
            if conteudo == "NÃO RELEVANTE":
                print("NÃO RELEVANTE → será movido para logs.")
                arquivos_nao_relevantes.append(arquivo)
                continue

            # Caso 3: tentar parsear como JSON
            dados = json.loads(conteudo)

            # Validar se é uma lista (o agente deve sempre retornar uma lista)
            if isinstance(dados, list):
                if len(dados) == 0:
                    # Lista JSON vazia — tratar como não relevante
                    print("JSON vazio [] → será movido para logs.")
                    arquivos_nao_relevantes.append(arquivo)
                    continue

                registros_consolidados.extend(dados)
                print(f"OK → {len(dados)} registro(s) extraído(s).")
                arquivos_processados.append(arquivo)

            elif isinstance(dados, dict):
                # Se por acaso vier um objeto único ao invés de lista
                registros_consolidados.append(dados)
                print("OK → 1 registro extraído (objeto único).")
                arquivos_processados.append(arquivo)

            else:
                print(f"formato inesperado ({type(dados).__name__}) → ignorando.")
                arquivos_com_erro.append(arquivo)

        except json.JSONDecodeError as e:
            print(f"ERRO no parse JSON → {e}")
            arquivos_com_erro.append(arquivo)

        except Exception as e:
            print(f"ERRO inesperado → {e}")
            arquivos_com_erro.append(arquivo)

    print()

    # -----------------------------------------------------------------
    # 5. Gravar o JSON consolidado (se houver registros)
    # -----------------------------------------------------------------
    if registros_consolidados:
        # Gerar nome do arquivo com timestamp
        agora = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        nome_saida = f"resultado_{agora}.json"
        caminho_saida = PASTA_SAIDA / nome_saida

        try:
            with open(caminho_saida, "w", encoding="utf-8") as f:
                json.dump(registros_consolidados, f, ensure_ascii=False, indent=2)

            print("✅ JSON consolidado salvo com sucesso!")
            print(f"   📁 Arquivo : {caminho_saida}")
            print(f"   📊 Total   : {len(registros_consolidados)} registro(s).")
            print()

        except Exception as e:
            print(f"❌ Erro ao gravar o JSON consolidado: {e}")
            print("   Os arquivos .txt NÃO serão movidos para evitar perda de dados.")
            return
    else:
        print("ℹ️  Nenhum registro relevante encontrado em nenhum arquivo.")
        print("   Nenhum JSON consolidado foi gerado.")
        print()

    # -----------------------------------------------------------------
    # 6. Mover TODOS os arquivos .txt para a pasta de logs
    # -----------------------------------------------------------------
    # Junta todas as listas: processados + não relevantes + com erro
    todos_arquivos = arquivos_processados + arquivos_nao_relevantes + arquivos_com_erro

    if todos_arquivos:
        print(f"📦 Movendo {len(todos_arquivos)} arquivo(s) .txt para a pasta de logs...")

        for arquivo in todos_arquivos:
            try:
                destino = PASTA_LOGS / arquivo.name

                # Se já existir um arquivo com o mesmo nome na pasta de logs,
                # adiciona um sufixo com timestamp para evitar sobrescrita
                if destino.exists():
                    sufixo = datetime.now().strftime("%Y%m%d%H%M%S%f")
                    destino = PASTA_LOGS / f"{arquivo.stem}_{sufixo}{arquivo.suffix}"

                shutil.move(str(arquivo), str(destino))
                print(f"   ✔ Movido: {arquivo.name} → {destino.name}")
            except Exception as e:
                print(f"   ✖ Erro ao mover {arquivo.name}: {e}")

        print()

    # -----------------------------------------------------------------
    # 7. Resumo final
    # -----------------------------------------------------------------
    print("=" * 60)
    print("   RESUMO")
    print("=" * 60)
    print(f"   📄 Arquivos lidos          : {len(arquivos_txt)}")
    print(f"   ✅ Com dados válidos       : {len(arquivos_processados)}")
    print(f"   ➖ Não relevantes/vazios   : {len(arquivos_nao_relevantes)}")
    print(f"   ❌ Com erro                : {len(arquivos_com_erro)}")
    print(f"   📊 Registros consolidados  : {len(registros_consolidados)}")
    print(f"   📦 Movidos para logs       : {PASTA_LOGS}")
    print("=" * 60)


# ============================================================================
# PONTO DE ENTRADA — executa o script
# ============================================================================
if __name__ == "__main__":
    main()
    sys.exit(0)

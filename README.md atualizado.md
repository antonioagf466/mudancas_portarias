<a id="topo"></a>

# 👥 Gestores e Fiscais de Contratos no DOE com IA — AGERGS

[⬅ Voltar ao portfólio](https://github.com/antonioagf466/github_dados)

> Pipeline que lê as publicações do **Diário Oficial do Estado do RS (DOE)**, usa um
> **agente de IA no Copilot Studio** para identificar **portarias que nomeiam ou trocam
> gestores e fiscais de contratos**, consolida as respostas em **JSON** com Python e
> **atualiza automaticamente os gestores e fiscais de cada contrato** no
> [aplicativo de Contratos](https://github.com/antonioagf466/github_dados/blob/main/Contratos/readme_contratos.md).
> Roda **automaticamente todos os dias às 9h**.

> [!IMPORTANT]
> **Todos os dados utilizados neste projeto são públicos, e seu uso neste portfólio foi autorizado pela AGERGS.**
> Nenhuma informação sigilosa ou pessoal é exibida.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Power Automate](https://img.shields.io/badge/Power%20Automate%20Desktop-0066FF?logo=powerautomate&logoColor=white)
![Copilot Studio](https://img.shields.io/badge/Copilot%20Studio-agente%20de%20IA-7B3FE4)
![Execução](https://img.shields.io/badge/execução-diária%209h-informational)
![Status](https://img.shields.io/badge/status-em%20produção-success)

---

## 📌 Sumário

- [Contexto e problema](#-contexto-e-problema)
- [Solução](#-solução)
- [Arquitetura do pipeline](#-arquitetura-do-pipeline)
- [Orquestração e agendamento](#-orquestração-e-agendamento)
- [Fluxo do Power Automate Desktop](#-fluxo-do-power-automate-desktop)
- [Agente no Copilot Studio](#-agente-no-copilot-studio)
- [Scripts Python](#-scripts-python)
- [Integração com o aplicativo de Contratos](#-integração-com-o-aplicativo-de-contratos)
- [Exemplo de saída](#-exemplo-de-saída)
- [Estrutura do repositório](#-estrutura-do-repositório)
- [Configuração com .env](#-configuração-com-env)
- [Como executar](#-como-executar)
- [Desafios e decisões técnicas](#-desafios-e-decisões-técnicas)
- [Aprendizados](#-aprendizados)

---

## 🎯 Contexto e problema

Todo contrato da AGERGS tem **gestores** e **fiscais** designados por **portaria**, e essas
portarias são publicadas no Diário Oficial do Estado. Quando alguém é nomeado ou substituído,
a informação só existe no texto da publicação.

Acompanhar isso manualmente significava:

- ler as publicações do dia procurando portarias sobre contratos;
- encontrar, no meio do texto, **todos** os nomes de gestores e fiscais (titulares, suplentes, substitutos etc.);
- descobrir a qual contrato cada nome pertence e se é uma **nomeação** ou uma **alteração**;
- atualizar à mão esses nomes no controle de contratos.

Uma mesma portaria pode citar vários contratos e vários nomes em listas, o que torna a leitura
lenta e fácil de errar.

---

## 💡 Solução

O pipeline roda **uma vez por dia, às 9h**, e faz tudo sem intervenção humana:

1. Pega o CSV mais recente gerado pelo extrator de publicações do DOE.
2. Divide o conteúdo em partes que cabem no limite de caracteres enviado ao agente.
3. Envia cada parte para o agente **Processador de Portarias** no Copilot Studio, que devolve
   um JSON com `contrato`, `gestor`, `fiscal` e `tipo`, ou a flag `NÃO RELEVANTE`.
4. Junta todas as respostas em **um único JSON** e arquiva os arquivos intermediários em uma pasta de logs.
5. O JSON fica na pasta lida pelo [aplicativo de Contratos](https://github.com/antonioagf466/github_dados/blob/main/Contratos/readme_contratos.md),
   que **atualiza sozinho os gestores e fiscais de cada contrato**.

Resultado: as trocas de gestores e fiscais publicadas no Diário Oficial aparecem no aplicativo
de Contratos sem ninguém precisar ler o DOE nem digitar nomes.

---

## 🧭 Arquitetura do pipeline

```mermaid
flowchart TD
    A["⏰ Fluxo de nuvem<br/>todo dia às 9h"] --> B{"PAD<br/>modo unattended"}
    B -- "falhou (VM em uso)" --> C["PAD<br/>modo attended"]
    B -- sucesso --> D
    C --> D["CSV mais recente<br/>do extrator do DOE"]
    D --> E["csv_da_vez.txt<br/>1ª linha = nome do CSV"]
    E --> F["🐍 cortador_de_txt_doe.py"]
    F --> G["Partes .txt<br/>até 1800 caracteres"]
    G --> H["🤖 Agente Processador de Portarias<br/>Copilot Studio"]
    H --> I["resposta_ai_*.txt<br/>JSON ou NÃO RELEVANTE"]
    I --> J["🐍 merge_respostas_doe.py"]
    J --> K["resultado_*.json<br/>pasta_dos_json"]
    J --> L["logs/<br/>.txt processados"]
    K --> M["📑 Aplicativo de Contratos<br/>gestores e fiscais atualizados"]
```

---

## ⏰ Orquestração e agendamento

Um **fluxo de nuvem** do Power Automate dispara o fluxo do Power Automate Desktop (PAD) na VM:

| Ação | O que faz |
|---|---|
| **Recurrence** | Dispara todo dia às 9h |
| **Run a flow built with Power Automate for desktop** (unattended) | Primeira tentativa, sem ninguém logado na VM |
| **Run a flow built with Power Automate for desktop** (attended) | Só roda se a anterior **falhar** (*Configure run after → has failed*) |

```text
Recurrence (9h) ──► PAD unattended ──falhou──► PAD attended
```

**Por que duas tentativas?** O modo unattended falha quando há alguém usando a VM no horário.
Nesse caso, o modo attended aproveita a sessão aberta, e o dia não fica sem processamento.

---

## 🔄 Fluxo do Power Automate Desktop

![Fluxo do PAD — parte 1](imagens/imagem_fluxo1.png)
![Fluxo do PAD — parte 2](imagens/imagem_fluxo2.png)

| Etapa | Ações | O que acontece |
|---|---|---|
| 1. Variáveis | 1 a 7 | Define o Python, a pasta do projeto, os dois scripts e as pastas de trabalho |
| 2. Seleção do CSV | 8 | Lista os `.csv` do extrator ordenados pelo nome em ordem decrescente. Como o nome tem data e hora (`Automacao_Doe_AAAA_MM_DD_hh_mm_ss.csv`), o `Files[0]` é o mais recente |
| 3. Preparação | 9 e 10 | Grava o `csv_da_vez.txt` com o **nome do CSV na 1ª linha** e o conteúdo logo abaixo |
| 4. Corte | 11 | Roda o `cortador_de_txt_doe.py` pelo PowerShell |
| 5. Agente | 12 a 20 | Para cada parte `.txt`: lê o texto, chama o agente com **Execute Agent and wait** e grava o `lastResponse` em `resposta_ai_<data_hora>.txt` |
| 6. Consolidação | 21 | Roda o `merge_respostas_doe.py` pelo PowerShell, que grava o JSON na pasta lida pelo aplicativo de Contratos |

Os scripts são chamados assim, para que os emojis e acentos dos `print` não quebrem o console:

```powershell
$env:PYTHONIOENCODING = "utf-8"
Set-Location "C:\caminho\do\projeto"
& "C:\caminho\do\python.exe" "C:\caminho\do\projeto\merge_respostas_doe.py"
```

---

## 🤖 Agente no Copilot Studio

![Agente Processador de Portarias](imagens/imagem_bot.png)

O agente **Processador de Portarias** recebe o texto de cada parte e devolve **apenas** um array JSON
ou a flag `NÃO RELEVANTE`. As instruções completas estão em
[`agente/instrucoes_processador_portarias.md`](agente/instrucoes_processador_portarias.md).

| Decisão no prompt | Por quê |
|---|---|
| **Verificação inicial** de linhas de dados | CSV sem publicações vira `NÃO RELEVANTE` na hora, sem análise |
| **Filtro 1:** assunto contém "Portaria" | Descarta extratos, editais e outros atos |
| **Filtro 2:** palavras-chave (gestor, fiscal, designar, substituir, suplente...) | Mantém só portarias sobre gestão e fiscalização de contratos |
| **Regra de completude** + **checklist final** | O erro mais comum era o modelo parar no primeiro nome. Agora ele é obrigado a extrair todos |
| Vários nomes em **uma string separada por ", "** | Mantém um objeto por contrato, simples de tratar depois |
| Um objeto por **contrato** | Portarias que citam vários contratos geram vários registros |
| `tipo`: `nomeacao` ou `alteracao` | Diferencia a primeira designação de uma troca |
| **Nunca retornar `[]`** | Só existem duas respostas possíveis, o que simplifica o merge |
| **Nunca inventar dados** e manter a grafia exata | Os nomes precisam bater com o texto oficial |

---

## 🐍 Scripts Python

### `cortador_de_txt_doe.py`

Prepara o texto para o agente:

- **Limpa** a pasta `txt_enviar`, para não reenviar partes de execuções anteriores.
- Se o arquivo inteiro tiver até `THRESHOLD` (1900) caracteres, só copia com o nome do CSV original.
- Se passar disso, divide o corpo em partes de até `TAMANHO_CORTE` (1800) caracteres, cortando
  **de preferência numa quebra de linha**, depois num espaço, e só em último caso no meio do texto.
- Cada parte recebe na 1ª linha o nome de origem com sufixo (`..._parte2.csv`), mantendo o formato
  que o agente espera e permitindo rastrear de onde veio cada resposta.
- Tenta ler em UTF-8 e, se falhar, em latin-1.

### `merge_respostas_doe.py`

Consolida as respostas do agente:

- Lê todos os `resposta_ai_*.txt` com `utf-8-sig`, que ignora o BOM no início do arquivo.
- Classifica cada arquivo em **válido** (JSON), **não relevante** (`NÃO RELEVANTE`, vazio ou `[]`) ou **com erro** (JSON inválido).
- Aceita lista ou objeto único, por segurança.
- Grava tudo em `resultado_AAAA_MM_DD_HH_MM_SS.json`, na pasta lida pelo aplicativo de Contratos.
- **Só move os `.txt` para `logs/` depois que o JSON foi gravado.** Se a gravação falhar, nada é movido, e nenhuma resposta se perde.
- Se já existir um arquivo com o mesmo nome em `logs/`, acrescenta um sufixo com data e hora em vez de sobrescrever.
- Mostra um resumo no final (lidos, válidos, não relevantes, com erro e registros consolidados).

### `config.py`

Lê o `.env` e entrega os caminhos e limites para os dois scripts. Se faltar alguma variável,
mostra qual é e encerra, em vez de falhar no meio do processamento.

---

## 🔗 Integração com o aplicativo de Contratos

O pipeline não termina no JSON. A `pasta_dos_json`, onde o `merge_respostas_doe.py` grava o
`resultado_*.json`, é a fonte lida pelo
[aplicativo de Contratos](https://github.com/antonioagf466/github_dados/blob/main/Contratos/readme_contratos.md),
outro projeto deste portfólio.

```mermaid
flowchart LR
    A["📰 Portaria publicada<br/>no DOE"] --> B["🤖 Pipeline diário<br/>9h"]
    B --> C["resultado_*.json<br/>pasta_dos_json"]
    C --> D["📑 Aplicativo de Contratos"]
    D --> E["Gestores e fiscais<br/>atualizados por contrato"]
```

Quando o aplicativo é atualizado, ele lê os JSONs dessa pasta e **atualiza automaticamente os
gestores e fiscais de cada contrato**, usando o campo `contrato` para encontrar o registro certo.

Com isso, a automação fecha o ciclo: da publicação da portaria no Diário Oficial até o dado
atualizado no aplicativo, **sem nenhuma etapa manual**.

---

## 📄 Exemplo de saída

![JSON consolidado no VS Code](imagens/imagem_json.png)

Estrutura do `resultado_*.json` (nomes fictícios):

```json
[
  {
    "contrato": "055/2024",
    "gestor": "Fulana Silva, Fulano Alves",
    "fiscal": "Beltrano Santos, Beltrano Souza",
    "tipo": "nomeacao"
  },
  {
    "contrato": "112/2023",
    "gestor": null,
    "fiscal": "Fulana Silva, Beltrano Lima",
    "tipo": "alteracao"
  }
]
```

---

## 📁 Estrutura do repositório

```text
doe-portarias-gestores-fiscais-ia/
├── agente/
│   └── instrucoes_processador_portarias.md   # Prompt do agente no Copilot Studio
├── imagens/                                  # Prints usados neste README
├── .env.example                              # Modelo do .env (sem caminhos reais)
├── .gitignore
├── config.py                                 # Carrega o .env
├── cortador_de_txt_doe.py                    # Divide o texto para o agente
├── merge_respostas_doe.py                    # Junta as respostas em um JSON
├── requirements.txt
└── README.md
```

---

## 🔐 Configuração com .env

Os caminhos reais da máquina ficam **fora do código**, no arquivo `.env`, que está no `.gitignore`.
O repositório só traz o `.env.example`:

| Variável | Usada por | Descrição |
|---|---|---|
| `ARQUIVO_CSV_DA_VEZ` | cortador | `csv_da_vez.txt` gerado pelo PAD |
| `PASTA_TXT_ENVIAR` | cortador | Partes que serão enviadas ao agente (limpa a cada execução) |
| `PASTA_TXT_RESPOSTA` | merge | Respostas do agente gravadas pelo PAD |
| `PASTA_JSON_SAIDA` | merge | Onde o `resultado_*.json` é salvo. É a pasta lida pelo aplicativo de Contratos |
| `PASTA_LOGS` | merge | Para onde os `.txt` processados são movidos |
| `THRESHOLD` | cortador | Opcional. Tamanho máximo sem dividir (padrão 1900) |
| `TAMANHO_CORTE` | cortador | Opcional. Tamanho de cada parte (padrão 1800) |

> Escreva os caminhos **sem aspas**. Espaços no caminho funcionam normalmente.

O `config.py` procura o `.env` **na mesma pasta dele**, então os scripts funcionam mesmo se
forem chamados de outra pasta.

---

## 🚀 Como executar

**Pré-requisitos:** Python 3.10+, Power Automate Desktop, um agente no Copilot Studio e uma
licença do Power Automate que permita rodar fluxos de desktop a partir da nuvem.

1. **Clone o repositório** na pasta de trabalho da VM:
   ```bash
   git clone https://github.com/antonioagf466/doe-portarias-gestores-fiscais-ia.git
   ```
2. **Instale a dependência:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Crie o `.env`** copiando o modelo e preenchendo os caminhos. Aponte `PASTA_JSON_SAIDA`
   para a pasta que o aplicativo de Contratos lê:
   ```powershell
   copy .env.example .env
   ```
4. **Crie o agente** no Copilot Studio e cole o conteúdo de
   [`agente/instrucoes_processador_portarias.md`](agente/instrucoes_processador_portarias.md) nas instruções.
5. **Monte o fluxo no PAD** seguindo a [tabela de etapas](#-fluxo-do-power-automate-desktop),
   apontando `codigo1` para `cortador_de_txt_doe.py` e `Codigo2` para `merge_respostas_doe.py`.
6. **Crie o fluxo de nuvem** com *Recurrence* às 9h, a ação de rodar o fluxo do PAD em modo
   unattended e uma segunda ação em modo attended com *Configure run after → has failed*.

Para testar os scripts sem o PAD, coloque um `csv_da_vez.txt` no caminho do `.env` e rode:

```bash
python cortador_de_txt_doe.py
python merge_respostas_doe.py
```

---

## 🧩 Desafios e decisões técnicas

| # | Desafio | Decisão |
|---|---|---|
| 1 | O texto enviado ao agente tem limite de caracteres | Cortador que divide o CSV em partes, cortando de preferência em quebras de linha |
| 2 | Perder a origem de cada parte | O nome do CSV vai na 1ª linha de cada parte, com sufixo `_parteN` |
| 3 | O modelo parava no primeiro gestor ou fiscal | Regra de completude, regras explícitas de listas e checklist final no prompt |
| 4 | Respostas da IA em formatos variados | Só duas saídas possíveis (JSON ou `NÃO RELEVANTE`) e um merge que trata vazio, `[]`, objeto único e JSON inválido |
| 5 | Acentos, emojis e BOM quebrando a leitura | `PYTHONIOENCODING=utf-8` no PowerShell, `utf-8-sig` no merge e fallback para latin-1 no cortador |
| 6 | Risco de perder respostas | Os `.txt` só vão para `logs/` depois que o JSON foi gravado, sem sobrescrever arquivos |
| 7 | Execução perdida quando alguém usa a VM | Segunda tentativa do PAD em modo attended |
| 8 | Levar o resultado da IA até quem usa o dado | O JSON é gravado direto na pasta que o aplicativo de Contratos já lê, sem etapa manual entre os dois |
| 9 | Caminhos internos expostos no código | `.env` fora do Git, `.env.example` como modelo e `config.py` validando as variáveis |

---

## 📚 Aprendizados

**Aprendizados**

- **Prompt também é especificação:** regras de saída rígidas facilitaram muito o código que vem depois.
- **Planejar a falha:** o fallback attended e o merge que não move arquivos em caso de erro evitam perder dados.
- **Separar configuração do código** deixou o projeto pronto para outro ambiente e para ser publicado.

---

## 👤 Autor

**Antonio Augusto Geraldes Filho**
Estudante de Análise e Desenvolvimento de Sistemas (Senac-RS) · Estagiário de Dados/TI na AGERGS

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/antonio-augusto-geraldes-filho-b59bb234b/)
[![GitHub](https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white)](https://github.com/antonioagf466)

---

> **Todos os dados utilizados neste projeto são públicos, e seu uso neste portfólio foi autorizado pela AGERGS.**

[⬆ Voltar ao topo](#topo) · [⬅ Voltar ao portfólio](https://github.com/antonioagf466/portfolio)

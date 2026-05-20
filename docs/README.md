# 🏛️ Hemera API Extractor — Manual Técnico & Guia de Operações (README)

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-blue.svg)](https://www.postgresql.org/)
[![Architecture](https://img.shields.io/badge/architecture-Enxuta%20%2F%20Lego-orange.svg)](#)
[![Status](https://img.shields.io/badge/status-ativo-green.svg)](#)

Bem-vindo ao **Hemera API Extractor**, o Maestro de Integração Financeira do projeto. Este sistema foi desenvolvido sob os princípios da **Arquitetura Enxuta (Lego)** para automatizar de forma resiliente a extração de dados do Hub de Informação da Hemera/Zheus, inserindo-os diretamente em nossa base de dados analítica PostgreSQL.

---

## 1. A Visão Geral (Project Overview)

O Hemera API Extractor resolve a dor de cabeça da coleta manual de dados financeiros de fundos de investimento. Em vez de exigir que um analista faça login em portais diariamente para baixar planilhas complexas, este sistema atua de forma autônoma nos bastidores para extrair, limpar, estruturar e consolidar dados de **Posição (Estoque)**, **Movimentação** e **Cadastro**.

### 🥐 Analogia: O Serviço Gourmet de Delivery de Dados
Para entender o fluxo completo, imagine o sistema como uma esteira de entrega de alta gastronomia:
1. **O Cliente (Usuário ou Agendador do Sistema)** faz o pedido especificando o prato e o dia desejado (ex: *"Quero a Posição de Custódia do dia 18"*).
2. **O Orquestrador ([orquestrador.py](file:///c:/Projetos/hemera-api/orquestrador.py))** age como o garçom. Ele anota o pedido, verifica a data solicitada e, se o cliente não informar uma data específica, ele consulta o calendário de dias úteis da casa ([bases.dim_data](file:///c:/Projetos/hemera-api/core/database.py#L41-L52)) para trazer o último dia útil anterior.
3. **A Cozinha ([core/main_hemera.py](file:///c:/Projetos/hemera-api/core/main_hemera.py))** inicia a preparação. Ela instrui o **Comprador ([core/zheus_client.py](file:///c:/Projetos/hemera-api/core/zheus_client.py))** a ir buscar os insumos.
4. **O Comprador** se autentica no mercado central (API Zheus) usando a credencial exclusiva de cada fundo (Handshake & Secret) e faz a ordem de compra (`POST /relatorios/...`). O mercado aceita o pedido e devolve uma senha de retirada (`report_id`).
5. **O Comprador** aguarda na bancada e faz consultas periódicas (**Polling** a cada 10 segundos) perguntando: *"O prato já está pronto?"* (`GET /relatorios/...`).
6. **Quando Concluído**, o prato é entregue embalado a vácuo para máxima eficiência de espaço (**Compactação Zstandard - ZSTD**).
7. **A Cozinha** descompacta o pacote, organiza os dados na bandeja formatada (**Pandas DataFrame**), padroniza as colunas em letras minúsculas e armazena tudo nas prateleiras organizadas da **Despensa ([core/database.py](file:///c:/Projetos/hemera-api/core/database.py))** no PostgreSQL.
8. **O Livro de Auditoria da Portaria ([maps.log_api](file:///c:/Projetos/hemera-api/core/database.py#L54-L83))** registra milissegundo a milissegundo tudo o que aconteceu no trajeto para controle e monitoramento de saúde.

---

## 2. Arquitetura Técnica — A Planta Baixa

O sistema foi desenhado de forma totalmente modular, onde cada parte desempenha um papel único, sem acoplamentos desnecessários.

```text
       ┌────────────────────────────────────────────────┐
       │             ORQUESTRADOR (CLI)                 │
       │             [orquestrador.py]                  │
       └───────────────────────┬────────────────────────┘
                               │
                               ▼
       ┌────────────────────────────────────────────────┐
       │             ESTEIRA DE EXTRAÇÃO                │
       │            [core/main_hemera.py]               │
       └───────┬───────────────┬────────────────┬───────┘
               │               │                │
               ▼               ▼                ▼
    ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐
    │  CLIENTE DE API    │  │ CONFIGURAÇÃO (.env)│  │   BANCO DE DADOS   │
    │[core/zheus_client] │  │  [core/config.py]  │  │ [core/database.py] │
    └──────────┬─────────┘  └────────────────────┘  └──────────┬─────────┘
               │                                               │
               ▼                                               ▼
    ┌────────────────────┐                          ┌────────────────────┐
    │   API EXTERNA      │                          │    TABELAS SQL     │
    │   HEMERA/ZHEUS     │                          │ (maps.posicao_...) │
    └────────────────────┘                          └────────────────────┘
```

### Explicação das Camadas
*   **Orquestrador ([orquestrador.py](file:///c:/Projetos/hemera-api/orquestrador.py)):** O ponto de partida. Responsável por interpretar os parâmetros de linha de comando, configurar o sistema de log e definir as datas de referência dinamicamente via banco.
*   **Módulo Principal ([core/main_hemera.py](file:///c:/Projetos/hemera-api/core/main_hemera.py)):** A inteligência analítica. Ele coordena o loop de fundos configurados no `.env`, aciona o cliente de API e chama a persistência do banco, consolidando os logs finais.
*   **Cliente Zheus ([core/zheus_client.py](file:///c:/Projetos/hemera-api/core/zheus_client.py)):** O tradutor e comunicador. Gerencia a expiração do token de autenticação (OAuth2), as chamadas HTTP (POST, GET, download) e a descompactação em memória de arquivos comprimidos em Zstandard (`zstd`).
*   **Persistência ([core/database.py](file:///c:/Projetos/hemera-api/core/database.py)):** A base de dados. Utiliza SQLAlchemy para executar inserções em lote ultra velozes (Bulk Insert) e consultas de apoio à decisão (como verificação de dias úteis e contagem de cargas).
*   **Configuração ([core/config.py](file:///c:/Projetos/hemera-api/core/config.py)):** Centralizador. Lê e expõe de forma tipada as credenciais e variáveis ambientais armazenadas no arquivo seguro `.env`.

---

## 3. Estrutura da Base de Código — O Sistema de Arquivamento

A base de código segue rigorosamente o padrão de **Arquitetura Enxuta**, separando lógica operacional de metadados:

```text
hemera-api/
├── orquestrador.py              # Entry Point principal para chamadas via terminal
├── requirements.txt            # Inventário de dependências do Python
├── .env                        # Variáveis de ambiente secretas (chaves e conexões)
├── core/                       # O Coração Técnico do Módulo
│   ├── config.py               # Mapeador tipado de configurações ambientais
│   ├── database.py             # Camada de comunicação com o Postgres via SQLAlchemy
│   ├── main_hemera.py          # Gerenciador da esteira e execução do pipeline
│   └── zheus_client.py         # Cliente HTTP de integração com a API da Zheus/Hemera
├── docs/                       # A Biblioteca de Manuais e Evidências
│   ├── README.md               # Este Manual Unificado de Operação
│   └── evidencias_suporte...   # Histórico técnico de soluções de integração
└── log/                        # Caixa preta com arquivos de log de rastreio diário
```

---

## 4. Conexões e Fluxo de Dados — Como as Coisas se Conversam

Os dados percorrem um fluxo transacional estrito para garantir que nenhuma informação financeira se perca. Vamos detalhar o que acontece em cada uma das **3 Baixas (Extrações)** de relatórios.

### 4.1. Fluxo Comum de Autenticação (OAuth2 Client Credentials)
Antes de qualquer extração, o cliente executa a autenticação por fundo financeiro:
1. Envia uma requisição `POST /autorizacao/token` com o cabeçalho `Authorization: Basic [Handshake:Secret]`.
2. A Zheus valida a chave e responde com um `access_token` temporário.
3. Este token é inserido como cabeçalho Bearer nas requisições seguintes. Se falhar, é registrado o erro imediatamente em `maps.log_api` com o código HTTP correspondente.

---

### 4.2. A Baixa de Posição (Estoque de Custódia)
Destinada a extrair o retrato patrimonial dos fundos (quais ativos, títulos e valores estão sob custódia em determinada data).

```mermaid
sequenceDiagram
    participant CLI as Orquestrador (CLI)
    participant Core as HemeraExtractor (main)
    participant Zheus as ZheusClient (API)
    participant DB as Database (PostgreSQL)

    CLI->>DB: Busca dia útil anterior (se data omitida)
    DB-->>CLI: Retorna Data de Referência (Ex: 2026-05-15)
    CLI->>Core: process_posicao(data_ref)
    Core->>Zheus: request_report(cnpj, tipo="Posicao", data_ref)
    Zheus->>Zheus: Autentica com Handshake/Secret
    Zheus-->>Core: Retorna report_id
    loop Polling (a cada 10s)
        Core->>Zheus: get_report_status(report_id)
        Zheus-->>Core: Status ("Criado" -> "Concluido")
    end
    Core->>Zheus: download_report(urlRelatorio)
    Zheus->>Zheus: Baixa dados + Descompacta ZSTD
    Zheus-->>Core: Retorna JSON (registros)
    Core->>Core: Converte para DataFrame + Normaliza colunas
    Core->>DB: save_dataframe(df, "posicao_hemera")
    DB-->>Core: Salvo com sucesso!
    Core->>DB: log_api("persistencia_db", sucesso=True)
```

---

### 4.3. A Baixa de Movimento (Transações de Títulos)
Destinada a extrair todas as movimentações ocorridas em um intervalo de datas (liquidações de títulos, aquisições de carteiras, amortizações, resgates e baixas).

*   **Variação de Range:** Diferente da Posição que é pontual, o Movimento aceita um período. Se não for especificada uma data final (`--data_fim`), o sistema assume de forma inteligente o primeiro dia daquele mesmo mês até a data de referência, garantindo que retroativos do mês corrente sejam totalmente reprocessados e atualizados sem lacunas.
*   **Fluxo Técnico:** Segue a mesma estrutura de polling e download, gravando os dados normalizados na tabela `maps.movimento_hemera`.

---

### 4.4. A Baixa de Cadastro (Dados Cadastrais dos Participantes)
Busca a ficha cadastral atualizada de todos os ativos, cedentes e sacados vinculados aos fundos estruturados.
*   **Fluxo Técnico:** Executado com o tipo `"Cadastro"`, gerando polling do Relatório ID `"3"` e gravando diretamente na tabela `maps.cadastro_hemera` para alimentar as tabelas cadastrais e enriquecer relatórios e views analíticas do negócio.

---

## 5. Escolhas Tecnológicas — A Caixa de Ferramentas

| Tecnologia | O que faz no projeto | Por que esta escolha? | O que observar |
| :--- | :--- | :--- | :--- |
| **Python >= 3.10** | Linguagem principal do projeto. | Excelente ecossistema de dados, fácil leitura e alta performance na manipulação de APIs. | Versão recomendada para compatibilidade com as bibliotecas modernas. |
| **Pandas** | Biblioteca de análise e modelagem de dados. | Permite normalizar, tratar colunas, estruturar o JSON e preparar o lote em milissegundos. | Otimizado para volumes robustos de dados na esteira. |
| **SQLAlchemy** | ORM e Conectores de Banco de Dados. | Abstrai a conexão SQL de maneira segura, com suporte nativo a `to_sql` em lote de forma performática. | Utiliza conexão poolada robusta para evitar timeouts. |
| **zstandard (`zstd`)** | Algoritmo de compressão do Facebook. | A API da Hemera compacta os arquivos JSON massivos nesse formato. O `zstd` descompacta a velocidades absurdas. | Impede estouro de memória RAM ao descompactar diretamente em stream. |
| **python-dotenv** | Leitor de arquivos de configuração. | Permite isolar chaves de acesso sensíveis e credenciais de banco no arquivo seguro `.env`. | O arquivo `.env` NUNCA deve ser versionado no Git. |

---

## 6. Ambiente e Configuração

Toda a engrenagem do projeto é controlada pelo arquivo `.env` localizado na raiz da pasta. Veja os parâmetros e o que cada um faz:

```ini
# --- CONEXÃO POSTGRESQL ---
DB_HOST=127.0.0.1                     # Endereço físico ou IP do banco Postgres
DB_PORT=5432                          # Porta padrão do banco
DB_NAME=meu_banco                     # Nome da database a ser acessada
DB_USER=usuario_postgres              # Usuário de acesso com privilégios de gravação
DB_PASS=minha_senha_segura            # Senha de acesso do usuário

# --- ENDPOINTS HEMERA/ZHEUS ---
ZHEUS_BASE_URL=https://api.acesso.hmra.com.br/
HEMERA_REPORTS_BASE_URL=https://api.hmra.com.br/v1/hub-informacao

# --- LISTA DE FUNDOS CONFIGURADOS (FORMATO JSON) ---
# Aqui mapeamos cada fundo com seu CNPJ e credenciais exclusivas de acesso
FUNDOS_ZHEUS='[{"cnpj": "20.057.764/0001-20", "handshake": "meu_handshake_1", "secret": "meu_secret_1"}]'
```

### 🛡️ 6.1. Requisitos de Rede (Firewall)
Para que o extrator consiga enviar requisições de autenticação e baixar relatórios com sucesso, o IP de saída do nosso servidor ou máquina de execução deve estar liberado nos firewalls da Hemera:
* **IP Homologado (Link AR3 Capital):** `177.92.86.86`

### 🔑 6.2. Configuração de Handshakes (Credenciais)
As credenciais de acesso são fornecidas individualmente pela Hemera para cada fundo (CNPJ) ativo.
Caso a Hemera faça uma renovação de chaves (regeneração de handshake e secret), os novos dados deverão ser inseridos no parâmetro `FUNDOS_ZHEUS` do arquivo `.env` e atualizados no arquivo auxiliar `chaves.txt` para fins de backup e rastreabilidade histórica.


---

## 7. Lições Aprendidas — Histórias de Guerra

### 🐛 O Bug do Mapeamento Forçado de "Cadastro" (Abril/Maio de 2026)
*   **O Problema:** Durante os testes de homologação, ao solicitar o relatório de **Posicao** (`tipoRelatorio=Posicao`), a API externa da Hemera retornava uma resposta confirmando a criação, porém, forçava o tipo interno para `Cadastro` e entregava um status final `Vazio`.
*   **A Causa:** Uma inconsistência de roteamento de parâmetros na própria API do Hub de Informação da Hemera (Zheus), que ignorava o parâmetro vindo no corpo ou query string sob certas condições de cache.
*   **A Solução:** Nossa equipe técnica coletou evidências detalhadas de logs de chamadas em [evidencias_suporte_hemera.md](file:///c:/Projetos/hemera-api/docs/evidencias_suporte_hemera.md), abrindo chamado junto à engenharia da Hemera. Eles atualizaram a API e nós implementamos um mapeamento dinâmico estrito no método `request_report` do [zheus_client.py](file:///c:/Projetos/hemera-api/core/zheus_client.py#L84-L96), garantindo que as strings sejam mapeadas exatamente como o hub espera (`Posicao`, `Movimento`, `Cadastro`). Em 12/05/2026 a correção entrou no ar e a carga foi validada com 100% de sucesso, conforme registrado em [evidencias_suporte_hemera_SOLUCIONADO.md](file:///c:/Projetos/hemera-api/docs/evidencias_suporte_hemera_SOLUCIONADO.md).

### 🛡️ O Sistema de Logs QiTech Style (`maps.log_api`)
Aprendemos com integrações anteriores (como a QiTech) que APIs externas falham, têm instabilidades de rede e sofrem de timeouts. Para não voar às cegas, criamos a tabela central **`maps.log_api`**. Cada passo é registrado de forma individual. Se uma gravação falhar na persistência, o log apontará exatamente o erro retornado pelo Postgres, agilizando em 90% o tempo de diagnóstico da operação.

---

## 8. Cartão de Referência Rápida — Exemplos Práticos de Uso

Esta seção contém a folha de dicas com comandos reais para executar e operar as baixas no dia a dia.

### ⚙️ Configuração Inicial
Caso esteja iniciando o ambiente em um novo terminal:
```powershell
# 1. Entre no diretório do projeto
cd C:\Projetos\hemera-api

# 2. Ative o ambiente virtual (opcional)
.venv\Scripts\Activate.ps1

# 3. Instale/Valide as dependências
pip install -r requirements.txt
```

---

### 📥 Exemplos de Execução das Baixas (CLI)

#### 📊 1. Baixa de Posição (Estoque de Custódia)
Extrai a carteira de ativos de um dia específico para o banco de dados.

*   **Para uma data específica:**
    ```powershell
    python orquestrador.py 2026-05-15 --tipo posicao
    ```
*   **Carga Diária Automática (Busca Dia Útil Anterior na `bases.dim_data`):**
    Este é o comando ideal para ser agendado no Task Scheduler (cron) todas as manhãs:
    ```powershell
    python orquestrador.py --tipo posicao
    ```
    *(O orquestrador detectará a falta da data, fará a consulta no banco de dados e trará a Posição consolidada do último dia útil fechado).*

---

#### 💸 2. Baixa de Movimento (Transações de Títulos)
Baixa as movimentações financeiras da carteira para preenchimento de fluxos de caixa e extratos.

*   **Período Customizado (Data Início até Data Fim):**
    ```powershell
    python orquestrador.py 2026-05-01 --tipo movimento --data_fim 2026-05-15
    ```
*   **Acumulado do Mês Atual (Do dia 1º até a data de referência/dia útil anterior):**
    Ideal para garantir que lançamentos retroativos ou retificações do mês corrente sejam capturados de forma transparente:
    ```powershell
    python orquestrador.py 2026-05-18 --tipo movimento
    ```
    *(Neste exemplo, o sistema buscará todas as movimentações ocorridas de `2026-05-01` a `2026-05-18` de forma consolidada).*

---

#### 📇 3. Baixa de Cadastro (Ficha de Participantes)
Atualiza a base cadastral de cedentes, sacados e ativos financeiros ativos.

*   **Execução padrão para uma data:**
    ```powershell
    python orquestrador.py 2026-05-18 --tipo cadastro
    ```
*   **Execução automática (Último dia útil anterior):**
    ```powershell
    python orquestrador.py --tipo cadastro
    ```

---

#### 🧠 4. Carga Inteligente (Pipeline Reativo de Movimento -> Posição)
O pipeline inteligente otimiza a esteira de dados. Ele executa a baixa do Movimento de um período, analisa no banco quais datas (`datalancamento`) sofreram mutações reais e, de forma 100% autônoma e reativa, dispara as cargas de **Posição** apenas para as datas impactadas.

*   **Carga Inteligente Automática (Range do Mês Atual - Recomendado para rotina diária):**
    ```powershell
    python orquestrador.py --tipo inteligente
    ```
    *(Detecta de forma autônoma mutações desde o 1º dia do mês corrente até o último dia útil anterior, reprocessando as posições reativamente).*

*   **Período Customizado (Data Início até Data Fim):**
    ```powershell
    python orquestrador.py 2026-05-01 --tipo inteligente --data_fim 2026-05-15
    ```

---

### 🕵️ Monitoramento e Saúde (SQL)
Para garantir que as baixas foram concluídas com sucesso e verificar a volumetria, execute a seguinte query diretamente no PostgreSQL:

```sql
-- Verificar os últimos 20 passos executados pela esteira de integração
SELECT called_at, endpoint, step_name, cnpj, records_returned, records_in_destination, success, duration_ms, error_message
FROM maps.log_api
ORDER BY called_at DESC
LIMIT 20;

-- Resumo de carga por data e tipo na tabela de posição
SELECT data_referencia, cnpj, COUNT(*) as total_registros
FROM maps.posicao_hemera
GROUP BY data_referencia, cnpj
ORDER BY data_referencia DESC;
```

---
> [!TIP]
> **Suporte Operacional:** Caso o polling trave em status intermediários, certifique-se de que a API externa da Hemera não está sofrendo de lentidão geral consultando o log no arquivo [log/hemera_api.log](file:///c:/Projetos/hemera-api/log/hemera_api.log).

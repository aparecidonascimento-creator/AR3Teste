# Hemera API Extractor 🚀

Este projeto é o "Maestro de Dados" da plataforma Hemera. Ele atua como um mensageiro diligente que vai até os sistemas Zheus, solicita relatórios financeiros complexos, aguarda pacientemente que fiquem prontos e os traz de volta para nossa "biblioteca" (o banco de dados PostgreSQL) de forma organizada e limpa.

---

## 1. A Visão Geral (Project Overview)

O **Hemera API Extractor** resolve o problema da coleta manual de dados financeiros. Em vez de um analista ter que baixar planilhas manualmente todos os dias, este sistema automatiza todo o fluxo de extração de relatórios de **Estoque, Posição, Movimento e Cadastro**.

**Analogia:** Pense neste sistema como um **Serviço de Delivery de Alta Gastronomia**:
- O sistema faz o pedido (Solicitação à API).
- O chef prepara o prato (Hemera processa o relatório).
- O motoboy aguarda na porta e traz o pedido (Polling e Download).
- A comida é servida e guardada na despensa (Persistência no Banco de Dados).

---

## 2. Arquitetura Técnica — A Planta Baixa

O sistema foi projetado seguindo o modelo "Lego" (Arquitetura Enxuta), focado em separação de preocupações e robustez.

```mermaid
graph TD
    A[Orquestrador] --> B[Core Logic]
    B --> C[Zheus Client - API]
    B --> D[Database Layer]
    C --> E[Hemera/Zheus Cloud]
    D --> F[PostgreSQL]
```

- **Cozinha (Core/):** Onde a mágica acontece. A lógica de negócio reside aqui, isolada de como os dados chegam ou para onde vão.
- **Mensageiro (ZheusClient):** Especialista em falar o idioma da Hemera, lidando com autenticação e downloads.
- **Despensa (Database):** Garante que os dados sejam guardados com integridade, lidando com conexões e tipos de dados.

---

## 3. Estrutura da Base de Código — O Sistema de Arquivamento

- `orquestrador.py`: **O Maestro**. O ponto de entrada onde você dá as ordens.
- `core/`:
    - `main_hemera.py`: A lógica central de como processar cada tipo de relatório.
    - `zheus_client.py`: A ferramenta de comunicação com a API.
    - `database.py`: Onde gerenciamos a persistência no banco.
    - `config.py`: O "cérebro" das configurações, lendo o ambiente.
- `docs/`: A biblioteca de manuais e guias técnicos.
- `log/`: A "caixa preta" que registra tudo o que aconteceu.

---

## 4. Conexões e Fluxo de Dados

### Exemplo: Extração de Posição
1. **O Chamado:** O usuário executa `python orquestrador.py --tipo posicao`.
2. **O Pedido:** O `main_hemera` pede ao `zheus_client` para solicitar um relatório.
3. **A Espera:** O sistema entra em um loop de "Polling", perguntando à Hemera: "Já está pronto?".
4. **A Entrega:** Quando pronto, o arquivo é baixado, descompactado (se necessário) e transformado em uma tabela (DataFrame).
5. **O Armazenamento:** O `Database` salva tudo no PostgreSQL no esquema `origens.maps`.

---

## 5. Escolhas Tecnológicas — A Caixa de Ferramentas

| Tecnologia | O que faz aqui | Por que esta? | O que observar |
|------------|----------------|---------------|----------------|
| **Python 3.10** | Motor principal | Versatilidade e ecossistema de dados. | Versão >= 3.10 exigida. |
| **Pandas** | Transformação | Facilidade em manipular tabelas e limpar dados. | Uso de memória com datasets gigantes. |
| **SQLAlchemy** | Banco de Dados | Abstração que facilita a manutenção do SQL. | Performance de insert em massa. |
| **Zstandard** | Descompressão | Velocidade absurda para arquivos compactados. | Requer biblioteca nativa instalada. |

---

## 6. Ambiente e Configuração

Toda a configuração reside no arquivo `.env`.

- `DB_*`: Credenciais do banco de dados.
- `FUNDOS_ZHEUS`: Uma lista JSON contendo os CNPJs, Handshakes e Chaves Secretas.
  - *Exemplo:* `[{"cnpj": "...", "handshake": "...", "secret": "..."}]`

---

## 7. Lições Aprendidas — Histórias de Guerra

- **Polling Dinâmico:** Implementamos um sistema de espera inteligente, pois os relatórios da Hemera podem levar de segundos a minutos para serem gerados.
- **Tratamento de JSON:** A API retorna estruturas que podem variar entre listas e objetos. O código foi blindado para identificar esses padrões automaticamente.

---

## 8. Cartão de Referência Rápida

### Execução Local
1. Instale as dependências: `pip install -r requirements.txt`.
2. Configure o `.env` baseado nas `chaves.txt` (não compartilhe este arquivo!).
3. Execute:
   ```bash
   python orquestrador.py [DATA] --tipo [estoque|posicao|movimento|cadastro]
   ```

### URLs Principais
- **API Acesso:** `https://api.acesso.hmra.com.br/`
- **Hub de Informação:** `https://api.hmra.com.br/v1/hub-informacao`

---
✅ *Documentação atualizada conforme Guia de Performance v3.0.*

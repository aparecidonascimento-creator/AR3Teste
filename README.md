# Hemera API Extractor 🚀

Este projeto automatiza a extração de dados da plataforma Hemera (via sistema Zheus), processando relatórios financeiros e persistindo-os em um banco de dados PostgreSQL.

## 🛠️ Stack Tecnológica

- **Python 3.10+**
- **Pandas**: Processamento e limpeza de dados.
- **SQLAlchemy**: ORM e comunicação com banco de dados.
- **Zstandard**: Descompressão de arquivos de alta performance.
- **Dotenv**: Gestão de segredos e configurações.

## 📁 Estrutura do Projeto

```text
hemera-api/
├── orquestrador.py        # Maestro da aplicação (Entry Point)
├── requirements.txt      # Dependências
├── core/                 # Lógica de negócio e extração
├── docs/                 # Documentação técnica
├── log/                  # Registros de execução
└── .agents/              # Regras e contexto para IA
```

## 🚀 Como Iniciar

### 1. Pré-requisitos
Certifique-se de ter o Python instalado e as credenciais configuradas no arquivo `.env`.

### 2. Instalação
```bash
pip install -r requirements.txt
```

### 3. Execução
O orquestrador aceita parâmetros para definir a data e o tipo de relatório:

```bash
python orquestrador.py [DATA] --tipo [TIPO]
```

**Exemplo:**
```bash
python orquestrador.py 2024-04-26 --tipo posicao
```

## 📝 Convenção de Commits
Este projeto utiliza **Conventional Commits**. Por favor, siga o padrão:
- `feat`: Nova funcionalidade.
- `fix`: Correção de bug.
- `docs`: Alterações na documentação.
- `chore`: Manutenção (build, dependências, etc).

---
✅ *Setup Diagnostic concluído com sucesso.*

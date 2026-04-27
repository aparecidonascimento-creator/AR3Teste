# Hemera API Extractor

Este projeto e o Maestro de Dados da plataforma Hemera. Ele atua como um mensageiro diligente que vai ate os sistemas Zheus, solicita relatorios financeiros complexos, aguarda pacientemente que fiquem prontos e os traz de volta para nossa biblioteca (o banco de dados PostgreSQL) de forma organizada e limpa.

---

## 1. A Visao Geral (Project Overview)

O Hemera API Extractor resolve o problema da coleta manual de dados financeiros. Em vez de um analista ter que baixar planilhas manualmente todos os dias, este sistema automatiza todo o fluxo de extracao de relatorios de Estoque, Posicao, Movimento e Cadastro.

Analogia: Pense neste sistema como um Servico de Delivery de Alta Gastronomia:
- O sistema faz o pedido (Solicitacao a API).
- O chef prepara o prato (Hemera processa o relatorio).
- O motoboy aguarda na porta e traz o pedido (Polling e Download).
- A comida e servida e guardada na despensa (Persistencia no Banco de Dados).

---

## 2. Arquitetura Tecnica -- A Planta Baixa

O sistema foi projetado seguindo o modelo Lego (Arquitetura Enxuta), focado em separacao de preocupacoes e robustez.

- Cozinha (Core/): Onde a magica acontece. A logica de negocio reside aqui, isolada de como os dados chegam ou para onde vao.
- Mensageiro (ZheusClient): Especialista em falar o idioma da Hemera, lidando com autenticacao e downloads.
- Despensa (Database): Garante que os dados sejam guardados com integridade, lidando com conexoes e tipos de dados.

---

## 3. Estrutura da Base de Codigo

- orquestrador.py: O Maestro. O ponto de entrada.
- core/:
    - main_hemera.py: A logica central.
    - zheus_client.py: A ferramenta de comunicacao.
    - database.py: Persistencia.
    - config.py: Configuracoes.
- docs/: A biblioteca de manuais.
- log/: A caixa preta.

---

## 4. Ambiente e Configuracao

Toda a configuracao reside no arquivo .env.

---

## 5. Cartao de Referencia Rapida

### Execucao Local
1. Instale as dependencias: pip install -r requirements.txt.
2. Configure o .env.
3. Execute: python orquestrador.py [DATA] --tipo [tipo].

---
Documentacao atualizada e simplificada para compatibilidade.

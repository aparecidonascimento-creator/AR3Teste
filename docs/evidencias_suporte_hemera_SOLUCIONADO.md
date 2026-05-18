# Evidências Técnicas - Correção Mapeamento API Hemera [SOLUCIONADO]

**Data de Referência:** 23/04/2026
**Fundo:** 20.057.764/0001-20
**Status Atual:** ✅ **RESOLVIDO**

Após o retorno do suporte da Hemera, realizamos novos testes de integração para validar se o mapeamento de "Posicao" foi devidamente corrigido pela API.

---

### STEP 1: Solicitação do Relatório (POST)
Executado via script de teste automático:
**URL:** `POST https://api.hmra.com.br/v1/hub-informacao/relatorios/20057764000120/fundo?tipoRelatorio=Posicao&tipoRangeData=Diario&reprocessar=true`
**Payload:** `{"dataPadrao": "2026-04-23"}`

**Resposta da Solicitação:**
A API gerou com sucesso o ID do relatório.
```text
2026-05-12 15:46:16,257 [INFO] Relatório solicitado com ID: 3d8d5e74-2f8b-4d7d-b5ec-2c13ee1e43d8
```

---

### STEP 2: Consulta de Status (GET)
Durante o Polling de processamento, confirmamos que o campo `tipoRelatorio` retornou corretamente como `Posicao` (em vez de `Cadastro`, que era a falha anterior).

**JSON de Retorno (Status Final):**
```json
[
  {
    "id": "3d8d5e74-2f8b-4d7d-b5ec-2c13ee1e43d8",
    "tipoRelatorio": "Posicao",
    "formatoArquivo": "JSON",
    "cnpjFundo": "20057764000120",
    "dataInicioRelatorio": "2026-04-23T03:00:00Z",
    "dataFimRelatorio": "2026-04-23T03:00:00Z",
    "status": "Concluido",
    "mensagem": "Finalizado",
    "dataCriacao": "2026-05-12T15:46:15.999",
    "dataAtualizacao": "2026-05-12T15:46:40.921",
    "paginas": [
      {
        "numeroPagina": 1,
        "urlRelatorio": "https://api.hmra.com.br/v1/hub-informacao/download/3d8d5e74-2f8b-4d7d-b5ec-2c13ee1e43d8/1",
        "status": "Concluido"
      }
    ]
  }
]
```

---

### STEP 3: Efetivação no Banco de Dados
Executamos o orquestrador principal do projeto para validar toda a esteira (Autenticação -> Request -> Polling -> Download -> DB Load).

**Logs de Execução Final:**
```text
2026-05-12 15:46:56,857 [INFO] Iniciando Orquestrador Hemera API - Tipo: posicao
2026-05-12 15:46:57,063 [INFO] --- Iniciando Relatório 1 para o Fundo: 20.057.764/0001-20 ---
2026-05-12 15:46:57,649 [INFO] Solicitando relatório Posicao para 20.057.764/0001-20 (Range: Diario, Data: 2026-04-23)
2026-05-12 15:47:20,506 [INFO] Status Relatório 12301e53-4ee0-4abe-a9fe-199277f2658c: Concluido
2026-05-12 15:47:20,506 [INFO] Baixando relatório...
2026-05-12 15:47:38,007 [INFO] Sucesso: 25152 registros salvos na tabela posicao_hemera para o fundo 20.057.764/0001-20
2026-05-12 15:47:41,766 [INFO] Processamento de posicao finalizado com sucesso.
```

**Conclusão:** A integração está 100% funcional para a extração de Posição, e os dados históricos do dia 23/04/2026 foram carregados com sucesso no banco de dados.

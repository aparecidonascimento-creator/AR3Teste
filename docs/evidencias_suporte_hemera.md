# Evidências Técnicas - Erro de Mapeamento API Hemera

**Data de Referência:** 23/04/2026
**Fundo:** 20.057.764/0001-20
**Problema:** O parâmetro `tipoRelatorio=Posicao` é ignorado no POST, resultando em um relatório de tipo "Cadastro" com status "Vazio".

---

### STEP 1: Autenticação (Handshake)
**Request:** `POST https://api.acesso.hmra.com.br/autorizacao/token`
**Response:** `200 OK`
(Token gerado individualmente por fundo)

---

### STEP 2: Solicitação do Relatório (POST)
Aqui enviamos os parâmetros de String via Query String e ativamos o reprocessamento forçado.

**URL:** `POST https://api.hmra.com.br/v1/hub-informacao/relatorios/20057764000120/fundo?tipoRelatorio=Posicao&tipoRangeData=Diario&reprocessar=true`
**Payload:** `{"dataPadrao": "2026-04-23"}`

**Resposta da API (Response Body):**
```json
{
  "id": "b15dd49b-fe01-47fd-af2a-ff3d8054f01b",
  "tipoRelatorio": "Cadastro",
  "cnpjFundo": "20057764000120",
  "dataCriacao": "2026-04-24T17:21:16.764",
  "dataAtualizacao": "2026-04-27T15:23:57.926"
}
```
⚠️ **OBSERVAÇÃO TÉCNICA:** Notem que solicitamos `tipoRelatorio=Posicao`, mas o objeto retornado indica `"tipoRelatorio": "Cadastro"`.

---

### STEP 3: Consulta de Status (GET)
Após aguardar o tempo de processamento (~4 minutos), o sistema conclui que não há dados para o tipo que ele assumiu erroneamente.

**URL:** `GET https://api.hmra.com.br/v1/hub-informacao/relatorios/20057764000120/fundo?id=b15dd49b-fe01-47fd-af2a-ff3d8054f01b&tipoRelatorio=Posicao`

**Resposta da API (Response Body):**
```json
[
  {
    "id": "b15dd49b-fe01-47fd-af2a-ff3d8054f01b",
    "tipoRelatorio": "Cadastro",
    "formatoArquivo": "JSON",
    "cnpjFundo": "20057764000120",
    "dataInicioRelatorio": "2026-04-23T03:00:00Z",
    "dataFimRelatorio": "2026-04-23T03:00:00Z",
    "status": "Vazio",
    "mensagem": "Finalizado",
    "dataCriacao": "2026-04-24T17:21:16.764",
    "dataAtualizacao": "2026-04-27T15:28:10.525",
    "paginas": []
  }
]
```

**Conclusão:** O Hub de Informação está "forçando" o tipo Cadastro mesmo com a solicitação explícita de Posição, o que resulta na ausência de dados (Vazio).

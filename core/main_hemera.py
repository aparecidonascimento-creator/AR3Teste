import logging
import pandas as pd
from datetime import datetime
import time
from core.config import Config
from core.database import Database
from core.zheus_client import ZheusClient

log = logging.getLogger(__name__)

class HemeraExtractor:
    def __init__(self):
        self.db = Database()


    def run_report_pipeline(self, tipo_relatorio, table_name, data_ini, data_fim=None, specific_cnpj=None):
        """
        Executa o pipeline completo: Solicitação -> Polling -> Download -> Database
        """
        for fundo in Config.FUNDOS_ZHEUS:
            cnpj = fundo.get("cnpj")
            
            if specific_cnpj and cnpj != specific_cnpj:
                continue

            handshake = fundo.get("handshake")
            secret = fundo.get("secret")

            log.info(f"--- Iniciando Relatório {tipo_relatorio} para o Fundo: {cnpj} ---")
            
            client = ZheusClient(Config.ZHEUS_BASE_URL, handshake, secret, Config.HEMERA_REPORTS_BASE_URL)
            
            # 1. Solicitação
            report_id = client.request_report(cnpj, tipo_relatorio, data_ini, data_fim)
            if not report_id:
                log.error(f"Falha ao solicitar relatório {tipo_relatorio} para o fundo {cnpj}")
                continue

            # 2. Polling
            report_url = None
            is_empty = False
            max_attempts = 30 # 30 * 10s = 300s (5 min)
            for attempt in range(max_attempts):
                status_info = client.get_report_status(cnpj, tipo_relatorio, report_id)
                if not status_info:
                    log.warning(f"Não foi possível obter status do relatório {report_id}")
                    break
                
                if isinstance(status_info, list) and len(status_info) > 0:
                    status_info = status_info[0]
                elif not isinstance(status_info, dict):
                    log.warning(f"Formato de status desconhecido para o relatório {report_id}")
                    break
                
                status = status_info.get("status")
                log.info(f"Status Relatório {report_id}: {status}")

                if status == "Concluido":
                    # Tenta obter da raiz ou da primeira página da lista 'paginas'
                    report_url = status_info.get("urlRelatorio")
                    
                    if not report_url and "paginas" in status_info and len(status_info["paginas"]) > 0:
                        report_url = status_info["paginas"][0].get("urlRelatorio")
                    
                    if not report_url:
                        # Fallback para outras chaves
                        for url_key in ['url', 'link', 'downloadUrl']:
                            if status_info.get(url_key):
                                report_url = status_info.get(url_key)
                                break
                    break
                elif status == "Vazio":
                    log.warning(f"O relatório {report_id} retornou status 'Vazio' (sem dados para este fundo/data).")
                    is_empty = True
                    break
                elif status == "Erro":
                    log.error(f"Ocorreu um erro na geração do relatório {report_id}")
                    break
                
                time.sleep(10)
            
            if is_empty:
                continue

            if not report_url:
                log.error(f"Relatório {report_id} não ficou pronto no tempo esperado ou falhou.")
                continue

            # 3. Download e Processamento
            dados = client.download_report(report_url)
            if not dados:
                continue

            # Transformação em DataFrame
            # Hemera costuma retornar os dados em uma chave 'Value' ou similar no JSON do relatório
            records = []
            if isinstance(dados, list):
                records = dados
            elif isinstance(dados, dict):
                # Tenta chaves comuns de retorno da Hemera
                for key in ['Value', 'value', 'items', 'Items', 'data', 'Data']:
                    if key in dados and isinstance(dados[key], list):
                        records = dados[key]
                        break
                if not records and not any(isinstance(v, list) for v in dados.values()):
                    # Se não achou lista, pode ser que o próprio dict seja o registro (menos comum)
                    records = [dados]

            if not records:
                log.warning(f"Nenhum registro encontrado no relatório baixado para {cnpj}")
                continue

            df = pd.DataFrame(records)
            df['cnpj'] = cnpj
            df['data_referencia'] = data_ini
            df['data_importacao'] = datetime.now()

            # Normalizar colunas
            df.columns = [c.lower() for c in df.columns]

            # 4. Persistência
            t0_save = time.time()
            err_save = None
            try:
                success = self.db.save_dataframe(df, table_name)
            except Exception as e:
                success = False
                err_save = str(e)
                log.error(f"Falha na persistência: {e}")
            
            duration_save = int((time.time() - t0_save) * 1000)
            
            # Busca a contagem consolidada no destino
            dest_count = self.db.count_records(table_name, cnpj, data_ini) if success else 0
            
            self.db.log_api(
                endpoint="DB_INSERT",
                http_method="INSERT",
                http_status=None,
                step_name="persistencia_db",
                cnpj=cnpj,
                date_from=data_ini,
                date_to=data_fim,
                report_id=report_id,
                records_returned=len(df),
                records_in_destination=dest_count,
                destination_table=f"maps.{table_name}",
                success=success,
                error_message=err_save,
                duration_ms=duration_save
            )

            if success:
                log.info(f"Sucesso: {len(df)} registros salvos na tabela {table_name} para o fundo {cnpj}")
            else:
                log.error(f"Falha ao salvar dados na tabela {table_name}")

    def process_posicao(self, data_posicao):
        self.run_report_pipeline("1", "posicao_hemera", data_posicao)

    def process_movimento(self, data_ini, data_fim=None):
        self.run_report_pipeline("2", "movimento_hemera", data_ini, data_fim)

    def process_cadastro(self, data_ref):
        # Cadastro costuma ser a data atual ou uma data de referência
        self.run_report_pipeline("3", "cadastro_hemera", data_ref)

    def process_pipeline_inteligente(self, data_ini, data_fim=None):
        log.info(f"Iniciando Pipeline Inteligente: Movimento -> Análise -> Posição ({data_ini} a {data_fim})")
        resultados = {}
        for fundo in Config.FUNDOS_ZHEUS:
            cnpj = fundo.get("cnpj")
            
            log.info(f"--- Pipeline Inteligente Fundo: {cnpj} ---")
            # 1. Executa baixa de Movimento
            self.run_report_pipeline("2", "movimento_hemera", data_ini, data_fim, specific_cnpj=cnpj)
            
            # 2. Analisa as datas afetadas (datalancamento) no banco
            datas_afetadas = self.db.get_affected_dates_from_movimento(cnpj, data_ini, data_fim)
            
            if not datas_afetadas:
                log.info(f"Nenhuma mutação financeira detectada no Movimento para o fundo {cnpj}. Pulando Posição.")
                continue
                
            log.info(f"Mutações detectadas para o fundo {cnpj} nas datas: {datas_afetadas}. Disparando Posição.")
            
            datas_carregadas = []
            
            # Deduplica garantindo formato YYYY-MM-DD
            datas_unicas = sorted(list(set([
                d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10] 
                for d in datas_afetadas
            ])))
            
            # 3. Dispara a Posição para cada data afetada (única)
            for data_str in datas_unicas:
                log.info(f"Disparando Posição para a data mutada: {data_str}")
                self.run_report_pipeline("1", "posicao_hemera", data_str, specific_cnpj=cnpj)
                datas_carregadas.append(data_str)
            
            if datas_carregadas:
                resultados[cnpj] = datas_carregadas

        return resultados

def main():
    # Configuração de log básica para execução direta
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
    extractor = HemeraExtractor()
    extractor.process_all_funds()

if __name__ == "__main__":
    main()

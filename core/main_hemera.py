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

    def process_all_funds(self, data_posicao=None):
        """Executa a extração para todos os fundos configurados."""
        if not data_posicao:
            data_posicao = datetime.now().strftime("%Y-%m-%d")

        for fundo in Config.FUNDOS_ZHEUS:
            cnpj = fundo.get("cnpj")
            handshake = fundo.get("handshake")
            secret = fundo.get("secret")

            log.info(f"--- Iniciando processamento do Fundo: {cnpj} ---")
            
            client = ZheusClient(Config.ZHEUS_BASE_URL, handshake, secret)
            dados = client.get_estoque(cnpj, data_posicao)

            if not dados:
                log.warning(f"Nenhum dado retornado para o fundo {cnpj} na data {data_posicao}")
                continue

            # Transformação em DataFrame
            # Nota: Ajustar conforme a estrutura real do JSON retornado (ex: dados['value'] ou direto)
            if isinstance(dados, dict) and "value" in dados:
                records = dados["value"]
            elif isinstance(dados, list):
                records = dados
            else:
                log.error(f"Formato de dados desconhecido para o fundo {cnpj}")
                continue

            if not records:
                log.info(f"Lista de registros vazia para o fundo {cnpj}")
                continue

            df = pd.DataFrame(records)
            df['cnpj'] = cnpj
            df['data_posicao'] = data_posicao
            df['data_importacao'] = datetime.now()

            # Normalizar colunas para minúsculo
            df.columns = [c.lower() for c in df.columns]

            # Persistência
            success = self.db.save_dataframe(df, "estoque_hemera")
            if success:
                log.info(f"Sucesso: {len(df)} registros salvos para o fundo {cnpj}")
            else:
                log.error(f"Falha ao salvar dados do fundo {cnpj}")

    def run_report_pipeline(self, tipo_relatorio, table_name, data_ini, data_fim=None):
        """
        Executa o pipeline completo: Solicitação -> Polling -> Download -> Database
        """
        for fundo in Config.FUNDOS_ZHEUS:
            cnpj = fundo.get("cnpj")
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
            success = self.db.save_dataframe(df, table_name)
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

def main():
    # Configuração de log básica para execução direta
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
    extractor = HemeraExtractor()
    extractor.process_all_funds()

if __name__ == "__main__":
    main()

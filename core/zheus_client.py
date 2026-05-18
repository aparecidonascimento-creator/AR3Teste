import base64
import requests
import logging
import time
import zstandard as zstd
import json
import io
from core.database import Database

log = logging.getLogger(__name__)

class ZheusClient:
    def __init__(self, base_url, handshake, secret, reports_base_url=None):
        self.base_url = base_url.rstrip("/")
        self.reports_base_url = (reports_base_url or self.base_url).rstrip("/")
        self.handshake = handshake
        self.secret = secret
        self.token = None
        self.db = Database()

    def _get_auth_header(self):
        auth_str = f"{self.handshake}:{self.secret}"
        encoded_auth = base64.b64encode(auth_str.encode()).decode()
        return f"Basic {encoded_auth}"

    def authenticate(self):
        """Obtém o token de acesso OAuth2."""
        url = f"{self.base_url}/autorizacao/token"
        headers = {
            "Authorization": self._get_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded"
        }
        data = {"grant_type": "client_credentials"}

        t0 = time.time()
        status_code = None
        success = False
        err_msg = None

        try:
            log.info(f"Autenticando na Zheus (Handshake: {self.handshake[:5]}...)")
            response = requests.post(url, headers=headers, data=data, timeout=30)
            status_code = response.status_code
            response.raise_for_status()
            self.token = response.json().get("access_token")
            success = True
            return self.token
        except Exception as e:
            status_code = getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            err_msg = str(e)
            log.error(f"Erro na autenticação Zheus: {e}")
            return None
        finally:
            duration_ms = int((time.time() - t0) * 1000)
            self.db.log_api(
                endpoint="/autorizacao/token",
                http_method="POST",
                http_status=status_code,
                step_name="autenticacao",
                success=success,
                error_message=err_msg,
                duration_ms=duration_ms
            )


    def request_report(self, cnpj, tipo_relatorio, data_ini, data_fim=None):
        """
        Solicita a geração de um relatório (POST).
        tipo_relatorio: 'Posicao', '2' (Movimento), '3' (Cadastro)
        """
        if not self.token:
            if not self.authenticate():
                return None

        cnpj_clean = cnpj.replace(".", "").replace("/", "").replace("-", "")
        url = f"{self.reports_base_url}/relatorios/{cnpj_clean}/fundo"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        # Mapeamento para Strings conforme documentação
        map_tipos = {
            "1": "Posicao",
            "posicao": "Posicao",
            "2": "Movimento",
            "movimento": "Movimento",
            "3": "Cadastro",
            "cadastro": "Cadastro",
            "estoque": "Posicao"
        }
        
        tipo_str = map_tipos.get(str(tipo_relatorio).lower(), str(tipo_relatorio))
        tipo_range_str = "Diario" if not data_fim or data_ini == data_fim else "Periodo"
        
        # Parâmetros de Query String
        params = {
            "tipoRelatorio": tipo_str,
            "tipoRangeData": tipo_range_str,
            "reprocessar": "true"
        }
        
        # Corpo da Requisição (JSON)
        body = {}
        if tipo_range_str == "Diario":
            body["dataPadrao"] = data_ini
        else:
            body["dataInicio"] = data_ini
            if data_fim:
                body["dataFim"] = data_fim

        t0 = time.time()
        status_code = None
        success = False
        err_msg = None
        report_id = None

        try:
            log.info(f"Solicitando relatório {tipo_str} para {cnpj} (Range: {tipo_range_str}, Data: {data_ini})")
            response = requests.post(url, headers=headers, params=params, json=body, timeout=30)
            status_code = response.status_code
            response.raise_for_status()
            report_id = response.json().get("id")
            success = True
            return report_id
        except Exception as e:
            status_code = getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            if hasattr(e, 'response') and e.response is not None:
                log.error(f"Erro na resposta da API ({e.response.status_code}): {e.response.text}")
                err_msg = f"{e}: {e.response.text[:200]}"
            else:
                err_msg = str(e)
            log.error(f"Erro ao solicitar relatório: {e}")
            return None
        finally:
            duration_ms = int((time.time() - t0) * 1000)
            self.db.log_api(
                endpoint=f"/relatorios/{cnpj_clean}/fundo",
                http_method="POST",
                http_status=status_code,
                step_name="solicitacao",
                cnpj=cnpj,
                date_from=data_ini,
                date_to=data_fim,
                report_id=report_id,
                success=success,
                error_message=err_msg,
                duration_ms=duration_ms
            )

    def get_report_status(self, cnpj, tipo_relatorio, report_id):
        """
        Consulta o status do relatório (GET).
        """
        if not self.token:
            if not self.authenticate():
                return None

        # Mapeamento para Strings conforme documentação
        map_tipos = {
            "1": "Posicao",
            "posicao": "Posicao",
            "2": "Movimento",
            "movimento": "Movimento",
            "3": "Cadastro",
            "cadastro": "Cadastro",
            "estoque": "Posicao"
        }
        tipo_str = map_tipos.get(str(tipo_relatorio).lower(), str(tipo_relatorio))

        cnpj_clean = cnpj.replace(".", "").replace("/", "").replace("-", "")
        url = f"{self.reports_base_url}/relatorios/{cnpj_clean}/fundo"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json"
        }
        params = {
            "id": report_id,
            "tipoRelatorio": tipo_str
        }

        t0 = time.time()
        status_code = None
        success = False
        err_msg = None
        res_data = None

        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            status_code = response.status_code
            response.raise_for_status()
            res_data = response.json()
            success = True
            return res_data
        except Exception as e:
            status_code = getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            err_msg = str(e)
            log.error(f"Erro ao consultar status do relatório: {e}")
            return None
        finally:
            duration_ms = int((time.time() - t0) * 1000)
            
            # Para evitar sobrecarga na tabela de logs de polling desnecessário,
            # vamos logar apenas se a chamada falhar, se o status for concluído, ou se for o primeiro/último.
            # Contudo, para ser completo, logamos a consulta.
            # Buscamos o status textual no JSON retornado
            api_status_desc = None
            if isinstance(res_data, list) and len(res_data) > 0:
                api_status_desc = res_data[0].get("status")
            elif isinstance(res_data, dict):
                api_status_desc = res_data.get("status")
            
            # Logamos apenas se terminou (Concluido/Vazio/Erro) ou se deu falha de rede, 
            # para não explodir logs com status='Criado' intermediários a cada 10 segundos.
            # Se desejar TUDO, basta remover a condição abaixo.
            should_log = not success or api_status_desc in ["Concluido", "Vazio", "Erro"]
            
            if should_log:
                self.db.log_api(
                    endpoint=f"/relatorios/{cnpj_clean}/fundo?id={report_id}",
                    http_method="GET",
                    http_status=status_code,
                    step_name=f"polling_{str(api_status_desc).lower()}" if api_status_desc else "polling_error",
                    cnpj=cnpj,
                    report_id=report_id,
                    success=success,
                    error_message=err_msg,
                    duration_ms=duration_ms
                )

    def download_report(self, url):
        """
        Baixa e descompacta o relatório se necessário.
        """
        if not self.token:
            self.authenticate()

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json"
        }
        
        t0 = time.time()
        status_code = None
        success = False
        err_msg = None
        result_data = None

        try:
            log.info(f"Baixando relatório (Token: {self.token[:10]}...) da URL: {url[:60]}...")
            response = requests.get(url, headers=headers, stream=True, timeout=120)
            status_code = response.status_code
            response.raise_for_status()
            
            # O arquivo costuma vir comprimido em zstd (.zst)
            # Vamos ler o stream para economizar memória se o arquivo for grande
            raw_data = response.content
            
            # Verifica se é Zstandard (pelo número mágico ou extensão)
            if url.lower().endswith(".zst") or raw_data[:4] == b'\x28\xb5\x2f\xfd':
                log.info("Descompactando conteúdo Zstandard...")
                dctx = zstd.ZstdDecompressor()
                raw_data = dctx.decompress(raw_data)
            
            result_data = json.loads(raw_data)
            success = True
            return result_data
        except Exception as e:
            status_code = getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            if hasattr(e, 'response') and e.response is not None:
                log.error(f"Erro na resposta do download ({e.response.status_code}): {e.response.text}")
                err_msg = f"{e}: {e.response.text[:200]}"
            else:
                err_msg = str(e)
            log.error(f"Erro ao baixar/processar arquivo do relatório: {e}")
            return None
        finally:
            duration_ms = int((time.time() - t0) * 1000)
            
            # Extrai ID do relatório da URL se possível para associar no log
            # URL format: .../download/{report_id}/1
            import re
            report_id_match = re.search(r'/download/([a-fA-F0-9\-]{36})', url)
            rep_id = report_id_match.group(1) if report_id_match else None

            self.db.log_api(
                endpoint=url[:255],
                http_method="GET",
                http_status=status_code,
                step_name="download",
                report_id=rep_id,
                success=success,
                error_message=err_msg,
                duration_ms=duration_ms
            )

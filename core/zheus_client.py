import base64
import requests
import logging
import time
import zstandard as zstd
import json
import io

log = logging.getLogger(__name__)

class ZheusClient:
    def __init__(self, base_url, handshake, secret, reports_base_url=None):
        self.base_url = base_url.rstrip("/")
        self.reports_base_url = (reports_base_url or self.base_url).rstrip("/")
        self.handshake = handshake
        self.secret = secret
        self.token = None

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

        try:
            log.info(f"Autenticando na Zheus (Handshake: {self.handshake[:5]}...)")
            response = requests.post(url, headers=headers, data=data, timeout=30)
            response.raise_for_status()
            self.token = response.json().get("access_token")
            return self.token
        except Exception as e:
            log.error(f"Erro na autenticação Zheus: {e}")
            return None

    def get_estoque(self, cnpj, data_posicao):
        """
        Busca os dados de estoque (posição atual).
        """
        if not self.token:
            if not self.authenticate():
                return None

        endpoint = "/v1/investimento/estoque" 
        url = f"{self.base_url}{endpoint}"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json"
        }
        
        # Parâmetros conforme Swagger
        params = {
            "cnpjFundo": cnpj.replace(".", "").replace("/", "").replace("-", ""),
            "dataBase": data_posicao # Formato YYYY-MM-DD
        }

        try:
            log.info(f"Buscando estoque CNPJ {cnpj} na data {data_posicao}")
            response = requests.get(url, headers=headers, params=params, timeout=60)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            log.error(f"Erro ao buscar estoque: {e}")
            return None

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

        # Conforme documentação: tipoRangeData 1=Diário, 2=Período
        tipo_range = 1 if not data_fim or data_ini == data_fim else 2
        
        # Parâmetros de Query String
        params = {
            "tipoRelatorio": tipo_relatorio,
            "tipoRangeData": tipo_range
        }
        
        # Corpo da Requisição (JSON)
        body = {}
        if tipo_range == 1:
            body["dataPadrao"] = data_ini
        else:
            body["dataInicio"] = data_ini
            if data_fim:
                body["dataFim"] = data_fim

        try:
            log.info(f"Solicitando relatório {tipo_relatorio} para {cnpj} (Range: {tipo_range}, Data: {data_ini})")
            response = requests.post(url, headers=headers, params=params, json=body, timeout=30)
            response.raise_for_status()
            return response.json().get("id")
        except Exception as e:
            if hasattr(e, 'response') and e.response is not None:
                log.error(f"Erro na resposta da API ({e.response.status_code}): {e.response.text}")
            log.error(f"Erro ao solicitar relatório: {e}")
            return None

    def get_report_status(self, cnpj, tipo_relatorio, report_id):
        """
        Consulta o status do relatório (GET).
        """
        if not self.token:
            if not self.authenticate():
                return None

        cnpj_clean = cnpj.replace(".", "").replace("/", "").replace("-", "")
        url = f"{self.reports_base_url}/relatorios/{cnpj_clean}/fundo"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json"
        }
        params = {
            "id": report_id,
            "tipoRelatorio": tipo_relatorio
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json() # Retorna dict com 'status' e 'urlRelatorio'
        except Exception as e:
            log.error(f"Erro ao consultar status do relatório: {e}")
            return None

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
        
        try:
            log.info(f"Baixando relatório (Token: {self.token[:10]}...) da URL: {url[:60]}...")
            response = requests.get(url, headers=headers, stream=True, timeout=120)
            response.raise_for_status()
            
            # O arquivo costuma vir comprimido em zstd (.zst)
            # Vamos ler o stream para economizar memória se o arquivo for grande
            raw_data = response.content
            
            # Verifica se é Zstandard (pelo número mágico ou extensão)
            if url.lower().endswith(".zst") or raw_data[:4] == b'\x28\xb5\x2f\xfd':
                log.info("Descompactando conteúdo Zstandard...")
                dctx = zstd.ZstdDecompressor()
                raw_data = dctx.decompress(raw_data)
            
            return json.loads(raw_data)
        except Exception as e:
            if hasattr(e, 'response') and e.response is not None:
                log.error(f"Erro na resposta do download ({e.response.status_code}): {e.response.text}")
            log.error(f"Erro ao baixar/processar arquivo do relatório: {e}")
            return None

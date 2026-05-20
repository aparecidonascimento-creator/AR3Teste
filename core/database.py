import logging
import sqlalchemy
from sqlalchemy import create_engine, text
from datetime import datetime
from core.config import Config

log = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.engine = create_engine(Config.get_db_url())

    def execute_query(self, query, params=None):
        with self.engine.connect() as conn:
            result = conn.execute(text(query), params or {})
            conn.commit()
            return result

    def save_dataframe(self, df, table_name, schema='maps', if_exists='append'):
        """Salva um DataFrame no banco de dados."""
        try:
            df.to_sql(
                table_name, 
                con=self.engine, 
                schema=schema, 
                if_exists=if_exists, 
                index=False,
                method='multi'
            )
            return True
        except Exception as e:
            log.error(f"Erro ao salvar no banco: {e}")
            return False

    def check_existence(self, cnpj, data_posicao, schema='maps', table='estoque_hemera'):
        """Verifica se já existe carga para o CNPJ e data."""
        query = f"SELECT 1 FROM {schema}.{table} WHERE cnpj = :cnpj AND data_posicao = :data_pos LIMIT 1"
        res = self.execute_query(query, {"cnpj": cnpj, "data_pos": data_posicao}).fetchone()
        return res is not None

    def get_previous_business_day(self):
        """Busca o campo du_anterior na tabela bases.dim_data para a data de hoje."""
        query = "SELECT du_anterior FROM bases.dim_data WHERE dt = CURRENT_DATE"
        try:
            res = self.execute_query(query).fetchone()
            if res:
                # Assume que retorna um objeto date ou string YYYY-MM-DD
                return res[0]
            return None
        except Exception as e:
            log.error(f"Erro ao buscar dia útil anterior: {e}")
            return None

    def log_api(self, endpoint, http_method, http_status, step_name=None,
                cnpj=None, date_from=None, date_to=None, report_id=None,
                records_returned=0, records_in_destination=None, destination_table=None,
                success=True, error_message=None, duration_ms=None):
        """Registra cada chamada de API na tabela maps.log_api."""
        query = """
            INSERT INTO maps.log_api (
                endpoint, http_method, http_status, step_name,
                cnpj, date_from, date_to, report_id,
                records_returned, records_in_destination, destination_table,
                success, error_message, duration_ms, called_at
            ) VALUES (
                :endpoint, :http_method, :http_status, :step_name,
                :cnpj, :date_from, :date_to, :report_id,
                :records_returned, :records_in_destination, :destination_table,
                :success, :error_message, :duration_ms, :called_at
            )
        """
        params = {
            "endpoint": endpoint, "http_method": http_method, "http_status": http_status, "step_name": step_name,
            "cnpj": cnpj, "date_from": date_from, "date_to": date_to, "report_id": report_id,
            "records_returned": records_returned, "records_in_destination": records_in_destination, "destination_table": destination_table,
            "success": success, "error_message": str(error_message)[:500] if error_message else None, "duration_ms": duration_ms,
            "called_at": datetime.now()
        }
        try:
            self.execute_query(query, params)
        except Exception as e:
            log.warning(f"Falha ao gravar log da API em maps.log_api: {e}")

    def count_records(self, table_name, cnpj, date_ref, schema='maps'):
        """Conta quantos registros existem para o cnpj e data na tabela."""
        query = f"SELECT COUNT(*) FROM {schema}.{table_name} WHERE cnpj = :cnpj AND data_referencia = :date_ref"
        try:
            res = self.execute_query(query, {"cnpj": cnpj, "date_ref": date_ref}).fetchone()
            return res[0] if res else 0
        except Exception:
            return 0

    def get_affected_dates_from_movimento(self, cnpj, data_ini, data_fim):
        """
        Consulta as duas últimas cargas para as datas baixadas (data_ini a data_fim) e 
        retorna as datas (datalancamento) onde houve mutação nas métricas financeiras.
        """
        query = """
        WITH RankedLoads AS (
            SELECT 
                datalancamento,
                data_importacao,
                COUNT(*) as qtd_registros,
                SUM(COALESCE(CAST(valorpagamento AS NUMERIC), 0)) as valorpagamento,
                SUM(COALESCE(CAST(valorpresente AS NUMERIC), 0)) as valorpresente,
                SUM(COALESCE(CAST(pddnota AS NUMERIC), 0)) as pddnota,
                SUM(COALESCE(CAST(pddvencido AS NUMERIC), 0)) as pddvencido,
                DENSE_RANK() OVER (PARTITION BY datalancamento ORDER BY data_importacao DESC) as rnk
            FROM maps.movimento_hemera
            WHERE cnpj = :cnpj AND data_referencia BETWEEN :data_ini AND :data_fim
            GROUP BY datalancamento, data_importacao
        )
        SELECT t1.datalancamento
        FROM RankedLoads t1
        LEFT JOIN RankedLoads t2 ON t1.datalancamento = t2.datalancamento AND t2.rnk = 2
        WHERE t1.rnk = 1
        AND (
            t2.datalancamento IS NULL -- Carga inédita
            OR t1.qtd_registros <> COALESCE(t2.qtd_registros, 0)
            OR t1.valorpagamento <> COALESCE(t2.valorpagamento, 0)
            OR t1.valorpresente <> COALESCE(t2.valorpresente, 0)
            OR t1.pddnota <> COALESCE(t2.pddnota, 0)
            OR t1.pddvencido <> COALESCE(t2.pddvencido, 0)
        )
        ORDER BY t1.datalancamento;
        """
        try:
            res = self.execute_query(query, {"cnpj": cnpj, "data_ini": data_ini, "data_fim": data_fim})
            # Retorna as datas afetadas como uma lista de strings
            dates = [row[0] for row in res.fetchall() if row[0]]
            return dates
        except Exception as e:
            log.error(f"Erro ao buscar datas afetadas em movimento: {e}")
            return []

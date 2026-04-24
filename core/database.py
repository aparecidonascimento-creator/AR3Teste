import logging
import sqlalchemy
from sqlalchemy import create_engine, text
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

import os
import sys
import logging
import argparse
from pathlib import Path
from datetime import datetime
from core.main_hemera import HemeraExtractor

# Configuração de Caminhos e Logs
BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "log"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_DIR / "hemera_api.log", encoding="utf-8")
    ]
)
log = logging.getLogger(__name__)

def run():
    parser = argparse.ArgumentParser(description="Orquestrador Hemera API")
    parser.add_argument("data", nargs="?", help="Data de referência (YYYY-MM-DD)")
    parser.add_argument("--tipo", choices=["estoque", "posicao", "movimento", "cadastro", "inteligente"], default="posicao", help="Tipo de relatório a extrair")
    parser.add_argument("--data_fim", help="Data fim para relatórios de período (opcional)")
    
    args = parser.parse_args()

    log.info("="*60)
    log.info(f"Iniciando Orquestrador Hemera API - Tipo: {args.tipo}")
    log.info("="*60)
    
    try:
        extractor = HemeraExtractor()
        
        # Lógica de Data Dinâmica
        data_ref = args.data
        if not data_ref:
            log.info("Buscando dia útil anterior na bases.dim_data...")
            db_date = extractor.db.get_previous_business_day()
            if db_date:
                # Converte para string se for objeto date
                data_ref = db_date.strftime("%Y-%m-%d") if hasattr(db_date, "strftime") else str(db_date)
                log.info(f"Data padrão definida: {data_ref}")
            else:
                data_ref = datetime.now().strftime("%Y-%m-%d")
                log.warning(f"Não foi possível obter data da dim_data. Usando hoje: {data_ref}")

        if args.tipo in ["estoque", "posicao"]:
            # O termo correto na Hemera é Posição (Relatório 1)
            if args.tipo == "estoque":
                log.info("Mapeando solicitação de 'estoque' para 'posicao' (Hemera Report ID 1)")
            extractor.process_posicao(data_posicao=data_ref)
        elif args.tipo == "movimento":
            # Para movimento, se não houver data_fim, usa o range do início do mês até data_ref
            data_ini = data_ref
            data_fim = args.data_fim
            if not data_fim:
                # Primeiro dia do mês da data_ref
                dt_obj = datetime.strptime(data_ref, "%Y-%m-%d")
                data_ini = dt_obj.replace(day=1).strftime("%Y-%m-%d")
                data_fim = data_ref
                log.info(f"Relatório de Movimento: usando range do mês {data_ini} até {data_fim}")
            
            extractor.process_movimento(data_ini=data_ini, data_fim=data_fim)
        elif args.tipo == "cadastro":
            extractor.process_cadastro(data_ref=data_ref)
        elif args.tipo == "inteligente":
            # Mesma lógica de datas do movimento
            data_ini = data_ref
            data_fim = args.data_fim
            if not data_fim:
                dt_obj = datetime.strptime(data_ref, "%Y-%m-%d")
                data_ini = dt_obj.replace(day=1).strftime("%Y-%m-%d")
                data_fim = data_ref
                log.info(f"Pipeline Inteligente: usando range do mês {data_ini} até {data_fim}")
            
            resultados = extractor.process_pipeline_inteligente(data_ini=data_ini, data_fim=data_fim)
            
            log.info("="*60)
            log.info("RESUMO DO PIPELINE INTELIGENTE")
            log.info("="*60)
            if not resultados:
                log.info("Nenhum fundo teve mutações ou posições atualizadas.")
            else:
                for cnpj, datas in resultados.items():
                    log.info(f"Fundo (CNPJ): {cnpj}")
                    log.info(f"  -> Datas de Posição carregadas: {', '.join(datas)}")
        
        log.info(f"Processamento de {args.tipo} finalizado com sucesso.")
    except Exception as e:
        log.error(f"Erro crítico na execução: {e}", exc_info=True)
    
    log.info("="*60)

if __name__ == "__main__":
    run()

#!/usr/bin/env python3
"""
Paramo Auto Monitoring - Sistema de Monitoreo Automatizado de AWS

Desarrollado por Páramo Digital

Este script automatiza la creación de alarmas de CloudWatch y presupuestos de AWS
para recursos en una cuenta de AWS de forma inteligente y flexible.

Características:
- Escaneo automático de recursos (EC2, RDS, Lambda, ELB, ALB, DynamoDB, ECS)
- Creación de alarmas de CloudWatch con configuración personalizada
- Análisis de costos y creación de presupuestos
- Notificaciones vía SNS a múltiples correos electrónicos
- Generación de reportes en CSV
- Detección y manejo de ejecuciones previas
- Limpieza de recursos huérfanos

Autor: Sistema Automatizado
Versión: 1.7.0
"""

import argparse
import logging
import sys
import os
import glob
from typing import List

# Importar módulos locales
from utils.aws_client import AWSClientManager
from utils.resource_scanner import ResourceScanner
from utils.sns_manager import SNSManager
from utils.alarm_manager import AlarmManager
from utils.cost_analyzer import CostAnalyzer
from utils.budget_manager import BudgetManager
from utils.report_generator import ReportGenerator


def setup_logging(verbose: bool = False):
    """
    Configura el sistema de logging
    
    Args:
        verbose: Si True, muestra logs de nivel DEBUG
    """
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Reducir verbosidad de boto3
    logging.getLogger('boto3').setLevel(logging.WARNING)
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def parse_arguments():
    """
    Parsea los argumentos de línea de comandos
    
    Returns:
        Argumentos parseados
    """
    parser = argparse.ArgumentParser(
        description='Paramo Auto Monitoring - Sistema de Monitoreo Automatizado de AWS',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  
  python aws_monitoring_automation.py --emails user@example.com --region us-east-1 --customer cliente-prd
  
  python aws_monitoring_automation.py --emails user1@example.com user2@example.com --region us-east-1 --customer paramo-sandbox
  
  python aws_monitoring_automation.py --emails admin@company.com --region us-east-1 --customer empresa-prd --profile production --verbose
  
  python aws_monitoring_automation.py --emails team@company.com --region us-east-1 --customer cliente-dev --no-budgets
  
  python aws_monitoring_automation.py --cleanup --region us-east-1

IMPORTANTE: 
  - Siempre especifica --region (obligatorio)
  - Siempre especifica --customer para identificar cliente/entorno (obligatorio, excepto con --cleanup)
  - Formato recomendado: {cliente}-{entorno} (ej: paramo-prd, fullmovil-sandbox)
        """
    )
    
    parser.add_argument(
        '--emails',
        nargs='+',
        required=False,  # No requerido si se usa --cleanup
        help='Lista de correos electrónicos para recibir notificaciones'
    )
    
    parser.add_argument(
        '--region',
        type=str,
        default=None,
        help='Región de AWS (OBLIGATORIO: us-east-1, us-west-2, eu-west-1, etc.)'
    )
    
    parser.add_argument(
        '--profile',
        type=str,
        default=None,
        help='Perfil de AWS CLI (default: perfil por defecto)'
    )
    
    parser.add_argument(
        '--no-budgets',
        action='store_true',
        help='No crear presupuestos (solo alarmas de CloudWatch)'
    )
    
    parser.add_argument(
        '--total-budget',
        type=float,
        default=None,
        help='Presupuesto total específico en USD (ej: 100). Si no se especifica, se calcula automáticamente'
    )
    
    parser.add_argument(
        '--customer',
        type=str,
        required=False,  # Validado manualmente
        help='Identificador del cliente y entorno (OBLIGATORIO - ej: paramo-prd, fullmovil-sandbox, cliente-all)'
    )
    
    parser.add_argument(
        '--no-cleanup',
        action='store_true',
        help='No eliminar alarmas/presupuestos huérfanos'
    )
    
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Modo verbose (muestra logs detallados)'
    )
    
    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='Eliminar TODOS los recursos creados por el script (alarmas, presupuestos, topic SNS)'
    )
    
    return parser.parse_args()


def print_banner():
    """Muestra el banner del script"""
    banner = """

    ╔═════════════════════════════════════════════════════════════════╗
    ║                                                                 ║
    ║          Paramo Auto Monitoring - AWS Automation                ║
    ║          Desarrollado por Páramo Digital                        ║
    ║          Versión 1.7.0                                          ║
    ║                                                                 ║
    ╚═════════════════════════════════════════════════════════════════╝

    """
    print(banner)


def cleanup_all_resources(client_manager, verbose: bool = False) -> int:
    """
    Elimina TODOS los recursos creados por este script
    
    Args:
        client_manager: Instancia de AWSClientManager
        verbose: Si True, muestra información detallada
        
    Returns:
        Código de salida (0 si exitoso)
    """
    logger = logging.getLogger(__name__)
    
    logger.info("="*70)
    logger.info("MODO LIMPIEZA - Eliminando todos los recursos de monitoreo")
    logger.info("="*70)
    
    account_id = client_manager.get_account_id()
    region = client_manager.get_region()
    
    logger.info(f"Cuenta AWS: {account_id}")
    logger.info(f"Región: {region}")
    logger.warning("\n⚠️  ADVERTENCIA: Esta operación eliminará:")
    logger.warning("   - Todas las alarmas de CloudWatch con prefijo 'ParamoAutoMonitor-'")
    logger.warning("   - Todos los presupuestos con prefijo 'ParamoAutoMonitor-'")
    logger.warning("   - El topic SNS de monitoreo y todas sus suscripciones")
    logger.warning("   - Los reportes CSV de esta cuenta/región\n")
    
    # Contador de recursos eliminados
    total_deleted = {
        'alarms': 0,
        'budgets': 0,
        'sns_topic': False,
        'csv_files': 0
    }
    
    try:
        # 1. Eliminar alarmas de CloudWatch
        logger.info("\n[1/3] Eliminando alarmas de CloudWatch...")
        alarm_manager = AlarmManager(client_manager, sns_topic_arn="dummy")
        total_deleted['alarms'] = alarm_manager.delete_all_monitoring_alarms()
        logger.info(f"✓ Alarmas eliminadas: {total_deleted['alarms']}")
        
        # 2. Eliminar presupuestos (solo si no hay otras regiones activas)
        logger.info("\n[2/3] Verificando presupuestos...")
        budget_manager = BudgetManager(client_manager, sns_topic_arn="dummy")
        total_deleted['budgets'] = budget_manager.delete_all_monitoring_budgets(current_region=region)
        if total_deleted['budgets'] > 0:
            logger.info(f"✓ Presupuestos eliminados: {total_deleted['budgets']}")
        else:
            logger.info(f"✓ Presupuestos: {total_deleted['budgets']} eliminados (pueden existir regiones activas)")
        
        # 3. Eliminar topic SNS (debe ser el último ya que las alarmas lo usan)
        logger.info("\n[3/4] Eliminando topic SNS...")
        sns_manager = SNSManager(client_manager)
        total_deleted['sns_topic'] = sns_manager.delete_monitoring_topic()
        if total_deleted['sns_topic']:
            logger.info("✓ Topic SNS eliminado exitosamente")
        else:
            logger.info("✓ No se encontró topic SNS para eliminar")
        
        # 4. Eliminar reportes CSV de esta cuenta/región
        logger.info("\n[4/4] Eliminando reportes CSV...")
        csv_count = 0
        
        # Buscar carpetas que contengan el account_id
        accounts_dir = "accounts"
        if os.path.exists(accounts_dir):
            # Buscar todos los subdirectorios que contengan el account_id
            for root, dirs, files in os.walk(accounts_dir):
                # Buscar archivos CSV con el patrón monitoring-{account_id}-{region}.csv
                csv_pattern = f"monitoring-{account_id}-{region}.csv"
                if csv_pattern in files:
                    csv_path = os.path.join(root, csv_pattern)
                    try:
                        os.remove(csv_path)
                        csv_count += 1
                        logger.info(f"  - CSV eliminado: {csv_path}")
                        
                        # Si la carpeta queda vacía, eliminarla también
                        if not os.listdir(root):
                            os.rmdir(root)
                            logger.info(f"  - Carpeta eliminada (vacía): {root}")
                    except Exception as e:
                        logger.warning(f"  - Error eliminando {csv_path}: {e}")
        
        total_deleted['csv_files'] = csv_count
        if csv_count > 0:
            logger.info(f"✓ Reportes CSV eliminados: {csv_count}")
        else:
            logger.info("✓ No se encontraron reportes CSV para eliminar")
        
        # Resumen
        logger.info("\n" + "="*70)
        logger.info("RESUMEN DE LIMPIEZA")
        logger.info("="*70)
        logger.info(f"Alarmas eliminadas:      {total_deleted['alarms']}")
        logger.info(f"Presupuestos eliminados: {total_deleted['budgets']}")
        logger.info(f"Topic SNS eliminado:     {'Sí' if total_deleted['sns_topic'] else 'No'}")
        logger.info(f"Reportes CSV eliminados: {total_deleted['csv_files']}")
        logger.info("="*70)
        
        total_items = total_deleted['alarms'] + total_deleted['budgets'] + total_deleted['csv_files']
        if total_items > 0 or total_deleted['sns_topic']:
            logger.info("\n✓ Limpieza completada exitosamente")
        else:
            logger.info("\n✓ No se encontraron recursos de monitoreo para eliminar")
        
        return 0
        
    except Exception as e:
        logger.error(f"\n✗ Error durante la limpieza: {e}", exc_info=verbose)
        return 1


def main():
    """Función principal"""
    
    # Mostrar banner
    print_banner()
    
    # Parsear argumentos
    args = parse_arguments()
    
    # Configurar logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        # Inicializar cliente AWS (necesario para ambos modos)
        client_manager = AWSClientManager(region=args.region, profile=args.profile)
        
        # Si está en modo cleanup, ejecutar limpieza y salir
        if args.cleanup:
            return cleanup_all_resources(client_manager, args.verbose)
        
        # Si no está en modo cleanup, validar argumentos requeridos
        if not args.emails:
            logger.error("Error: --emails es requerido (excepto en modo --cleanup)")
            return 1
        
        if not args.customer:
            logger.error("Error: --customer es requerido (excepto en modo --cleanup)")
            logger.error("Ejemplo: --customer paramo-prd, --customer cliente-sandbox")
            return 1
        
        logger.info("="*70)
        logger.info("Iniciando Paramo Auto Monitoring")
        logger.info("="*70)
        
        # 1. Obtener información de la cuenta
        logger.info("\n[1/9] Inicializando conexión con AWS...")
        account_id = client_manager.get_account_id()
        region = client_manager.get_region()
        
        logger.info(f"✓ Conectado a cuenta: {account_id}")
        logger.info(f"✓ Región: {region}")
        
        # 2. Escanear recursos
        logger.info("\n[2/9] Escaneando recursos en la cuenta...")
        scanner = ResourceScanner(client_manager)
        resources = scanner.scan_all_resources()
        
        total_resources = sum(len(v) for v in resources.values())
        if total_resources == 0:
            logger.warning("No se encontraron recursos para monitorear")
            logger.info("El script continuará para configurar presupuestos si está habilitado")
        else:
            logger.info(f"✓ Total de recursos encontrados: {total_resources}")
        
        # 3. Configurar SNS
        logger.info("\n[3/9] Configurando notificaciones SNS...")
        sns_manager = SNSManager(client_manager)
        topic_arn = sns_manager.get_or_create_topic(args.emails)
        logger.info(f"✓ Topic SNS configurado: {topic_arn}")
        logger.info(f"✓ Correos suscritos: {len(args.emails)}")
        
        # 4. Crear alarmas de CloudWatch
        logger.info("\n[4/9] Creando alarmas de CloudWatch...")
        alarm_manager = AlarmManager(client_manager, topic_arn)
        alarms = alarm_manager.create_alarms_for_resources(resources)
        
        new_alarms = len([a for a in alarms if a.get('status') == 'Created'])
        existing_alarms = len([a for a in alarms if a.get('status') == 'Existing'])
        logger.info(f"✓ Alarmas nuevas: {new_alarms}")
        logger.info(f"✓ Alarmas existentes: {existing_alarms}")
        
        # 5. Limpiar alarmas huérfanas
        if not args.no_cleanup:
            logger.info("\n[5/9] Limpiando alarmas huérfanas...")
            alarm_manager.cleanup_orphaned_alarms(resources)
            logger.info("✓ Limpieza de alarmas completada")
        else:
            logger.info("\n[5/9] Omitiendo limpieza de alarmas (--no-cleanup)")
        
        # 6. Analizar costos
        budgets = []
        total_cost = 0
        top_services = []
        
        if not args.no_budgets:
            logger.info("\n[6/9] Analizando costos de la cuenta...")
            cost_analyzer = CostAnalyzer(client_manager)
            
            try:
                total_cost, top_services = cost_analyzer.analyze_costs()
                logger.info(f"✓ Costo mensual estimado: ${total_cost:.2f}")
                logger.info(f"✓ Servicios principales analizados: {len(top_services)}")
            except Exception as e:
                logger.warning(f"No se pudo analizar costos: {e}")
                logger.warning("Continuando sin presupuestos...")
                args.no_budgets = True
        else:
            logger.info("\n[6/9] Omitiendo análisis de costos (--no-budgets)")
        
        # 7. Crear presupuestos
        if not args.no_budgets and total_cost > 0:
            logger.info("\n[7/9] Creando presupuestos...")
            budget_manager = BudgetManager(client_manager, topic_arn)
            budget_manager.create_budgets(total_cost, top_services, args.total_budget)
            budgets = budget_manager.get_created_budgets()
            
            new_budgets = len([b for b in budgets if b.get('status') == 'Created'])
            existing_budgets = len([b for b in budgets if b.get('status') == 'Existing'])
            logger.info(f"✓ Presupuestos nuevos: {new_budgets}")
            logger.info(f"✓ Presupuestos existentes: {existing_budgets}")
        else:
            logger.info("\n[7/9] Omitiendo creación de presupuestos")
        
        # 8. Generar reporte
        logger.info("\n[8/9] Generando reporte CSV...")
        report_generator = ReportGenerator(account_id, args.region, args.customer)
        
        # Obtener alarmas omitidas del alarm_manager
        skipped_alarms = alarm_manager.get_skipped_alarms()
        
        report_file = report_generator.generate_report(
            alarms=alarms,
            budgets=budgets,
            emails=args.emails,
            total_cost=total_cost,
            top_services=top_services,
            skipped_alarms=skipped_alarms
        )
        logger.info(f"✓ Reporte generado: {report_file}")
        
        # 9. Resumen final
        logger.info("\n[9/9] Resumen de ejecución")
        summary = report_generator.generate_summary(alarms, budgets)
        
        logger.info("="*70)
        logger.info("RESUMEN FINAL")
        logger.info("="*70)
        logger.info(f"Cuenta AWS:              {account_id}")
        logger.info(f"Región:                  {region}")
        logger.info(f"Recursos escaneados:     {total_resources}")
        logger.info(f"Alarmas creadas:         {summary['new_alarms']}")
        logger.info(f"Alarmas existentes:      {summary['existing_alarms']}")
        logger.info(f"Presupuestos creados:    {summary['new_budgets']}")
        logger.info(f"Presupuestos existentes: {summary['existing_budgets']}")
        logger.info(f"Correos suscritos:       {len(args.emails)}")
        logger.info(f"Reporte CSV:             {report_file}")
        logger.info("="*70)
        
        # Alarmas por tipo de recurso
        if summary.get('alarms_by_type'):
            logger.info("\nAlarmas por tipo de recurso:")
            for rtype, count in summary['alarms_by_type'].items():
                logger.info(f"  - {rtype}: {count}")
        
        logger.info("\n✓ Proceso completado exitosamente")
        
        # Nota importante sobre confirmación de emails
        if new_alarms > 0 or summary['new_budgets'] > 0:
            logger.info("\n" + "!"*70)
            logger.info("IMPORTANTE: Los correos electrónicos deben confirmar la suscripción")
            logger.info("Revisa las bandejas de entrada para confirmar la suscripción a SNS")
            logger.info("!"*70)
        
        return 0
        
    except KeyboardInterrupt:
        logger.warning("\n\nProceso interrumpido por el usuario")
        return 130
    
    except Exception as e:
        logger.error(f"\n\n✗ Error fatal: {e}", exc_info=args.verbose)
        return 1


if __name__ == '__main__':
    sys.exit(main())

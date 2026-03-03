"""
Generador de reportes CSV
"""
import csv
import logging
import os
from datetime import datetime
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Genera reportes en formato CSV"""
    
    def __init__(self, account_id: str, region: str = None, customer: str = None):
        """
        Inicializa el generador de reportes
        
        Args:
            account_id: ID de la cuenta AWS
            region: Región de AWS
            customer: Identificador del cliente (ej: paramo-prd, fullmovil-sandbox)
        """
        self.account_id = account_id
        self.region = region or 'unknown'
        self.customer = customer
        
        # Crear estructura de carpetas
        self.base_dir = "accounts"
        
        # Crear carpeta base si no existe
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)
            logger.info(f"Creada carpeta base: {self.base_dir}")
        
        # Crear carpeta de cliente
        if customer:
            self.customer_dir = os.path.join(self.base_dir, f"{customer}-{account_id}")
        else:
            self.customer_dir = os.path.join(self.base_dir, account_id)
        
        if not os.path.exists(self.customer_dir):
            os.makedirs(self.customer_dir)
            logger.info(f"Creada carpeta de cliente: {self.customer_dir}")
        
        # Nombre del archivo CSV
        self.filename = os.path.join(
            self.customer_dir, 
            f"monitoring-{account_id}-{self.region}.csv"
        )
        
    def generate_report(self, 
                       alarms: List[Dict[str, Any]], 
                       budgets: List[Dict[str, Any]],
                       emails: List[str],
                       total_cost: float,
                       top_services: List[Dict[str, float]],
                       skipped_alarms: List[Dict[str, Any]] = None) -> str:
        """
        Genera un reporte completo en CSV
        
        Args:
            alarms: Lista de alarmas de CloudWatch creadas
            budgets: Lista de presupuestos creados
            emails: Lista de correos electrónicos suscritos
            total_cost: Costo total mensual estimado
            top_services: Servicios con mayor costo
            skipped_alarms: Lista de alarmas omitidas por falta de datos (opcional)
            
        Returns:
            Nombre del archivo generado
        """
        logger.info(f"Generando reporte: {self.filename}")
        
        if skipped_alarms is None:
            skipped_alarms = []
        
        try:
            with open(self.filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Encabezado del reporte
                writer.writerow(['REPORTE DE MONITOREO AUTOMATIZADO AWS'])
                writer.writerow(['Generado por:', 'Paramo Auto Monitoring - P\u00e1ramo Digital'])
                writer.writerow(['Fecha de ejecuci\u00f3n:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
                writer.writerow(['Account ID:', self.account_id])
                writer.writerow(['Regi\u00f3n:', self.region])
                if self.customer:
                    writer.writerow(['Cliente:', self.customer])
                writer.writerow(['Costo mensual estimado:', f'${total_cost:.2f}'])
                writer.writerow([])
                
                # Sección de correos electrónicos
                writer.writerow(['CORREOS ELECTRÓNICOS SUSCRITOS'])
                writer.writerow(['Email'])
                for email in emails:
                    writer.writerow([email])
                writer.writerow([])
                
                # Sección de servicios con mayor costo
                if top_services:
                    writer.writerow(['SERVICIOS CON MAYOR COSTO'])
                    writer.writerow(['Servicio', 'Costo Mensual Estimado (USD)'])
                    for service in top_services:
                        writer.writerow([
                            service['service'],
                            f"${service['monthly_cost_estimate']:.2f}"
                        ])
                    writer.writerow([])
                
                # Sección de alarmas de CloudWatch
                writer.writerow(['ALARMAS DE CLOUDWATCH'])
                writer.writerow([
                    'Tipo de Recurso',
                    'Nombre del Recurso',
                    'Nombre de la Alarma',
                    'Métrica',
                    'Umbral',
                    'Comparación',
                    'Períodos de Evaluación',
                    'Período (minutos)',
                    'Estadística',
                    'Estado',
                    'Correos'
                ])
                
                for alarm in alarms:
                    writer.writerow([
                        alarm.get('resource_type', 'N/A'),
                        alarm.get('resource_name', 'N/A'),
                        alarm.get('alarm_name', 'N/A'),
                        alarm.get('metric', 'N/A'),
                        alarm.get('threshold', 'N/A'),
                        alarm.get('comparison', 'N/A'),
                        alarm.get('evaluation_periods', 'N/A'),
                        alarm.get('period_minutes', 'N/A'),
                        alarm.get('statistic', 'N/A'),
                        alarm.get('status', 'N/A'),
                        ', '.join(emails)
                    ])
                
                writer.writerow([])
                
                # Sección de alarmas omitidas (si hay)
                if skipped_alarms:
                    writer.writerow(['ALARMAS OMITIDAS (SIN DATOS RECIENTES)'])
                    writer.writerow([
                        'Tipo de Recurso',
                        'Nombre del Recurso',
                        'Alarma que se omitió',
                        'Métrica',
                        'Razón'
                    ])
                    
                    for alarm in skipped_alarms:
                        writer.writerow([
                            alarm.get('resource_type', 'N/A'),
                            alarm.get('resource_name', 'N/A'),
                            alarm.get('alarm_name', 'N/A'),
                            alarm.get('metric', 'N/A'),
                            alarm.get('reason', 'N/A')
                        ])
                    
                    writer.writerow([])
                
                # Sección de presupuestos
                writer.writerow(['PRESUPUESTOS (BUDGETS)'])
                writer.writerow([
                    'Nombre del Presupuesto',
                    'Tipo',
                    'Monto (USD)',
                    'Umbrales de Alerta (%)',
                    'Estado',
                    'Correos'
                ])
                
                for budget in budgets:
                    thresholds_str = ', '.join([f"{t}%" for t in budget.get('thresholds', [])])
                    writer.writerow([
                        budget.get('budget_name', 'N/A'),
                        budget.get('budget_type', 'N/A'),
                        f"${budget.get('amount', 0):.2f}",
                        thresholds_str,
                        budget.get('status', 'N/A'),
                        ', '.join(emails)
                    ])
                
                writer.writerow([])
                
                # Resumen
                writer.writerow(['RESUMEN'])
                writer.writerow(['Total de alarmas CloudWatch:', len(alarms)])
                if skipped_alarms:
                    writer.writerow(['Alarmas omitidas (sin datos):', len(skipped_alarms)])
                writer.writerow(['Total de presupuestos:', len(budgets)])
                writer.writerow(['Total de correos suscritos:', len(emails)])
                
            logger.info(f"Reporte generado exitosamente: {self.filename}")
            return self.filename
            
        except Exception as e:
            logger.error(f"Error generando reporte: {e}")
            raise
    
    def generate_summary(self, 
                        alarms: List[Dict[str, Any]], 
                        budgets: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Genera un resumen de los recursos creados
        
        Args:
            alarms: Lista de alarmas creadas
            budgets: Lista de presupuestos creados
            
        Returns:
            Diccionario con estadísticas
        """
        summary = {
            'total_alarms': len(alarms),
            'new_alarms': len([a for a in alarms if a.get('status') == 'Created']),
            'existing_alarms': len([a for a in alarms if a.get('status') == 'Existing']),
            'total_budgets': len(budgets),
            'new_budgets': len([b for b in budgets if b.get('status') == 'Created']),
            'existing_budgets': len([b for b in budgets if b.get('status') == 'Existing'])
        }
        
        # Contar por tipo de recurso
        resource_types = {}
        for alarm in alarms:
            rtype = alarm.get('resource_type', 'Unknown')
            resource_types[rtype] = resource_types.get(rtype, 0) + 1
        
        summary['alarms_by_type'] = resource_types
        
        return summary

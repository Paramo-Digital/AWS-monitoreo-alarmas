"""
Gestor de presupuestos (Budgets) de AWS
"""
import logging
from typing import List, Dict, Any
from botocore.exceptions import ClientError
import config

logger = logging.getLogger(__name__)


def round_to_next_multiple_of_5(value: float) -> float:
    """
    Redondea un valor al siguiente múltiplo de 5
    
    Args:
        value: Valor a redondear
        
    Returns:
        Valor redondeado al siguiente múltiplo de 5
    """
    import math
    return math.ceil(value / 5.0) * 5.0


class BudgetManager:
    """Gestiona presupuestos y alertas de AWS Budgets"""
    
    def __init__(self, client_manager, sns_topic_arn: str):
        """
        Inicializa el gestor de presupuestos
        
        Args:
            client_manager: Instancia de AWSClientManager
            sns_topic_arn: ARN del topic SNS para notificaciones
        """
        self.client_manager = client_manager
        self.budgets = client_manager.get_client('budgets')
        self.sns_topic_arn = sns_topic_arn
        self.account_id = client_manager.get_account_id()
        self.created_budgets = []
        
    def create_budgets(self, total_monthly_cost: float, top_services: List[Dict[str, float]], 
                       total_budget: float = None):
        """
        Crea presupuestos para el costo total y los servicios principales.
        
        IMPORTANTE: Los presupuestos son globales (a nivel de cuenta AWS), no por región.
        Si ya existen, simplemente se marcan como existentes sin recrearse.
        
        Args:
            total_monthly_cost: Costo mensual total estimado de los últimos 30 días
            top_services: Lista de servicios con mayor costo
            total_budget: Presupuesto total específico (opcional). Si no se especifica,
                         se calcula automáticamente
        """
        logger.info("Verificando/creando presupuestos...")
        logger.info("NOTA: Los presupuestos son globales (no por región) - se crean una sola vez por cuenta AWS")
        
        # Crear presupuesto general
        if total_monthly_cost > 0 or total_budget:
            self._create_total_budget(total_monthly_cost, total_budget)
        else:
            logger.warning("Costo mensual es 0 y no se especificó --total-budget, no se creará presupuesto general")
        
        # Crear presupuestos para servicios específicos
        # Solo crear budgets para servicios que superen $5 USD
        minimum_service_cost = 5.0
        for service_info in top_services:
            service_name = service_info['service']
            service_cost = service_info['monthly_cost_estimate']
            
            if service_cost >= minimum_service_cost:
                self._create_service_budget(service_name, service_cost)
            else:
                logger.debug(f"Omitiendo presupuesto para {service_name}: costo ${service_cost:.2f} < ${minimum_service_cost:.2f}")
        
        logger.info(f"Total de presupuestos creados: {len(self.created_budgets)}")
    
    def _create_total_budget(self, monthly_cost: float, total_budget: float = None):
        """
        Crea presupuesto para el costo total de la cuenta
        
        Args:
            monthly_cost: Costo mensual estimado de los últimos 30 días
            total_budget: Presupuesto total específico (opcional)
        """
        budget_name = f"ParamoAutoMonitor-Total-Budget"
        
        # Determinar el monto del budget
        if total_budget is not None:
            # Usar el valor especificado por el usuario
            budget_amount = total_budget
            logger.info(f"Usando presupuesto total especificado: ${budget_amount:.2f}")
        else:
            # Calcular automáticamente: costo actual + 10 USD, redondeado al siguiente múltiplo de 5
            minimum_margin = 10.0
            budget_amount = round_to_next_multiple_of_5(monthly_cost + minimum_margin)
            logger.info(f"Presupuesto calculado automáticamente: ${monthly_cost:.2f} + ${minimum_margin:.2f} = ${budget_amount:.2f}")
        
        # Verificar si ya existe
        if self._budget_exists(budget_name):
            logger.info(f"Presupuesto ya existe: {budget_name}")
            self.created_budgets.append({
                'budget_name': budget_name,
                'budget_type': 'Total Account',
                'amount': budget_amount,
                'status': 'Existing'
            })
            return
        
        try:
            # Crear presupuesto
            budget = {
                'BudgetName': budget_name,
                'BudgetLimit': {
                    'Amount': str(budget_amount),
                    'Unit': 'USD'
                },
                'TimeUnit': 'MONTHLY',
                'BudgetType': 'COST',
                'CostFilters': {},
                'CostTypes': {
                    'IncludeTax': True,
                    'IncludeSubscription': True,
                    'UseBlended': False,
                    'IncludeRefund': False,
                    'IncludeCredit': False,
                    'IncludeUpfront': True,
                    'IncludeRecurring': True,
                    'IncludeOtherSubscription': True,
                    'IncludeSupport': True,
                    'IncludeDiscount': True,
                    'UseAmortized': False
                }
            }
            
            # Crear notificaciones para cada umbral
            notifications = self._create_notifications(budget_amount)
            
            self.budgets.create_budget(
                AccountId=self.account_id,
                Budget=budget,
                NotificationsWithSubscribers=notifications
            )
            
            logger.info(f"Presupuesto creado: {budget_name} (${budget_amount:.2f})")
            
            self.created_budgets.append({
                'budget_name': budget_name,
                'budget_type': 'Total Account',
                'amount': budget_amount,
                'thresholds': config.BUDGET_THRESHOLDS,
                'status': 'Created'
            })
            
        except ClientError as e:
            logger.error(f"Error creando presupuesto total: {e}")
    
    def _create_service_budget(self, service_name: str, service_cost: float):
        """
        Crea presupuesto para un servicio específico
        
        Args:
            service_name: Nombre del servicio AWS
            service_cost: Costo mensual estimado del servicio (se redondeará al siguiente múltiplo de 5)
        """
        # Redondear al siguiente múltiplo de 5
        budget_amount = round_to_next_multiple_of_5(service_cost)
        logger.debug(f"Costo de {service_name}: ${service_cost:.2f} -> Budget: ${budget_amount:.2f}")
        
        # Limpiar nombre del servicio para usarlo en el nombre del budget
        clean_service_name = service_name.replace(' ', '-').replace('/', '-')
        budget_name = f"ParamoAutoMonitor-{clean_service_name}-Budget"
        
        # Limitar longitud del nombre (máximo 100 caracteres)
        if len(budget_name) > 100:
            budget_name = budget_name[:100]
        
        # Verificar si ya existe
        if self._budget_exists(budget_name):
            logger.info(f"Presupuesto ya existe: {budget_name}")
            self.created_budgets.append({
                'budget_name': budget_name,
                'budget_type': f'Service: {service_name}',
                'amount': budget_amount,
                'status': 'Existing'
            })
            return
        
        try:
            # Crear presupuesto con filtro de servicio
            budget = {
                'BudgetName': budget_name,
                'BudgetLimit': {
                    'Amount': str(budget_amount),
                    'Unit': 'USD'
                },
                'TimeUnit': 'MONTHLY',
                'BudgetType': 'COST',
                'CostFilters': {
                    'Service': [service_name]
                },
                'CostTypes': {
                    'IncludeTax': True,
                    'IncludeSubscription': True,
                    'UseBlended': False,
                    'IncludeRefund': False,
                    'IncludeCredit': False,
                    'IncludeUpfront': True,
                    'IncludeRecurring': True,
                    'IncludeOtherSubscription': True,
                    'IncludeSupport': True,
                    'IncludeDiscount': True,
                    'UseAmortized': False
                }
            }
            
            # Crear notificaciones
            notifications = self._create_notifications(budget_amount)
            
            self.budgets.create_budget(
                AccountId=self.account_id,
                Budget=budget,
                NotificationsWithSubscribers=notifications
            )
            
            logger.info(f"Presupuesto creado: {budget_name} (${budget_amount:.2f})")
            
            self.created_budgets.append({
                'budget_name': budget_name,
                'budget_type': f'Service: {service_name}',
                'amount': budget_amount,
                'thresholds': config.BUDGET_THRESHOLDS,
                'status': 'Created'
            })
            
        except ClientError as e:
            logger.error(f"Error creando presupuesto para {service_name}: {e}")
    
    def _create_notifications(self, budget_amount: float) -> List[Dict]:
        """
        Crea notificaciones para los umbrales configurados
        
        Args:
            budget_amount: Monto del presupuesto
            
        Returns:
            Lista de notificaciones con suscriptores
        """
        notifications = []
        
        for threshold in config.BUDGET_THRESHOLDS:
            notification = {
                'Notification': {
                    'NotificationType': 'ACTUAL',
                    'ComparisonOperator': 'GREATER_THAN',
                    'Threshold': threshold,
                    'ThresholdType': 'PERCENTAGE',
                    'NotificationState': 'ALARM'
                },
                'Subscribers': [
                    {
                        'SubscriptionType': 'SNS',
                        'Address': self.sns_topic_arn
                    }
                ]
            }
            notifications.append(notification)
        
        return notifications
    
    def _budget_exists(self, budget_name: str) -> bool:
        """
        Verifica si un presupuesto ya existe
        
        Args:
            budget_name: Nombre del presupuesto
            
        Returns:
            True si existe, False si no
        """
        try:
            # Intentar obtener el presupuesto
            self.budgets.describe_budget(
                AccountId=self.account_id,
                BudgetName=budget_name
            )
            return True
        except ClientError as e:
            if e.response['Error']['Code'] == 'NotFoundException':
                return False
            else:
                logger.error(f"Error verificando presupuesto {budget_name}: {e}")
                return False
    
    def _check_active_regions(self, current_region: str) -> List[str]:
        """
        Verifica si hay regiones activas (con archivos CSV) además de la región actual.
        Los presupuestos son globales, así que solo deben eliminarse si no hay otras regiones activas.
        
        Args:
            current_region: Región actual que se está limpiando
            
        Returns:
            Lista de regiones activas diferentes a la actual
        """
        import os
        import glob
        
        active_regions = []
        accounts_dir = "accounts"
        
        if not os.path.exists(accounts_dir):
            return active_regions
        
        # Buscar archivos CSV con el patrón monitoring-{account_id}-{region}.csv
        csv_pattern = os.path.join(accounts_dir, "**", f"monitoring-{self.account_id}-*.csv")
        csv_files = glob.glob(csv_pattern, recursive=True)
        
        for csv_file in csv_files:
            # Extraer región del nombre del archivo: monitoring-{account_id}-{region}.csv
            filename = os.path.basename(csv_file)
            parts = filename.replace('.csv', '').split('-')
            if len(parts) >= 3:
                # El último elemento es la región (puede tener guiones, ej: us-east-1)
                # Reconstruir la región desde el tercer elemento en adelante
                region = '-'.join(parts[2:])
                if region != current_region:
                    active_regions.append(region)
                    logger.info(f"Región activa detectada: {region}")
        
        return active_regions
    
    def delete_all_monitoring_budgets(self, current_region: str = None) -> int:
        """
        Elimina TODOS los presupuestos creados por este script de monitoreo.
        
        IMPORTANTE: Los presupuestos son globales (a nivel de cuenta AWS), no por región.
        Solo se eliminan si no hay otras regiones activas con archivos CSV.
        
        Args:
            current_region: Región actual que se está limpiando. Si se proporciona,
                          verifica si hay otras regiones activas antes de eliminar.
        
        Returns:
            Número de presupuestos eliminados
        """
        logger.info("Verificando presupuestos de monitoreo...")
        deleted_count = 0
        
        # Verificar si hay otras regiones activas
        if current_region:
            active_regions = self._check_active_regions(current_region)
            if active_regions:
                logger.warning(f"⚠️  Los presupuestos NO se eliminarán porque hay regiones activas: {', '.join(active_regions)}")
                logger.warning("   Los presupuestos son globales (no por región) y serán eliminados solo cuando")
                logger.warning("   se haga cleanup de la última región activa.")
                return 0
            else:
                logger.info("No hay otras regiones activas, procediendo a eliminar presupuestos...")
        
        try:
            # Obtener todos los presupuestos
            response = self.budgets.describe_budgets(AccountId=self.account_id)
            all_budgets = response.get('Budgets', [])
            
            # Filtrar presupuestos creados por este script (prefijo ParamoAutoMonitor-)
            our_budgets = [b for b in all_budgets if b['BudgetName'].startswith('ParamoAutoMonitor-')]
            
            if not our_budgets:
                logger.info("No se encontraron presupuestos de monitoreo para eliminar")
                return 0
            
            # Eliminar cada presupuesto
            for budget in our_budgets:
                budget_name = budget['BudgetName']
                try:
                    self.budgets.delete_budget(
                        AccountId=self.account_id,
                        BudgetName=budget_name
                    )
                    deleted_count += 1
                    logger.info(f"Presupuesto eliminado: {budget_name}")
                except ClientError as e:
                    logger.error(f"Error eliminando presupuesto {budget_name}: {e}")
            
            logger.info(f"Total de presupuestos eliminados: {deleted_count}")
            return deleted_count
            
        except ClientError as e:
            logger.error(f"Error eliminando presupuestos de monitoreo: {e}")
            return deleted_count
    
    def cleanup_orphaned_budgets(self):
        """
        Elimina presupuestos huérfanos creados por versiones anteriores
        """
        logger.info("Buscando presupuestos huérfanos...")
        
        try:
            response = self.budgets.describe_budgets(AccountId=self.account_id)
            
            orphaned_count = 0
            for budget in response.get('Budgets', []):
                budget_name = budget['BudgetName']
                
                # Solo considerar budgets creados por este script
                if budget_name.startswith('ParamoAutoMonitor-'):
                    # Aquí podrías implementar lógica adicional para determinar
                    # si un budget es huérfano (por ejemplo, si el servicio ya no aparece en top_services)
                    # Por ahora, solo los listamos
                    logger.debug(f"Budget existente: {budget_name}")
            
            logger.info(f"Presupuestos huérfanos eliminados: {orphaned_count}")
            
        except ClientError as e:
            logger.error(f"Error en limpieza de presupuestos: {e}")
    
    def get_created_budgets(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de presupuestos creados
        
        Returns:
            Lista de presupuestos creados
        """
        return self.created_budgets

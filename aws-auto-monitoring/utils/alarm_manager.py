"""
Gestor de alarmas de CloudWatch
"""
import logging
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError
from datetime import datetime, timedelta
import config

logger = logging.getLogger(__name__)


class AlarmManager:
    """Gestiona alarmas de CloudWatch"""
    
    def __init__(self, client_manager, sns_topic_arn: str):
        """
        Inicializa el gestor de alarmas
        
        Args:
            client_manager: Instancia de AWSClientManager
            sns_topic_arn: ARN del topic SNS para notificaciones
        """
        self.client_manager = client_manager
        self.cloudwatch = client_manager.get_client('cloudwatch')
        self.sns_topic_arn = sns_topic_arn
        self.created_alarms = []
        self.skipped_alarms = []
        
    def create_alarms_for_resources(self, resources: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        Crea alarmas para todos los recursos detectados
        
        Args:
            resources: Diccionario de recursos por tipo
            
        Returns:
            Lista de alarmas creadas con sus detalles
        """
        logger.info("Iniciando creación de alarmas...")
        
        for resource_type, resource_list in resources.items():
            if not resource_list:
                continue
            
            alarm_configs = config.ALARM_CONFIGS.get(resource_type, {}).get('metrics', [])
            
            if not alarm_configs:
                logger.warning(f"No hay configuración de alarmas para {resource_type}")
                continue
            
            for resource in resource_list:
                for metric_config in alarm_configs:
                    self._create_alarm(resource_type, resource, metric_config)
        
        logger.info(f"Total de alarmas creadas: {len(self.created_alarms)}")
        if self.skipped_alarms:
            logger.info(f"Alarmas omitidas (sin datos recientes): {len(self.skipped_alarms)}")
        return self.created_alarms
    
    def _create_alarm(self, resource_type: str, resource: Dict[str, Any], metric_config: Dict[str, Any]):
        """
        Crea una alarma específica para un recurso
        
        Args:
            resource_type: Tipo de recurso (EC2, RDS, etc.)
            resource: Información del recurso
            metric_config: Configuración de la métrica
        """
        alarm_name = self._generate_alarm_name(resource_type, resource, metric_config['name'])
        
        # Verificar si la alarma ya existe
        if self._alarm_exists(alarm_name):
            logger.info(f"Alarma ya existe: {alarm_name}")
            # Agregar a la lista de alarmas existentes
            self.created_alarms.append({
                'resource_name': resource['name'],
                'resource_type': resource_type,
                'alarm_name': alarm_name,
                'metric': metric_config['name'],
                'threshold': metric_config['threshold'],
                'status': 'Existing'
            })
            return
        
        # Preparar dimensiones según el tipo de recurso
        dimensions = self._get_dimensions(resource_type, resource)
        
        if not dimensions:
            logger.warning(f"No se pudieron obtener dimensiones para {resource['name']}")
            return
        
        # Verificar si la métrica tiene datos recientes (solo para métricas opcionales)
        if metric_config.get('check_data_availability', False):
            namespace = self._get_namespace(resource_type)
            has_data = self._check_metric_data_availability(
                namespace, 
                metric_config['name'], 
                dimensions,
                days_back=7
            )
            
            if not has_data:
                logger.warning(f"Omitiendo alarma {alarm_name}: sin datos en los últimos 7 días")
                self.skipped_alarms.append({
                    'resource_name': resource['name'],
                    'resource_type': resource_type,
                    'alarm_name': alarm_name,
                    'metric': metric_config['name'],
                    'reason': 'No data available in last 7 days'
                })
                return
        
        # Preparar parámetros de la alarma
        alarm_params = {
            'AlarmName': alarm_name,
            'ComparisonOperator': metric_config['comparison'],
            'EvaluationPeriods': metric_config['evaluation_periods'],
            'MetricName': metric_config['name'],
            'Namespace': self._get_namespace(resource_type),
            'Period': metric_config['periods'] * 60,  # Convertir a segundos
            'Statistic': metric_config['statistic'],
            'Threshold': metric_config['threshold'],
            'ActionsEnabled': True,
            'AlarmActions': [self.sns_topic_arn],
            'AlarmDescription': f'Auto-generated alarm for {resource_type} {resource["name"]}',
            'Dimensions': dimensions,
            'TreatMissingData': 'notBreaching',  # No alertar cuando no hay datos
            'Tags': [
                {'Key': config.MONITORING_TAG_KEY, 'Value': config.MONITORING_TAG_VALUE},
                {'Key': config.PARTNER_TAG_KEY, 'Value': config.PARTNER_TAG_VALUE},
                {'Key': 'ResourceType', 'Value': resource_type},
                {'Key': 'ResourceName', 'Value': resource['name']}
            ]
        }
        
        try:
            self.cloudwatch.put_metric_alarm(**alarm_params)
            logger.info(f"Alarma creada: {alarm_name}")
            
            self.created_alarms.append({
                'resource_name': resource['name'],
                'resource_type': resource_type,
                'alarm_name': alarm_name,
                'metric': metric_config['name'],
                'threshold': metric_config['threshold'],
                'comparison': metric_config['comparison'],
                'evaluation_periods': metric_config['evaluation_periods'],
                'period_minutes': metric_config['periods'],
                'statistic': metric_config['statistic'],
                'status': 'Created'
            })
        except ClientError as e:
            logger.error(f"Error creando alarma {alarm_name}: {e}")
    
    def _generate_alarm_name(self, resource_type: str, resource: Dict[str, Any], metric_name: str) -> str:
        """
        Genera un nombre único para la alarma
        
        Args:
            resource_type: Tipo de recurso
            resource: Información del recurso
            metric_name: Nombre de la métrica
            
        Returns:
            Nombre de la alarma
        """
        resource_id = resource['id'].replace('/', '-').replace(':', '-')
        return f"ParamoAutoMonitor-{resource_type}-{resource_id}-{metric_name}"
    
    def _alarm_exists(self, alarm_name: str) -> bool:
        """
        Verifica si una alarma ya existe
        
        Args:
            alarm_name: Nombre de la alarma
            
        Returns:
            True si existe, False si no
        """
        try:
            response = self.cloudwatch.describe_alarms(AlarmNames=[alarm_name])
            return len(response.get('MetricAlarms', [])) > 0
        except ClientError as e:
            logger.error(f"Error verificando alarma {alarm_name}: {e}")
            return False
    
    def _get_dimensions(self, resource_type: str, resource: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Obtiene las dimensiones para la métrica según el tipo de recurso
        
        Args:
            resource_type: Tipo de recurso
            resource: Información del recurso
            
        Returns:
            Lista de dimensiones
        """
        dimension_map = {
            'EC2': [{'Name': 'InstanceId', 'Value': resource['id']}],
            'RDS': [{'Name': 'DBInstanceIdentifier', 'Value': resource['id']}],
            'Lambda': [{'Name': 'FunctionName', 'Value': resource['id']}],
            'ELB': [{'Name': 'LoadBalancerName', 'Value': resource['id']}],
            'ALB': [{'Name': 'LoadBalancer', 'Value': self._extract_alb_dimension(resource.get('arn', ''))}],
            'DynamoDB': [{'Name': 'TableName', 'Value': resource['id']}],
            'ECS': [{'Name': 'ClusterName', 'Value': resource['id']}]
        }
        
        return dimension_map.get(resource_type, [])
    
    def _extract_alb_dimension(self, arn: str) -> str:
        """
        Extrae la dimensión del ALB desde el ARN
        
        Args:
            arn: ARN del load balancer
            
        Returns:
            Dimensión formateada
        """
        # ARN format: arn:aws:elasticloadbalancing:region:account:loadbalancer/app/name/id
        if not arn:
            return ''
        
        parts = arn.split(':')
        if len(parts) >= 6:
            # Extraer la parte después de loadbalancer/
            lb_part = parts[5].replace('loadbalancer/', '')
            return lb_part
        
        return ''
    
    def _get_namespace(self, resource_type: str) -> str:
        """
        Obtiene el namespace de CloudWatch para el tipo de recurso
        
        Args:
            resource_type: Tipo de recurso
            
        Returns:
            Namespace de CloudWatch
        """
        namespace_map = {
            'EC2': 'AWS/EC2',
            'RDS': 'AWS/RDS',
            'Lambda': 'AWS/Lambda',
            'ELB': 'AWS/ELB',
            'ALB': 'AWS/ApplicationELB',
            'DynamoDB': 'AWS/DynamoDB',
            'ECS': 'AWS/ECS'
        }
        
        return namespace_map.get(resource_type, 'AWS/Unknown')
    
    def cleanup_orphaned_alarms(self, current_resources: Dict[str, List[Dict[str, Any]]]):
        """
        Elimina alarmas huérfanas (recursos que ya no existen)
        
        Args:
            current_resources: Recursos actuales en la cuenta
        """
        logger.info("Buscando alarmas huérfanas...")
        
        try:
            # Obtener todas las alarmas con nuestro tag
            all_alarms = []
            paginator = self.cloudwatch.get_paginator('describe_alarms')
            
            for page in paginator.paginate():
                all_alarms.extend(page.get('MetricAlarms', []))
            
            # Filtrar alarmas creadas por este script
            our_alarms = [a for a in all_alarms if a['AlarmName'].startswith('ParamoAutoMonitor-')]
            
            # Crear set de IDs de recursos actuales
            current_resource_ids = set()
            for resource_type, resources in current_resources.items():
                for resource in resources:
                    current_resource_ids.add(resource['id'])
            
            # Buscar alarmas huérfanas
            orphaned_count = 0
            for alarm in our_alarms:
                # Extraer ID del recurso del nombre de la alarma
                # Format: ParamoAutoMonitor-{type}-{id}-{metric}
                alarm_parts = alarm['AlarmName'].split('-')
                if len(alarm_parts) >= 4:
                    resource_id = '-'.join(alarm_parts[2:-1])  # ID puede contener guiones
                    
                    # Verificar si el recurso aún existe
                    if resource_id not in current_resource_ids:
                        try:
                            self.cloudwatch.delete_alarms(AlarmNames=[alarm['AlarmName']])
                            logger.info(f"Alarma huérfana eliminada: {alarm['AlarmName']}")
                            orphaned_count += 1
                        except ClientError as e:
                            logger.error(f"Error eliminando alarma {alarm['AlarmName']}: {e}")
            
            logger.info(f"Total de alarmas huérfanas eliminadas: {orphaned_count}")
            
        except ClientError as e:
            logger.error(f"Error en limpieza de alarmas huérfanas: {e}")
    
    def delete_all_monitoring_alarms(self) -> int:
        """
        Elimina TODAS las alarmas creadas por este script de monitoreo
        
        Returns:
            Número de alarmas eliminadas
        """
        logger.info("Eliminando todas las alarmas de monitoreo...")
        deleted_count = 0
        
        try:
            # Obtener todas las alarmas
            all_alarms = []
            paginator = self.cloudwatch.get_paginator('describe_alarms')
            
            for page in paginator.paginate():
                all_alarms.extend(page.get('MetricAlarms', []))
            
            # Filtrar alarmas creadas por este script (prefijo ParamoAutoMonitor-)
            our_alarms = [a for a in all_alarms if a['AlarmName'].startswith('ParamoAutoMonitor-')]
            
            if not our_alarms:
                logger.info("No se encontraron alarmas de monitoreo para eliminar")
                return 0
            
            # Eliminar alarmas en lotes de 100 (límite de AWS)
            alarm_names = [a['AlarmName'] for a in our_alarms]
            batch_size = 100
            
            for i in range(0, len(alarm_names), batch_size):
                batch = alarm_names[i:i+batch_size]
                try:
                    self.cloudwatch.delete_alarms(AlarmNames=batch)
                    deleted_count += len(batch)
                    logger.info(f"Eliminadas {len(batch)} alarmas")
                except ClientError as e:
                    logger.error(f"Error eliminando lote de alarmas: {e}")
            
            logger.info(f"Total de alarmas eliminadas: {deleted_count}")
            return deleted_count
            
        except ClientError as e:
            logger.error(f"Error eliminando alarmas de monitoreo: {e}")
            return deleted_count
    
    def get_created_alarms(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de alarmas creadas
        
        Returns:
            Lista de alarmas creadas
        """
        return self.created_alarms    
    def get_skipped_alarms(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de alarmas omitidas por falta de datos
        
        Returns:
            Lista de alarmas omitidas
        """
        return self.skipped_alarms
    
    def _check_metric_data_availability(self, namespace: str, metric_name: str, 
                                       dimensions: List[Dict[str, str]], days_back: int = 7) -> bool:
        """
        Verifica si una métrica tiene datos disponibles en los últimos N días
        
        Args:
            namespace: Namespace de CloudWatch (ej: 'AWS/Lambda')
            metric_name: Nombre de la métrica (ej: 'Invocations')
            dimensions: Dimensiones de la métrica
            days_back: Número de días hacia atrás para verificar
            
        Returns:
            True si hay datos disponibles, False si no
        """
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days_back)
            
            # Intentar obtener estadísticas de la métrica
            response = self.cloudwatch.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=dimensions,
                StartTime=start_time,
                EndTime=end_time,
                Period=3600,  # 1 hora
                Statistics=['SampleCount']
            )
            
            datapoints = response.get('Datapoints', [])
            
            if datapoints:
                logger.debug(f"Métrica {metric_name} tiene {len(datapoints)} puntos de datos en los últimos {days_back} días")
                return True
            else:
                logger.debug(f"Métrica {metric_name} no tiene datos en los últimos {days_back} días")
                return False
                
        except ClientError as e:
            logger.warning(f"Error verificando disponibilidad de métrica {metric_name}: {e}")
            # En caso de error, asumimos que la métrica existe (comportamiento conservador)
            return True
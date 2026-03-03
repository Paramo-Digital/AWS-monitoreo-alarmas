"""
Scanner de recursos de AWS
"""
import logging
from typing import List, Dict, Any
from botocore.exceptions import ClientError
import config

logger = logging.getLogger(__name__)


class ResourceScanner:
    """Escanea recursos en la cuenta de AWS"""
    
    def __init__(self, client_manager):
        """
        Inicializa el scanner de recursos
        
        Args:
            client_manager: Instancia de AWSClientManager
        """
        self.client_manager = client_manager
        self.resources = {}
        
    def scan_all_resources(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Escanea todos los recursos soportados en la cuenta
        
        Returns:
            Diccionario con recursos por tipo
        """
        logger.info("Iniciando escaneo de recursos...")
        
        scanners = {
            'EC2': self._scan_ec2_instances,
            'RDS': self._scan_rds_instances,
            'Lambda': self._scan_lambda_functions,
            'ELB': self._scan_classic_load_balancers,
            'ALB': self._scan_application_load_balancers,
            'DynamoDB': self._scan_dynamodb_tables,
            'ECS': self._scan_ecs_clusters
        }
        
        for resource_type, scanner_func in scanners.items():
            try:
                self.resources[resource_type] = scanner_func()
                logger.info(f"{resource_type}: {len(self.resources[resource_type])} recursos encontrados")
            except Exception as e:
                logger.error(f"Error escaneando {resource_type}: {str(e)}")
                self.resources[resource_type] = []
        
        total = sum(len(v) for v in self.resources.values())
        logger.info(f"Escaneo completado. Total de recursos: {total}")
        
        return self.resources
    
    def _scan_ec2_instances(self) -> List[Dict[str, Any]]:
        """Escanea instancias EC2"""
        ec2 = self.client_manager.get_client('ec2')
        instances = []
        
        try:
            response = ec2.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['running']}]
            )
            
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    name = self._get_name_from_tags(instance.get('Tags', []))
                    instances.append({
                        'id': instance['InstanceId'],
                        'name': name or instance['InstanceId'],
                        'type': instance['InstanceType'],
                        'state': instance['State']['Name'],
                        'tags': instance.get('Tags', [])
                    })
        except ClientError as e:
            logger.error(f"Error obteniendo instancias EC2: {e}")
        
        return instances
    
    def _scan_rds_instances(self) -> List[Dict[str, Any]]:
        """Escanea instancias RDS"""
        rds = self.client_manager.get_client('rds')
        instances = []
        
        try:
            response = rds.describe_db_instances()
            
            for db in response['DBInstances']:
                instances.append({
                    'id': db['DBInstanceIdentifier'],
                    'name': db['DBInstanceIdentifier'],
                    'engine': db['Engine'],
                    'status': db['DBInstanceStatus'],
                    'class': db['DBInstanceClass']
                })
        except ClientError as e:
            logger.error(f"Error obteniendo instancias RDS: {e}")
        
        return instances
    
    def _scan_lambda_functions(self) -> List[Dict[str, Any]]:
        """Escanea funciones Lambda"""
        lambda_client = self.client_manager.get_client('lambda')
        functions = []
        
        try:
            paginator = lambda_client.get_paginator('list_functions')
            
            for page in paginator.paginate():
                for func in page['Functions']:
                    functions.append({
                        'id': func['FunctionName'],
                        'name': func['FunctionName'],
                        'runtime': func['Runtime'],
                        'memory': func['MemorySize'],
                        'timeout': func['Timeout']
                    })
        except ClientError as e:
            logger.error(f"Error obteniendo funciones Lambda: {e}")
        
        return functions
    
    def _scan_classic_load_balancers(self) -> List[Dict[str, Any]]:
        """Escanea Classic Load Balancers"""
        elb = self.client_manager.get_client('elb')
        load_balancers = []
        
        try:
            response = elb.describe_load_balancers()
            
            for lb in response['LoadBalancerDescriptions']:
                load_balancers.append({
                    'id': lb['LoadBalancerName'],
                    'name': lb['LoadBalancerName'],
                    'dns': lb['DNSName'],
                    'scheme': lb['Scheme']
                })
        except ClientError as e:
            logger.error(f"Error obteniendo Classic Load Balancers: {e}")
        
        return load_balancers
    
    def _scan_application_load_balancers(self) -> List[Dict[str, Any]]:
        """Escanea Application/Network Load Balancers"""
        elbv2 = self.client_manager.get_client('elbv2')
        load_balancers = []
        
        try:
            response = elbv2.describe_load_balancers()
            
            for lb in response['LoadBalancers']:
                # Extraer nombre del ARN
                lb_name = lb['LoadBalancerName']
                load_balancers.append({
                    'id': lb_name,
                    'name': lb_name,
                    'arn': lb['LoadBalancerArn'],
                    'dns': lb['DNSName'],
                    'type': lb['Type']
                })
        except ClientError as e:
            logger.error(f"Error obteniendo Application Load Balancers: {e}")
        
        return load_balancers
    
    def _scan_dynamodb_tables(self) -> List[Dict[str, Any]]:
        """Escanea tablas DynamoDB"""
        dynamodb = self.client_manager.get_client('dynamodb')
        tables = []
        
        try:
            response = dynamodb.list_tables()
            
            for table_name in response.get('TableNames', []):
                table_info = dynamodb.describe_table(TableName=table_name)
                tables.append({
                    'id': table_name,
                    'name': table_name,
                    'status': table_info['Table']['TableStatus'],
                    'item_count': table_info['Table'].get('ItemCount', 0)
                })
        except ClientError as e:
            logger.error(f"Error obteniendo tablas DynamoDB: {e}")
        
        return tables
    
    def _scan_ecs_clusters(self) -> List[Dict[str, Any]]:
        """Escanea clusters ECS"""
        ecs = self.client_manager.get_client('ecs')
        clusters = []
        
        try:
            cluster_arns = ecs.list_clusters()['clusterArns']
            
            if cluster_arns:
                cluster_details = ecs.describe_clusters(clusters=cluster_arns)
                
                for cluster in cluster_details['clusters']:
                    clusters.append({
                        'id': cluster['clusterName'],
                        'name': cluster['clusterName'],
                        'arn': cluster['clusterArn'],
                        'status': cluster['status'],
                        'running_tasks': cluster.get('runningTasksCount', 0)
                    })
        except ClientError as e:
            logger.error(f"Error obteniendo clusters ECS: {e}")
        
        return clusters
    
    def _get_name_from_tags(self, tags: List[Dict]) -> str:
        """
        Extrae el nombre de una lista de tags
        
        Args:
            tags: Lista de tags
            
        Returns:
            Nombre del recurso o cadena vacía
        """
        for tag in tags:
            if tag.get('Key') == 'Name':
                return tag.get('Value', '')
        return ''
    
    def check_if_previously_executed(self) -> bool:
        """
        Verifica si el script ya se ejecutó en esta cuenta
        
        Returns:
            True si ya se ejecutó, False si no
        """
        try:
            # Buscar SNS topic con el tag específico
            sns = self.client_manager.get_client('sns')
            topics = sns.list_topics()
            
            for topic in topics.get('Topics', []):
                topic_arn = topic['TopicArn']
                try:
                    tags = sns.list_tags_for_resource(ResourceArn=topic_arn)
                    for tag in tags.get('Tags', []):
                        if (tag['Key'] == config.MONITORING_TAG_KEY and 
                            tag['Value'] == config.MONITORING_TAG_VALUE):
                            logger.info(f"Encontrado topic previo: {topic_arn}")
                            return True
                except:
                    continue
            
            return False
        except Exception as e:
            logger.error(f"Error verificando ejecución previa: {e}")
            return False

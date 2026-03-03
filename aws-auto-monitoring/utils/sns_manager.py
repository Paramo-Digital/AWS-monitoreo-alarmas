"""
Gestor de SNS para notificaciones
"""
import logging
from typing import List, Optional
from botocore.exceptions import ClientError
import config

logger = logging.getLogger(__name__)


class SNSManager:
    """Gestiona topics y suscripciones SNS"""
    
    def __init__(self, client_manager):
        """
        Inicializa el gestor de SNS
        
        Args:
            client_manager: Instancia de AWSClientManager
        """
        self.client_manager = client_manager
        self.sns = client_manager.get_client('sns')
        self.topic_arn = None
        
    def get_or_create_topic(self, emails: List[str]) -> str:
        """
        Obtiene el topic SNS existente o crea uno nuevo
        
        Args:
            emails: Lista de correos electrónicos para suscribir
            
        Returns:
            ARN del topic SNS
        """
        account_id = self.client_manager.get_account_id()
        topic_name = f"ParamoAutoMonitoring-Alerts-{account_id}"
        
        # Verificar si existe un topic previo
        existing_topic = self._find_existing_topic()
        
        if existing_topic:
            logger.info(f"Usando topic existente: {existing_topic}")
            self.topic_arn = existing_topic
        else:
            # Crear nuevo topic
            logger.info(f"Creando nuevo topic SNS: {topic_name}")
            try:
                response = self.sns.create_topic(Name=topic_name)
                self.topic_arn = response['TopicArn']
                
                # Agregar tags
                self.sns.tag_resource(
                    ResourceArn=self.topic_arn,
                    Tags=[
                        {'Key': config.MONITORING_TAG_KEY, 'Value': config.MONITORING_TAG_VALUE},
                        {'Key': config.PARTNER_TAG_KEY, 'Value': config.PARTNER_TAG_VALUE},
                        {'Key': 'Name', 'Value': topic_name},
                        {'Key': 'Purpose', 'Value': 'Automated Monitoring Alerts'}
                    ]
                )
                logger.info(f"Topic creado: {self.topic_arn}")
            except ClientError as e:
                logger.error(f"Error creando topic SNS: {e}")
                raise
        
        # Gestionar suscripciones
        self._manage_subscriptions(emails)
        
        return self.topic_arn
    
    def _find_existing_topic(self) -> Optional[str]:
        """
        Busca un topic SNS existente creado por este script
        
        Returns:
            ARN del topic si existe, None si no
        """
        try:
            topics = self.sns.list_topics()
            
            for topic in topics.get('Topics', []):
                topic_arn = topic['TopicArn']
                try:
                    tags = self.sns.list_tags_for_resource(ResourceArn=topic_arn)
                    for tag in tags.get('Tags', []):
                        if (tag['Key'] == config.MONITORING_TAG_KEY and 
                            tag['Value'] == config.MONITORING_TAG_VALUE):
                            return topic_arn
                except ClientError:
                    continue
            
            return None
        except Exception as e:
            logger.error(f"Error buscando topic existente: {e}")
            return None
    
    def _manage_subscriptions(self, emails: List[str]):
        """
        Gestiona las suscripciones al topic
        
        Args:
            emails: Lista de correos electrónicos
        """
        if not self.topic_arn:
            logger.error("No hay topic ARN definido")
            return
        
        # Obtener suscripciones existentes
        existing_emails = self._get_existing_subscriptions()
        
        # Suscribir nuevos emails
        for email in emails:
            if email not in existing_emails:
                self._subscribe_email(email)
            else:
                logger.info(f"Email ya suscrito: {email}")
        
        # Opcional: eliminar suscripciones que ya no están en la lista
        # (comentado por defecto para no eliminar suscripciones manualmente agregadas)
        # self._cleanup_subscriptions(emails, existing_emails)
    
    def _get_existing_subscriptions(self) -> List[str]:
        """
        Obtiene la lista de emails ya suscritos
        
        Returns:
            Lista de emails suscritos
        """
        emails = []
        try:
            paginator = self.sns.get_paginator('list_subscriptions_by_topic')
            
            for page in paginator.paginate(TopicArn=self.topic_arn):
                for sub in page['Subscriptions']:
                    if sub['Protocol'] == 'email':
                        emails.append(sub['Endpoint'])
        except ClientError as e:
            logger.error(f"Error obteniendo suscripciones: {e}")
        
        return emails
    
    def _subscribe_email(self, email: str):
        """
        Suscribe un email al topic
        
        Args:
            email: Dirección de correo electrónico
        """
        try:
            self.sns.subscribe(
                TopicArn=self.topic_arn,
                Protocol='email',
                Endpoint=email
            )
            logger.info(f"Email suscrito: {email} (requiere confirmación)")
        except ClientError as e:
            logger.error(f"Error suscribiendo email {email}: {e}")
    
    def _cleanup_subscriptions(self, desired_emails: List[str], existing_emails: List[str]):
        """
        Elimina suscripciones que no están en la lista deseada
        
        Args:
            desired_emails: Lista de emails deseados
            existing_emails: Lista de emails existentes
        """
        emails_to_remove = set(existing_emails) - set(desired_emails)
        
        if not emails_to_remove:
            return
    
    def delete_monitoring_topic(self) -> bool:
        """
        Elimina el topic SNS de monitoreo y todas sus suscripciones
        
        Returns:
            True si se eliminó exitosamente, False en caso contrario
        """
        logger.info("Eliminando topic SNS de monitoreo...")
        
        # Buscar el topic existente
        topic_arn = self._find_existing_topic()
        
        if not topic_arn:
            logger.info("No se encontró topic de monitoreo para eliminar")
            return False
        
        try:
            # Obtener y eliminar todas las suscripciones primero
            paginator = self.sns.get_paginator('list_subscriptions_by_topic')
            subscription_count = 0
            
            for page in paginator.paginate(TopicArn=topic_arn):
                for sub in page['Subscriptions']:
                    try:
                        self.sns.unsubscribe(SubscriptionArn=sub['SubscriptionArn'])
                        subscription_count += 1
                        logger.debug(f"Suscripción eliminada: {sub['Endpoint']}")
                    except ClientError as e:
                        logger.warning(f"Error eliminando suscripción {sub['SubscriptionArn']}: {e}")
            
            logger.info(f"Eliminadas {subscription_count} suscripciones")
            
            # Eliminar el topic
            self.sns.delete_topic(TopicArn=topic_arn)
            logger.info(f"Topic SNS eliminado: {topic_arn}")
            return True
            
        except ClientError as e:
            logger.error(f"Error eliminando topic SNS: {e}")
            return False
        
        try:
            paginator = self.sns.get_paginator('list_subscriptions_by_topic')
            
            for page in paginator.paginate(TopicArn=self.topic_arn):
                for sub in page['Subscriptions']:
                    if sub['Protocol'] == 'email' and sub['Endpoint'] in emails_to_remove:
                        self.sns.unsubscribe(SubscriptionArn=sub['SubscriptionArn'])
                        logger.info(f"Suscripción eliminada: {sub['Endpoint']}")
        except ClientError as e:
            logger.error(f"Error eliminando suscripciones: {e}")
    
    def get_topic_arn(self) -> Optional[str]:
        """
        Obtiene el ARN del topic actual
        
        Returns:
            ARN del topic o None
        """
        return self.topic_arn

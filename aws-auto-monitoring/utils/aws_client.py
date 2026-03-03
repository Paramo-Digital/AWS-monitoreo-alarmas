"""
Gestión centralizada de clientes de AWS boto3
"""
import boto3
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class AWSClientManager:
    """Gestor centralizado de clientes AWS"""
    
    def __init__(self, region: Optional[str] = None, profile: Optional[str] = None):
        """
        Inicializa el gestor de clientes AWS
        
        Args:
            region: Región de AWS (None para usar la predeterminada)
            profile: Perfil de AWS CLI (None para usar el predeterminado)
        """
        self.region = region
        self.profile = profile
        self.session = self._create_session()
        self._clients: Dict[str, any] = {}
        self.account_id = None
        
    def _create_session(self):
        """Crea una sesión de boto3"""
        kwargs = {}
        if self.region:
            kwargs['region_name'] = self.region
        if self.profile:
            kwargs['profile_name'] = self.profile
        return boto3.Session(**kwargs)
    
    def get_client(self, service: str):
        """
        Obtiene un cliente de boto3 para un servicio específico
        
        Args:
            service: Nombre del servicio AWS (ej: 'ec2', 's3', 'cloudwatch')
            
        Returns:
            Cliente de boto3 para el servicio especificado
        """
        if service not in self._clients:
            self._clients[service] = self.session.client(service)
            logger.debug(f"Cliente creado para servicio: {service}")
        return self._clients[service]
    
    def get_account_id(self) -> str:
        """
        Obtiene el ID de la cuenta AWS actual
        
        Returns:
            ID de cuenta AWS
        """
        if not self.account_id:
            sts = self.get_client('sts')
            self.account_id = sts.get_caller_identity()['Account']
            logger.info(f"Account ID: {self.account_id}")
        return self.account_id
    
    def get_region(self) -> str:
        """
        Obtiene la región actual
        
        Returns:
            Región de AWS
        """
        if not self.region:
            self.region = self.session.region_name
        return self.region

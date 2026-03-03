"""
Analizador de costos de AWS
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from botocore.exceptions import ClientError
import config

logger = logging.getLogger(__name__)


class CostAnalyzer:
    """Analiza costos de la cuenta AWS"""
    
    def __init__(self, client_manager):
        """
        Inicializa el analizador de costos
        
        Args:
            client_manager: Instancia de AWSClientManager
        """
        self.client_manager = client_manager
        self.ce = client_manager.get_client('ce')  # Cost Explorer
        
    def analyze_costs(self) -> Tuple[float, List[Dict[str, float]]]:
        """
        Analiza los costos totales y por servicio
        
        Returns:
            Tupla con (costo_total_mensual_estimado, top_servicios)
        """
        logger.info("Analizando costos de la cuenta...")
        
        # Calcular fechas
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=config.COST_ANALYSIS_DAYS)
        
        # Obtener costos totales
        total_cost = self._get_total_cost(start_date, end_date)
        
        # Estimar costo mensual (proyección basada en los últimos N días)
        days_analyzed = (end_date - start_date).days
        monthly_cost_estimate = (total_cost / days_analyzed) * 30 if days_analyzed > 0 else 0
        
        logger.info(f"Costo en últimos {days_analyzed} días: ${total_cost:.2f}")
        logger.info(f"Costo mensual estimado: ${monthly_cost_estimate:.2f}")
        
        # Obtener top servicios por costo
        top_services = self._get_top_services_by_cost(start_date, end_date)
        
        return monthly_cost_estimate, top_services
    
    def _get_total_cost(self, start_date, end_date) -> float:
        """
        Obtiene el costo total en un período
        
        Args:
            start_date: Fecha de inicio
            end_date: Fecha de fin
            
        Returns:
            Costo total en USD
        """
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Granularity='MONTHLY',
                Metrics=['UnblendedCost']
            )
            
            total = 0.0
            for result in response.get('ResultsByTime', []):
                amount = result.get('Total', {}).get('UnblendedCost', {}).get('Amount', '0')
                total += float(amount)
            
            return total
        except ClientError as e:
            logger.error(f"Error obteniendo costo total: {e}")
            # Si Cost Explorer no está habilitado, retornar un valor por defecto
            logger.warning("Cost Explorer puede no estar habilitado. Usando valor por defecto.")
            return 100.0  # Valor por defecto
    
    def _get_top_services_by_cost(self, start_date, end_date) -> List[Dict[str, float]]:
        """
        Obtiene los servicios que más cuestan
        
        Args:
            start_date: Fecha de inicio
            end_date: Fecha de fin
            
        Returns:
            Lista de diccionarios con servicio y costo mensual estimado
        """
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Granularity='MONTHLY',
                Metrics=['UnblendedCost'],
                GroupBy=[
                    {
                        'Type': 'DIMENSION',
                        'Key': 'SERVICE'
                    }
                ]
            )
            
            services_cost = {}
            
            for result in response.get('ResultsByTime', []):
                for group in result.get('Groups', []):
                    service = group.get('Keys', ['Unknown'])[0]
                    amount = float(group.get('Metrics', {}).get('UnblendedCost', {}).get('Amount', '0'))
                    
                    if service in services_cost:
                        services_cost[service] += amount
                    else:
                        services_cost[service] = amount
            
            # Calcular estimación mensual y ordenar
            days_analyzed = (end_date - start_date).days
            monthly_factor = 30 / days_analyzed if days_analyzed > 0 else 1
            
            top_services = [
                {
                    'service': service,
                    'monthly_cost_estimate': cost * monthly_factor
                }
                for service, cost in services_cost.items()
                if cost > 0  # Filtrar servicios con costo 0
            ]
            
            # Ordenar por costo descendente y tomar los top N
            top_services.sort(key=lambda x: x['monthly_cost_estimate'], reverse=True)
            top_services = top_services[:config.TOP_COST_SERVICES]
            
            logger.info(f"Top {len(top_services)} servicios por costo:")
            for i, service in enumerate(top_services, 1):
                logger.info(f"  {i}. {service['service']}: ${service['monthly_cost_estimate']:.2f}/mes")
            
            return top_services
            
        except ClientError as e:
            logger.error(f"Error obteniendo costos por servicio: {e}")
            logger.warning("Retornando lista vacía de servicios")
            return []
    
    def get_forecast(self, months: int = 1) -> float:
        """
        Obtiene una proyección de costos futuros
        
        Args:
            months: Número de meses a proyectar
            
        Returns:
            Costo proyectado
        """
        try:
            end_date = datetime.now().date() + timedelta(days=30 * months)
            start_date = datetime.now().date()
            
            response = self.ce.get_cost_forecast(
                TimePeriod={
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                Metric='UNBLENDED_COST',
                Granularity='MONTHLY'
            )
            
            total = 0.0
            for result in response.get('ForecastResultsByTime', []):
                amount = result.get('MeanValue', '0')
                total += float(amount)
            
            logger.info(f"Costo proyectado para {months} mes(es): ${total:.2f}")
            return total
            
        except ClientError as e:
            logger.warning(f"No se pudo obtener forecast: {e}")
            # Retornar None si no está disponible
            return None

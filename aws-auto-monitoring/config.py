"""
Configuración del sistema de monitoreo automatizado de AWS
Paramo Auto Monitoring - Sistema de Monitoreo Inteligente
"""

# Tags que identifican recursos creados por este script
MONITORING_TAG_KEY = "ParamoAutoMonitoring"
MONITORING_TAG_VALUE = "v1"
PARTNER_TAG_KEY = "Partner"
PARTNER_TAG_VALUE = "ParamoDigital"

# Configuración de alarmas CloudWatch por tipo de recurso
ALARM_CONFIGS = {
    "EC2": {
        "metrics": [
            {
                "name": "CPUUtilization",
                "threshold": 80,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average"
            }
        ]
    },
    "RDS": {
        "metrics": [
            {
                "name": "CPUUtilization",
                "threshold": 80,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average"
            },
            {
                "name": "DatabaseConnections",
                "threshold": 80,
                "comparison": "GreaterThanThreshold",
                "periods": 1,
                "evaluation_periods": 2,
                "statistic": "Average"
            }
        ]
    },
    "Lambda": {
        "metrics": [
            {
                "name": "Errors",
                "threshold": 5,
                "comparison": "GreaterThanThreshold",
                "periods": 1,
                "evaluation_periods": 1,
                "statistic": "Sum",
                "check_data_availability": True  # Solo crear si la Lambda se ejecuta
            },
            {
                "name": "Duration",
                "threshold": 10000,  # 10 segundos
                "comparison": "GreaterThanThreshold",
                "periods": 1,
                "evaluation_periods": 2,
                "statistic": "Average",
                "check_data_availability": True  # Solo crear si la Lambda se ejecuta
            }
        ]
    },
    "ELB": {
        "metrics": [
            {
                "name": "UnHealthyHostCount",
                "threshold": 1,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average"
            }
        ]
    },
    "ALB": {
        "metrics": [
            {
                "name": "TargetResponseTime",
                "threshold": 1,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average"
            },
            {
                "name": "UnHealthyHostCount",
                "threshold": 1,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average"
            }
        ]
    },
    "DynamoDB": {
        "metrics": [
            {
                "name": "UserErrors",
                "threshold": 10,
                "comparison": "GreaterThanThreshold",
                "periods": 1,
                "evaluation_periods": 2,
                "statistic": "Sum"
            }
        ]
    },
    "ECS": {
        "metrics": [
            {
                "name": "CPUUtilization",
                "threshold": 80,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average",
                "check_data_availability": True  # Solo crear si hay tareas activas
            },
            {
                "name": "MemoryUtilization",
                "threshold": 80,
                "comparison": "GreaterThanThreshold",
                "periods": 2,
                "evaluation_periods": 2,
                "statistic": "Average",
                "check_data_availability": True  # Solo crear si hay tareas activas
            }
        ]
    }
}

# Configuración de umbrales de presupuesto
BUDGET_THRESHOLDS = [50, 80, 100, 150]

# Número de servicios top por costo a monitorear
TOP_COST_SERVICES = 5

# Periodo en días para analizar costos
COST_ANALYSIS_DAYS = 30

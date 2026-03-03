# Módulos Utilitarios

Este directorio contiene los módulos que implementan la funcionalidad del sistema de monitoreo.

## 📦 Módulos

### `aws_client.py`
**Propósito:** Gestión centralizada de clientes de AWS boto3

**Clase principal:** `AWSClientManager`

**Funciones:**
- Crear y cachear clientes de boto3
- Obtener Account ID
- Obtener región actual
- Manejar sesiones con perfiles

**Uso:**
```python
from utils.aws_client import AWSClientManager

client_mgr = AWSClientManager(region='us-east-1', profile='prod')
ec2 = client_mgr.get_client('ec2')
account_id = client_mgr.get_account_id()
```

---

### `resource_scanner.py`
**Propósito:** Escaneo de recursos de AWS

**Clase principal:** `ResourceScanner`

**Recursos soportados:**
- EC2 instances
- RDS databases
- Lambda functions
- Classic Load Balancers (ELB)
- Application Load Balancers (ALB)
- DynamoDB tables
- ECS clusters

**Funciones:**
- Escanear todos los recursos
- Verificar ejecuciones previas mediante tags

**Uso:**
```python
from utils.resource_scanner import ResourceScanner

scanner = ResourceScanner(client_mgr)
resources = scanner.scan_all_resources()
# resources = {'EC2': [...], 'RDS': [...], ...}
```

---

### `sns_manager.py`
**Propósito:** Gestión de topics y suscripciones SNS

**Clase principal:** `SNSManager`

**Funciones:**
- Crear o reutilizar topic SNS
- Suscribir correos electrónicos
- Gestionar suscripciones existentes
- Tagear recursos

**Uso:**
```python
from utils.sns_manager import SNSManager

sns_mgr = SNSManager(client_mgr)
topic_arn = sns_mgr.get_or_create_topic(['email@example.com'])
```

---

### `alarm_manager.py`
**Propósito:** Gestión de alarmas de CloudWatch

**Clase principal:** `AlarmManager`

**Funciones:**
- Crear alarmas para recursos
- Detectar alarmas existentes
- Configurar parámetros personalizados
- Limpiar alarmas huérfanas
- Tagear alarmas

**Métricas soportadas:**
- CPU Utilization (EC2, RDS, ECS)
- Database Connections (RDS)
- Errors/Duration (Lambda)
- UnHealthy Hosts (ELB/ALB)
- User Errors (DynamoDB)

**Uso:**
```python
from utils.alarm_manager import AlarmManager

alarm_mgr = AlarmManager(client_mgr, sns_topic_arn)
alarms = alarm_mgr.create_alarms_for_resources(resources)
alarm_mgr.cleanup_orphaned_alarms(resources)
```

---

### `cost_analyzer.py`
**Propósito:** Análisis de costos con Cost Explorer

**Clase principal:** `CostAnalyzer`

**Funciones:**
- Analizar costos totales
- Identificar servicios más costosos
- Estimar costos mensuales
- Obtener proyecciones (forecast)

**Uso:**
```python
from utils.cost_analyzer import CostAnalyzer

cost_analyzer = CostAnalyzer(client_mgr)
monthly_cost, top_services = cost_analyzer.analyze_costs()
```

---

### `budget_manager.py`
**Propósito:** Gestión de presupuestos de AWS

**Clase principal:** `BudgetManager`

**Funciones:**
- Crear presupuesto general de cuenta
- Crear presupuestos por servicio
- Configurar notificaciones en múltiples umbrales
- Detectar presupuestos existentes

**Configuración:**
- Umbrales: 50%, 80%, 100%, 150% (configurable)
- Notificaciones vía SNS
- Tipo: COST mensual

**Uso:**
```python
from utils.budget_manager import BudgetManager

budget_mgr = BudgetManager(client_mgr, sns_topic_arn)
budget_mgr.create_budgets(total_cost, top_services)
budgets = budget_mgr.get_created_budgets()
```

---

### `report_generator.py`
**Propósito:** Generación de reportes en CSV

**Clase principal:** `ReportGenerator`

**Funciones:**
- Generar reporte completo en CSV
- Incluir alarmas, presupuestos, costos
- Resumen de recursos
- Formato limpio y legible

**Estructura del CSV:**
1. Encabezado con meta-información
2. Correos suscritos
3. Servicios costosos
4. Alarmas de CloudWatch
5. Presupuestos
6. Resumen

**Uso:**
```python
from utils.report_generator import ReportGenerator

report_gen = ReportGenerator(account_id)
filename = report_gen.generate_report(
    alarms=alarms,
    budgets=budgets,
    emails=emails,
    total_cost=total_cost,
    top_services=top_services
)
```

---

## 🔄 Flujo de Datos

```
AWSClientManager
       ↓
ResourceScanner → Recursos detectados
       ↓
SNSManager → Topic ARN
       ↓
AlarmManager → Alarmas creadas
       ↓
CostAnalyzer → Costos y servicios top
       ↓
BudgetManager → Presupuestos creados
       ↓
ReportGenerator → CSV final
```

---

## 🔧 Dependencias entre Módulos

```
aws_client.py (base, sin dependencias)
    ↓
resource_scanner.py (usa aws_client)
    ↓
sns_manager.py (usa aws_client)
    ↓
alarm_manager.py (usa aws_client, depende de sns_manager)
cost_analyzer.py (usa aws_client)
    ↓
budget_manager.py (usa aws_client, depende de sns_manager)
    ↓
report_generator.py (independiente, solo genera CSV)
```

---

## 📝 Convenciones

### Logging
Todos los módulos usan logging estándar de Python:
```python
import logging
logger = logging.getLogger(__name__)
```

### Manejo de Errores
- ClientError de botocore se captura y se loggea
- Los métodos continúan con listas vacías en caso de error
- Errores críticos se propagan al script principal

### Tags
Todos los recursos creados se tagean con:
- `MONITORING_TAG_KEY` = "ParamoAutoMonitoring"
- `MONITORING_TAG_VALUE` = "v1"
- `PARTNER_TAG_KEY` = "Partner"
- `PARTNER_TAG_VALUE` = "ParamoDigital"

### Naming
- Alarmas: `ParamoAutoMonitor-{tipo}-{id}-{metrica}`
- Topic SNS: `ParamoAutoMonitoring-Alerts-{account_id}`
- Presupuestos: `ParamoAutoMonitor-{servicio}-Budget`

---

## 🧪 Testing

Para probar un módulo individualmente:

```python
# test_module.py
from utils.aws_client import AWSClientManager
from utils.resource_scanner import ResourceScanner

client_mgr = AWSClientManager()
scanner = ResourceScanner(client_mgr)
resources = scanner.scan_all_resources()
print(resources)
```

---

## 🔐 Permisos Necesarios

Cada módulo requiere permisos específicos:

- **aws_client**: sts:GetCallerIdentity
- **resource_scanner**: ec2:Describe*, rds:Describe*, lambda:List*, etc.
- **sns_manager**: sns:*
- **alarm_manager**: cloudwatch:*
- **cost_analyzer**: ce:Get*
- **budget_manager**: budgets:*
- **report_generator**: Ninguno (solo escribe archivos)

Ver `iam-policy.json` para la política completa.

---

## 📚 Más Información

- [README.md](../README.md) - Documentación general
- [QUICKSTART.md](../QUICKSTART.md) - Guía de inicio rápido
- [CONFIGURATION.md](../CONFIGURATION.md) - Configuración avanzada
- [TROUBLESHOOTING.md](../TROUBLESHOOTING.md) - Solución de problemas

---

**Versión:** 1.0  
**Última actualización:** Febrero 2026

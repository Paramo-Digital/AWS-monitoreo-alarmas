# Paramo Auto Monitoring
## Sistema de Monitoreo Automatizado de AWS

Sistema inteligente y escalable desarrollado por **Páramo Digital** para automatizar la creación de alarmas de CloudWatch y presupuestos de AWS en cualquier cuenta.

## 🚀 Características

- **Escaneo Automático de Recursos**: Detecta automáticamente EC2, RDS, Lambda, ELB, ALB, DynamoDB y ECS
- **Alarmas de CloudWatch Inteligentes**: 
  - Crea alarmas personalizadas para cada tipo de recurso
  - Verifica datos disponibles antes de crear alarmas para Lambda y ECS
  - Omite alarmas que estarían permanentemente en "INSUFFICIENT_DATA"
  - Configuración `TreatMissingData: 'notBreaching'` para evitar falsas alertas
- **Análisis de Costos**: Analiza el consumo de la cuenta y los servicios que más cuestan
- **Presupuestos Inteligentes**: 
  - Crea budgets solo para servicios con costo > $5 USD
  - Redondea automáticamente al siguiente múltiplo de 5
  - Budget total: costo actual + $10 (redondeado) o valor personalizado con `--total-budget`
  - Alertas al 50%, 80%, 100% y 150% del presupuesto
  - Gestión global: se crean una vez por cuenta, no se duplican por región
- **Notificaciones SNS**: Configura automáticamente notificaciones por email
- **Detección de Duplicados**: Verifica que no existan alarmas similares antes de crear
- **Manejo Inteligente**: Detecta si ya fue ejecutado mediante tags y maneja recursos existentes
- **Limpieza Automática**: Elimina alarmas huérfanas de recursos que ya no existen
- **Reportes CSV Organizados**: 
  - Estructura de carpetas: `accounts/cliente-accountId/`
  - Nombre de archivo: `monitoring-accountId-region.csv`
  - Incluye fecha de ejecución, región, cliente y alarmas omitidas
- **Identificación de Cliente**: Flag `--customer` para organizar reportes por cliente y entorno

## 📋 Requisitos Previos

- Python 3.7 o superior
- Credenciales de AWS configuradas
- Permisos necesarios en AWS (ver sección de Permisos)

## 🔧 Instalación

```bash
# Clonar o descargar el proyecto
cd monitoreo-alarmas-alianza

# Instalar dependencias
pip install -r requirements.txt

# Configurar credenciales AWS (si no lo has hecho)
aws configure
```

## 📁 Estructura del Proyecto

```
monitoreo-alarmas-alianza/
├── README.md                          # Documentación principal
├── requirements.txt                   # Dependencias Python
├── config.py                         # Configuración del sistema
├── aws_monitoring_automation.py      # Script principal
├── verify_setup.py                   # Verificación de requisitos
├── accounts/                         # Reportes CSV por cuenta
│   ├── paramo-prd-123456789/        # Carpeta por cliente-cuenta
│   │   └── monitoring-123456789-us-east-1.csv
│   └── fullmovil-all-987654321/
│       └── monitoring-987654321-us-west-2.csv
├── docs/                             # Documentación adicional
│   ├── QUICKSTART.md                # Guía rápida
│   ├── CONFIGURATION.md             # Configuración avanzada
│   ├── TROUBLESHOOTING.md           # Solución de problemas
│   ├── CHANGELOG.md                 # Historial de cambios
│   ├── iam-policy.json              # Política IAM requerida
│   ├── ejemplos.sh                  # Ejemplos Linux/Mac
│   └── ejemplos.ps1                 # Ejemplos PowerShell
└── utils/                            # Módulos del sistema
    ├── aws_client.py
    ├── resource_scanner.py
    ├── alarm_manager.py
    ├── sns_manager.py
    ├── cost_analyzer.py
    ├── budget_manager.py
    └── report_generator.py
```

## ⚠️ IMPORTANTE: Región y Cliente

**SIEMPRE especifica la región con el flag `--region` y el cliente con `--customer`:**

```bash
python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --customer paramo-prd
```

**Regiones AWS comunes:**
- `us-east-1` - Norte de Virginia
- `us-west-2` - Oregón
- `eu-west-1` - Irlanda
- `sa-east-1` - São Paulo

**Formato de cliente recomendado:** `{cliente}-{entorno}`
- `paramo-prd` - Producción de Páramo
- `paramo-sandbox` - Sandbox de Páramo
- `fullmovil-all` - Cuenta única de FullMovil
- `cliente-dev` - Desarrollo de cliente

La región y el cliente son **OBLIGATORIOS**. El script buscará recursos AWS en la región que especifiques y organizará los reportes por cliente.

## 📖 Uso

### Uso Básico (OBLIGATORIO: --region y --customer)

```bash
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-prd
```

### Ejemplos con Identificador de Cliente

```bash
# Ambiente de producción de Páramo
python aws_monitoring_automation.py --emails ops@paramodigital.co --region us-east-1 --customer paramo-prd

# Ambiente de sandbox de Páramo
python aws_monitoring_automation.py --emails dev@paramodigital.co --region us-east-1 --customer paramo-sandbox

# Cuenta única de FullMovil
python aws_monitoring_automation.py --emails alerts@fullmovil.com --region us-east-1 --customer fullmovil-all
```

**💡 Nota**: El flag `--customer` es **OBLIGATORIO** (excepto con `--cleanup`) y debe seguir el formato `{cliente}-{entorno}`:
- `paramo-prd`, `paramo-dev`, `paramo-sandbox`
- `fullmovil-all`, `fullmovil-prod`
- `cliente-prd`, `cliente-stg`

Esto permite organizar reportes y mantener trazabilidad por cliente/entorno.

### Múltiples Correos

```bash
python aws_monitoring_automation.py --emails admin@empresa.com devops@empresa.com monitoring@empresa.com --region us-east-1 --customer empresa-prd
```

### Usar Perfil Específico

```bash
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-prd --profile produccion
```

### Solo Alarmas (sin presupuestos)

```bash
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-dev --no-budgets
```

### Presupuesto Total Personalizado

```bash
# Crear budget total de $100 USD (ignora el cálculo automático)
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-prd --total-budget 100
```

### Modo Verbose

```bash
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-prd --verbose
```

### Sin Limpieza de Recursos Huérfanos

```bash
python aws_monitoring_automation.py --emails usuario@ejemplo.com --region us-east-1 --customer cliente-prd --no-cleanup
```

### Eliminar Todos los Recursos Creados

**⚠️ ADVERTENCIA:** Esta opción elimina **TODOS** los recursos creados por el script (alarmas, presupuestos y topic SNS).

```bash
python aws_monitoring_automation.py --cleanup --region us-east-1
```

Esta opción es útil para:
- Limpiar completamente una cuenta después de pruebas
- Revertir todos los cambios hechos por el script
- Preparar la cuenta para una nueva ejecución desde cero

No requiere especificar `--emails` cuando se usa `--cleanup`.

## 📊 Estructura del Proyecto

```
monitoreo-alarmas-alianza/
├── aws_monitoring_automation.py    # Script principal
├── config.py                        # Configuración de alarmas y umbrales
├── requirements.txt                 # Dependencias de Python
├── README.md                        # Documentación
└── utils/                          # Módulos utilitarios
    ├── __init__.py
    ├── aws_client.py               # Gestión de clientes AWS
    ├── resource_scanner.py         # Escaneo de recursos
    ├── sns_manager.py              # Gestión de SNS
    ├── alarm_manager.py            # Gestión de alarmas CloudWatch
    ├── cost_analyzer.py            # Análisis de costos
    ├── budget_manager.py           # Gestión de presupuestos
    └── report_generator.py         # Generación de reportes CSV
```

## ⚙️ Configuración

Puedes personalizar el comportamiento del script editando [config.py](config.py):

### Alarmas de CloudWatch

Cada tipo de recurso tiene métricas predefinidas:

```python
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
    # ... más configuraciones
}
```

### Umbrales de Presupuesto

```python
BUDGET_THRESHOLDS = [50, 80, 100, 150]  # Porcentajes para alertas
```

### Top Servicios a Monitorear

```python
TOP_COST_SERVICES = 5  # Número de servicios top por costo
```

## 🔐 Permisos AWS Requeridos

El usuario/rol que ejecute el script necesita los siguientes permisos:

### Servicios de Recursos
- `ec2:DescribeInstances`
- `rds:DescribeDBInstances`
- `lambda:ListFunctions`
- `elasticloadbalancing:DescribeLoadBalancers`
- `dynamodb:ListTables`
- `dynamodb:DescribeTable`
- `ecs:ListClusters`
- `ecs:DescribeClusters`

### CloudWatch
- `cloudwatch:PutMetricAlarm`
- `cloudwatch:DescribeAlarms`
- `cloudwatch:DeleteAlarms`
- `cloudwatch:ListTagsForResource`
- `cloudwatch:TagResource`

### SNS
- `sns:CreateTopic`
- `sns:Subscribe`
- `sns:ListTopics`
- `sns:ListSubscriptionsByTopic`
- `sns:Unsubscribe`
- `sns:ListTagsForResource`
- `sns:TagResource`

### Cost Explorer y Budgets
- `ce:GetCostAndUsage`
- `ce:GetCostForecast`
- `budgets:CreateBudget`
- `budgets:DescribeBudget`
- `budgets:DescribeBudgets`

### STS
- `sts:GetCallerIdentity`

### Política IAM de Ejemplo

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ec2:DescribeInstances",
                "rds:DescribeDBInstances",
                "lambda:ListFunctions",
                "elasticloadbalancing:*",
                "dynamodb:ListTables",
                "dynamodb:DescribeTable",
                "ecs:ListClusters",
                "ecs:DescribeClusters",
                "cloudwatch:*",
                "sns:*",
                "ce:GetCostAndUsage",
                "ce:GetCostForecast",
                "budgets:*",
                "sts:GetCallerIdentity"
            ],
            "Resource": "*"
        }
    ]
}
```

## 📄 Reporte CSV Generado

El script genera un archivo CSV con el siguiente formato:

```csv
REPORTE DE MONITOREO AUTOMATIZADO AWS
Fecha de generación: 2026-02-06 15:30:00
Account ID: 123456789012
Costo mensual estimado: $500.00

CORREOS ELECTRÓNICOS SUSCRITOS
Email
admin@empresa.com
devops@empresa.com

SERVICIOS CON MAYOR COSTO
Servicio,Costo Mensual Estimado (USD)
Amazon EC2,$200.00
Amazon RDS,$150.00
AWS Lambda,$100.00

ALARMAS DE CLOUDWATCH
Tipo de Recurso,Nombre del Recurso,Nombre de la Alarma,...

PRESUPUESTOS (BUDGETS)
Nombre del Presupuesto,Tipo,Monto (USD),...

RESUMEN
Total de alarmas CloudWatch: 15
Total de presupuestos: 4
Total de correos suscritos: 2
```

## 🔄 Flujo de Trabajo

1. **Inicialización**: Conecta con AWS y obtiene información de la cuenta
2. **Escaneo**: Detecta todos los recursos soportados
3. **SNS**: Crea o reutiliza un topic SNS y suscribe los correos
4. **Alarmas**: Crea alarmas de CloudWatch (solo si no existen)
5. **Limpieza**: Elimina alarmas huérfanas de recursos eliminados
6. **Costos**: Analiza el consumo de la cuenta
7. **Presupuestos**: Crea presupuestos para cuenta y servicios top
8. **Reporte**: Genera un CSV con todos los detalles

## 🏷️ Sistema de Tags

El script utiliza tags para identificar recursos creados:

- **Tag Key**: `ParamoAutoMonitoring`
- **Tag Value**: `v1`  
- **Partner Tag**: `Partner: ParamoDigital`
- **Tag Value**: `v1`

Esto permite:
- Detectar si el script ya se ejecutó
- Reutilizar recursos existentes
- Identificar recursos creados automáticamente

## 🛡️ Características de Seguridad

- **No elimina recursos sin confirmar**: Solo crea y actualiza
- **Validación de alarmas existentes**: Evita duplicados
- **Tags de identificación**: Marca todos los recursos creados
- **Logging completo**: Registra todas las acciones
- **Manejo de errores**: Continúa aunque falle un componente

## 🔧 Troubleshooting

### Cost Explorer no está habilitado

Si ves este error:
```
Error obteniendo costo total: Cost Explorer puede no estar habilitado
```

**Solución**: 
- Usa `--no-budgets` para omitir la creación de presupuestos
- O habilita Cost Explorer en la consola de AWS

### Permisos insuficientes

Si ves errores de permisos:
```
Error creating alarm: ... AccessDenied ...
```

**Solución**: Verifica que tu usuario/rol tenga los permisos necesarios (ver sección de Permisos)

### Los emails no reciben notificaciones

**Solución**: Los usuarios deben confirmar la suscripción a SNS revisando su correo

## 📈 Casos de Uso

### Ambiente de Desarrollo
```bash
python aws_monitoring_automation.py \
  --emails dev-team@empresa.com \
  --region us-east-1 \
  --customer empresa-dev \
  --profile desarrollo \
  --no-budgets
```

### Ambiente de Producción
```bash
python aws_monitoring_automation.py \
  --emails ops-team@empresa.com prod-alerts@empresa.com \
  --region us-east-1 \
  --customer empresa-prd \
  --profile produccion \
  --verbose
```

### Cliente Específico con Presupuesto
```bash
python aws_monitoring_automation.py \
  --emails finance@cliente.com \
  --region us-east-1 \
  --customer cliente-prd \
  --total-budget 500
```

### Múltiples Cuentas
```bash
# Cuenta 1 - Producción
python aws_monitoring_automation.py --emails team@empresa.com --region us-east-1 --profile cuenta1 --customer empresa-prd

# Cuenta 2 - Desarrollo
python aws_monitoring_automation.py --emails team@empresa.com --region us-east-1 --profile cuenta2 --customer empresa-dev

# Se generarán reportes en:
# accounts/empresa-prd-{account-id}/monitoring-{account-id}-us-east-1.csv
# accounts/empresa-dev-{account-id}/monitoring-{account-id}-us-east-1.csv
```

## 🤝 Contribuciones

Este es un sistema modular y escalable. Para agregar soporte a nuevos servicios:

1. Agregar scanner en [resource_scanner.py](utils/resource_scanner.py)
2. Agregar configuración en [config.py](config.py)
3. El resto del sistema se adaptará automáticamente

## 📝 Notas Importantes

- **Cost Explorer** debe estar habilitado para crear presupuestos
- Los **correos** deben confirmar la suscripción a SNS
- Las alarmas respetan las ya existentes (no duplica)
- El script es **idempotente**: puede ejecutarse múltiples veces
- Los reportes CSV se sobrescriben si tienen el mismo nombre

## 📞 Soporte

Para problemas o preguntas:
1. Revisa los logs con `--verbose`
2. Verifica los permisos IAM
3. Confirma que Cost Explorer esté habilitado (para budgets)

## 🎯 Roadmap Futuro

- [ ] Soporte para más servicios AWS
- [ ] Configuración vía archivo YAML
- [ ] Dashboard web de visualización
- [ ] Integración con Slack/Teams
- [ ] Exportar a Terraform
- [ ] Análisis de tendencias de costos

## 📜 Licencia

Este proyecto es de uso interno. Todos los derechos reservados.

---

**Versión**: 1.7.0  
**Fecha**: Febrero 2026  
**Autor**: Sistema Automatizado de Monitoreo

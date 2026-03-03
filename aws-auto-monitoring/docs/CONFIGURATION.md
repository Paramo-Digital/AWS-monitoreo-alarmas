# Guía de Configuración Avanzada

## 📚 Personalización del Sistema

El archivo [config.py](config.py) contiene toda la configuración del sistema. Esta guía explica cómo personalizarlo.

---

## 🏷️ Tags de Identificación

```python
# Tag que identifica recursos creados por este script
MONITORING_TAG_KEY = "ParamoAutoMonitoring"
MONITORING_TAG_VALUE = "v1"
PARTNER_TAG_KEY = "Partner"
PARTNER_TAG_VALUE = "ParamoDigital"
```

**Cuándo cambiar:**
- Si quieres usar un tag diferente
- Si administras múltiples sistemas de monitoreo
- Si necesitas compatibilidad con políticas de tags existentes

**Ejemplo personalizado:**
```python
MONITORING_TAG_KEY = "ManagedBy"
MONITORING_TAG_VALUE = "MonitoringAutomation"
```

---

## 🚨 Configuración de Alarmas por Recurso

### ⚠️ Verificación Inteligente de Datos

**IMPORTANTE:** Algunas métricas solo generan datos cuando el recurso está activo:

- **Lambda**: Las métricas `Errors` y `Duration` solo tienen datos cuando la función se ejecuta
- **ECS**: Las métricas `CPUUtilization` y `MemoryUtilization` requieren tareas activas

Para evitar alarmas permanentemente en "INSUFFICIENT_DATA", el sistema:

✅ **Verifica disponibilidad de datos** antes de crear alarmas marcadas con `check_data_availability: True`
✅ **Omite alarmas** sin datos en los últimos 7 días
✅ **Registra alarmas omitidas** para transparencia
✅ **Usa `TreatMissingData: 'notBreaching'`** para que alarmas no alerten cuando faltan datos

#### Ejemplo de configuración con verificación:

```python
"Lambda": {
    "metrics": [
        {
            "name": "Errors",
            "threshold": 5,
            "check_data_availability": True  # ← Verifica antes de crear
        }
    ]
}
```

**Comportamiento:**
- Si la Lambda se ejecutó en los últimos 7 días → Alarma SE CREA
- Si la Lambda NO se ejecutó → Alarma SE OMITE (evita INSUFFICIENT_DATA)

### Estructura General

```python
ALARM_CONFIGS = {
    "TIPO_RECURSO": {
        "metrics": [
            {
                "name": "NombreMetrica",
                "threshold": valor_umbral,
                "comparison": "GreaterThanThreshold",
                "periods": numero_periodos,
                "evaluation_periods": evaluaciones,
                "statistic": "Average",
                "check_data_availability": False  # Opcional: verificar datos
            }
        ]
    }
}
```

### Parámetros Explicados

- **name**: Nombre de la métrica de CloudWatch
- **threshold**: Valor que dispara la alarma
- **comparison**: Tipo de comparación:
  - `GreaterThanThreshold` - Mayor que
  - `LessThanThreshold` - Menor que
  - `GreaterThanOrEqualToThreshold` - Mayor o igual
  - `LessThanOrEqualToThreshold` - Menor o igual
- **periods**: Número de períodos (en minutos)
- **evaluation_periods**: Cuántos períodos consecutivos
- **statistic**: Tipo de estadística:
  - `Average` - Promedio
  - `Sum` - Suma
  - `Maximum` - Máximo
  - `Minimum` - Mínimo
  - `SampleCount` - Conteo
- **check_data_availability** (opcional): Si `True`, verifica que la métrica tenga datos en los últimos 7 días antes de crear la alarma
  - Útil para Lambda (funciones poco frecuentes) y ECS (clusters sin tareas)
  - Por defecto: `False`
  - `Minimum` - Mínimo
  - `SampleCount` - Conteo

---

## 💻 Ejemplos de Configuración EC2

### Configuración Conservadora (menos alertas)

```python
"EC2": {
    "metrics": [
        {
            "name": "CPUUtilization",
            "threshold": 90,  # Más alto
            "comparison": "GreaterThanThreshold",
            "periods": 5,     # Más tiempo
            "evaluation_periods": 3,  # Más confirmaciones
            "statistic": "Average"
        }
    ]
}
```

### Configuración Agresiva (más alertas)

```python
"EC2": {
    "metrics": [
        {
            "name": "CPUUtilization",
            "threshold": 70,  # Más bajo
            "comparison": "GreaterThanThreshold",
            "periods": 1,     # Menos tiempo
            "evaluation_periods": 1,  # Inmediato
            "statistic": "Average"
        },
        {
            "name": "StatusCheckFailed",
            "threshold": 1,
            "comparison": "GreaterThanThreshold",
            "periods": 1,
            "evaluation_periods": 1,
            "statistic": "Sum"
        }
    ]
}
```

### Múltiples Métricas EC2

```python
"EC2": {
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
            "name": "NetworkIn",
            "threshold": 100000000,  # 100 MB
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 1,
            "statistic": "Sum"
        },
        {
            "name": "DiskWriteOps",
            "threshold": 1000,
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 2,
            "statistic": "Average"
        }
    ]
}
```

---

## 🗄️ Ejemplos de Configuración RDS

### Configuración Básica

```python
"RDS": {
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
}
```

### Configuración Avanzada

```python
"RDS": {
    "metrics": [
        {
            "name": "CPUUtilization",
            "threshold": 75,
            "comparison": "GreaterThanThreshold",
            "periods": 5,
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
        },
        {
            "name": "FreeStorageSpace",
            "threshold": 10000000000,  # 10 GB
            "comparison": "LessThanThreshold",
            "periods": 5,
            "evaluation_periods": 1,
            "statistic": "Average"
        },
        {
            "name": "ReadLatency",
            "threshold": 0.1,  # 100ms
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 2,
            "statistic": "Average"
        },
        {
            "name": "WriteLatency",
            "threshold": 0.1,  # 100ms
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 2,
            "statistic": "Average"
        }
    ]
}
```

---

## ⚡ Ejemplos de Configuración Lambda

### Para Funciones Críticas

```python
"Lambda": {
    "metrics": [
        {
            "name": "Errors",
            "threshold": 1,  # Cero tolerancia
            "comparison": "GreaterThanThreshold",
            "periods": 1,
            "evaluation_periods": 1,
            "statistic": "Sum"
        },
        {
            "name": "Throttles",
            "threshold": 0,
            "comparison": "GreaterThanThreshold",
            "periods": 1,
            "evaluation_periods": 1,
            "statistic": "Sum"
        },
        {
            "name": "Duration",
            "threshold": 5000,  # 5 segundos
            "comparison": "GreaterThanThreshold",
            "periods": 1,
            "evaluation_periods": 2,
            "statistic": "Average"
        },
        {
            "name": "ConcurrentExecutions",
            "threshold": 900,  # Cerca del límite
            "comparison": "GreaterThanThreshold",
            "periods": 1,
            "evaluation_periods": 1,
            "statistic": "Maximum"
        }
    ]
}
```

---

## 🔄 Ejemplos de Configuración ELB/ALB

### Application Load Balancer

```python
"ALB": {
    "metrics": [
        {
            "name": "TargetResponseTime",
            "threshold": 2,  # 2 segundos
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 2,
            "statistic": "Average"
        },
        {
            "name": "UnHealthyHostCount",
            "threshold": 0,
            "comparison": "GreaterThanThreshold",
            "periods": 2,
            "evaluation_periods": 2,
            "statistic": "Average"
        },
        {
            "name": "HTTPCode_Target_5XX_Count",
            "threshold": 10,
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 1,
            "statistic": "Sum"
        },
        {
            "name": "TargetConnectionErrorCount",
            "threshold": 5,
            "comparison": "GreaterThanThreshold",
            "periods": 5,
            "evaluation_periods": 1,
            "statistic": "Sum"
        }
    ]
}
```

---

## 💰 Configuración de Presupuestos

### ⚠️ Comportamiento Global de Presupuestos

**IMPORTANTE:** Los presupuestos (AWS Budgets) son **globales a nivel de cuenta AWS**, no por región.

#### Qué significa esto:

- **Al ejecutar en múltiples regiones:**
  - Los presupuestos se crean solo la primera vez
  - En ejecuciones posteriores en otras regiones, se detectan como existentes
  - NO se duplican ni recrean

- **Al hacer cleanup:**
  - Los presupuestos se eliminan SOLO si no hay otras regiones activas
  - Una región se considera "activa" si tiene archivos CSV de monitoreo
  - Esto evita eliminar presupuestos cuando aún hay monitoreo en otras regiones

#### Ejemplo de comportamiento:

```bash
# Ejecutar en us-east-1 (primera vez)
python aws_monitoring_automation.py --emails admin@example.com --region us-east-1 --customer cliente-prd
# → Se CREAN los presupuestos

# Ejecutar en us-west-2 (misma cuenta)
python aws_monitoring_automation.py --emails admin@example.com --region us-west-2 --customer cliente-prd
# → Los presupuestos se detectan como EXISTENTES (no se recrean)

# Cleanup de us-east-1
python aws_monitoring_automation.py --cleanup --region us-east-1
# → Los presupuestos NO se eliminan (us-west-2 sigue activa)

# Cleanup de us-west-2 (última región activa)
python aws_monitoring_automation.py --cleanup --region us-west-2
# → Los presupuestos SÍ se eliminan (no hay más regiones activas)
```

### Umbrales de Alerta

```python
# Porcentajes para alertas de presupuesto
BUDGET_THRESHOLDS = [50, 80, 100, 150]
```

**Ejemplos de personalización:**

```python
# Alertas tempranas
BUDGET_THRESHOLDS = [25, 50, 75, 90, 100]

# Solo alertas críticas
BUDGET_THRESHOLDS = [100, 150]

# Monitoreo económico
BUDGET_THRESHOLDS = [40, 60, 80, 100, 120, 140]
```

### Top Servicios

```python
# Número de servicios top por costo a monitorear
TOP_COST_SERVICES = 5
```

**Personalización:**

```python
# Más servicios
TOP_COST_SERVICES = 10

# Solo los más importantes
TOP_COST_SERVICES = 3
```

### Período de Análisis

```python
# Periodo en días para analizar costos
COST_ANALYSIS_DAYS = 30
```

**Opciones:**

```python
# Análisis semanal
COST_ANALYSIS_DAYS = 7

# Análisis trimestral
COST_ANALYSIS_DAYS = 90

# Dos semanas
COST_ANALYSIS_DAYS = 14
```

---

## 🎯 Escenarios Completos

### Ambiente de Producción

```python
# Tags
MONITORING_TAG_KEY = "Environment"
MONITORING_TAG_VALUE = "Production"

# Alarmas agresivas
ALARM_CONFIGS = {
    "EC2": {
        "metrics": [
            {"name": "CPUUtilization", "threshold": 75, ...},
            {"name": "StatusCheckFailed", "threshold": 0, ...}
        ]
    },
    "RDS": {
        "metrics": [
            {"name": "CPUUtilization", "threshold": 70, ...},
            {"name": "DatabaseConnections", "threshold": 75, ...},
            {"name": "FreeStorageSpace", "threshold": 20000000000, ...}
        ]
    }
}

# Presupuestos estrictos
BUDGET_THRESHOLDS = [50, 75, 90, 100, 110]
TOP_COST_SERVICES = 10
COST_ANALYSIS_DAYS = 30
```

### Ambiente de Desarrollo

```python
# Tags
MONITORING_TAG_KEY = "Environment"
MONITORING_TAG_VALUE = "Development"

# Alarmas relajadas
ALARM_CONFIGS = {
    "EC2": {
        "metrics": [
            {"name": "CPUUtilization", "threshold": 95, ...}
        ]
    }
}

# Sin presupuestos estrictos
BUDGET_THRESHOLDS = [100, 150, 200]
TOP_COST_SERVICES = 3
COST_ANALYSIS_DAYS = 7
```

### Ambiente de Testing

```python
# Tags
MONITORING_TAG_KEY = "Purpose"
MONITORING_TAG_VALUE = "AutomatedTesting"

# Alarmas básicas
ALARM_CONFIGS = {
    "Lambda": {
        "metrics": [
            {"name": "Errors", "threshold": 10, ...}
        ]
    }
}

# Presupuesto simple
BUDGET_THRESHOLDS = [100]
TOP_COST_SERVICES = 1
COST_ANALYSIS_DAYS = 30
```

---

## 🔧 Tips de Configuración

### Evitar Alertas Ruidosas

1. **Aumentar períodos de evaluación:**
```python
"evaluation_periods": 3  # En lugar de 1
```

2. **Usar estadísticas apropiadas:**
```python
"statistic": "Average"  # En lugar de Maximum para CPU
```

3. **Ajustar umbrales:**
```python
"threshold": 90  # En lugar de 80
```

### Detectar Problemas Rápido

1. **Reducir períodos:**
```python
"periods": 1  # Evaluar cada minuto
```

2. **Evaluación inmediata:**
```python
"evaluation_periods": 1
```

3. **Umbrales más bajos:**
```python
"threshold": 70
```

---

## 📊 Métricas Disponibles por Servicio

### EC2
- CPUUtilization
- NetworkIn/NetworkOut
- DiskReadOps/DiskWriteOps
- StatusCheckFailed
- CPUCreditBalance

### RDS
- CPUUtilization
- DatabaseConnections
- FreeStorageSpace
- ReadLatency/WriteLatency
- SwapUsage

### Lambda
- Invocations
- Errors
- Duration
- Throttles
- ConcurrentExecutions
- DeadLetterErrors

### ALB
- TargetResponseTime
- UnHealthyHostCount
- HTTPCode_Target_5XX_Count
- RequestCount
- ActiveConnectionCount

### DynamoDB
- UserErrors
- SystemErrors
- ConsumedReadCapacityUnits
- ConsumedWriteCapacityUnits

---

## ✅ Validar Configuración

Después de modificar config.py, verifica la sintaxis:

```bash
python -c "import config; print('Configuración válida')"
```

---

## 🔄 Aplicar Cambios

Después de modificar la configuración:

```bash
# Re-ejecutar el script
python aws_monitoring_automation.py --emails tu@email.com --region us-east-1

# El script actualizará las alarmas según la nueva configuración
```

---

## 📝 Notas Importantes

1. **Backup**: Guarda una copia de tu configuración antes de modificar
2. **Testing**: Prueba en ambiente de desarrollo primero
3. **Documentación**: Comenta tus cambios personalizados
4. **Costos**: Más alarmas = potencialmente más costos

---

**Última actualización:** Febrero 2026

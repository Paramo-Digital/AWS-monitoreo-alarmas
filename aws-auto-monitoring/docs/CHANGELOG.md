# Changelog

Todos los cambios notables en este proyecto serán documentados en este archivo.

El formato está basado en [Keep a Changelog](https://keepachangelog.com/es/1.0.0/),
y este proyecto adhiere a [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.7.0] - 2026-02-10

### 🎯 Mejora Crítica: Gestión Inteligente de Alarmas

#### Problema Resuelto
Algunas alarmas de CloudWatch permanecían permanentemente en estado "INSUFFICIENT_DATA" (datos insuficientes):
- ❌ **Lambda**: Alarmas de funciones que nunca se ejecutan
- ❌ **ECS**: Alarmas de clusters sin tareas activas
- ❌ Alertas inútiles que nunca tendrían datos suficientes

#### Solución Implementada

**1. Verificación de disponibilidad de datos**
- ✅ Antes de crear alarmas para Lambda y ECS, verifica si hay datos en los últimos 7 días
- ✅ Omite automáticamente alarmas que no tendrían datos
- ✅ Registra alarmas omitidas para transparencia

**2. Configuración `TreatMissingData`**
- ✅ Todas las alarmas ahora usan `TreatMissingData: 'notBreaching'`
- ✅ Las alarmas NO alertan cuando no hay datos disponibles
- ✅ Solo alertan cuando HAY datos Y superan el umbral

**3. Métricas con verificación opcional**

Nuevo parámetro `check_data_availability` en config.py:

```python
"Lambda": {
    "metrics": [
        {
            "name": "Errors",
            "check_data_availability": True  # Verifica datos antes de crear
        }
    ]
}
```

**Métricas que ahora verifican datos:**
- Lambda: `Errors`, `Duration`
- ECS: `CPUUtilization`, `MemoryUtilization`

#### Ejemplo de Comportamiento

```bash
# Ejecutar monitoreo
python aws_monitoring_automation.py --emails admin@example.com --region us-east-1 --customer cliente-prd

# Salida:
# Alarmas creadas: 45
# Alarmas omitidas (sin datos recientes): 8
#   - Lambda-funcion-inactiva-Errors (sin datos en últimos 7 días)
#   - ECS-cluster-vacio-CPUUtilization (sin datos en últimos 7 días)
```

#### Beneficios

- 🎯 **Menos ruido**: Solo alarmas útiles con datos reales
- 💰 **Eficiencia**: No se crean alarmas que nunca alertarán
- 📊 **Transparencia**: Registro claro de alarmas omitidas
- 🔕 **Sin falsas alarmas**: `TreatMissingData` evita alertas por falta de datos

#### Archivos Modificados
- `utils/alarm_manager.py`: Nueva función `_check_metric_data_availability()` y propiedad `TreatMissingData`
- `config.py`: Flag `check_data_availability` en métricas de Lambda y ECS
- `docs/CONFIGURATION.md`: Documentación de verificación de datos
- `docs/TROUBLESHOOTING.md`: Guía sobre alarmas omitidas

---

## [1.6.0] - 2026-02-10

### 🔧 Mejora Crítica: Gestión Global de Presupuestos

#### Problema Resuelto
Los presupuestos de AWS son **globales a nivel de cuenta**, no por región. Antes de esta versión:
- ❌ Se intentaban recrear al ejecutar en diferentes regiones (fallaba si ya existían)
- ❌ Se eliminaban durante cleanup aunque hubiera otras regiones activas
- ❌ No había claridad sobre el comportamiento global

#### Solución Implementada

**1. Detección inteligente de presupuestos existentes**
- ✅ Al ejecutar en una región diferente, detecta si los presupuestos ya existen
- ✅ Los marca como "Existing" en lugar de intentar recrearlos
- ✅ Mensaje informativo: "Los presupuestos son globales - se crean una sola vez por cuenta AWS"

**2. Protección durante cleanup**
- ✅ Verifica si hay regiones activas antes de eliminar presupuestos
- ✅ Una región es "activa" si tiene archivos CSV de monitoreo
- ✅ Solo elimina presupuestos cuando se limpia la última región activa

**3. Mensajes mejorados**
```bash
# Al detectar regiones activas:
⚠️  Los presupuestos NO se eliminarán porque hay regiones activas: us-west-2
   Los presupuestos son globales (no por región) y serán eliminados solo cuando
   se haga cleanup de la última región activa.

# Al crear presupuestos en región diferente:
Presupuesto ya existe: ParamoAutoMonitor-Total-Budget
```

#### Ejemplo de Uso

```bash
# Ejecutar en us-east-1 (primera vez)
python aws_monitoring_automation.py --emails admin@example.com --region us-east-1 --customer cliente-prd
# → Se CREAN los presupuestos

# Ejecutar en us-west-2 (misma cuenta)
python aws_monitoring_automation.py --emails admin@example.com --region us-west-2 --customer cliente-prd
# → Los presupuestos se detectan como EXISTENTES

# Cleanup de us-east-1
python aws_monitoring_automation.py --cleanup --region us-east-1
# → Presupuestos NO eliminados (us-west-2 activa)

# Cleanup de us-west-2 (última región)
python aws_monitoring_automation.py --cleanup --region us-west-2
# → Presupuestos SÍ eliminados
```

#### Archivos Modificados
- `utils/budget_manager.py`: Nueva función `_check_active_regions()` y modificación de `delete_all_monitoring_budgets()`
- `aws_monitoring_automation.py`: Actualización de `cleanup_all_resources()` para pasar región actual
- `docs/CONFIGURATION.md`: Nueva sección sobre comportamiento global de presupuestos

### 📚 Documentación Actualizada
- Nueva sección en CONFIGURATION.md explicando el comportamiento global de presupuestos
- Ejemplos de uso multi-región
- Clarificación del proceso de cleanup

---

## [1.5.1] - 2026-02-06

### ✨ Mejoras

#### Limpieza de Reportes CSV con --cleanup
- **Nueva funcionalidad**: El comando `--cleanup` ahora elimina también los reportes CSV
- Elimina archivos CSV que coincidan con la cuenta y región especificadas
- Elimina carpetas vacías después de borrar los CSV
- Incluye contador de reportes CSV eliminados en el resumen
- **Razón**: Indica claramente que no hay configuración activa para esa cuenta/región

```bash
# El cleanup ahora elimina:
# - Alarmas de CloudWatch
# - Presupuestos (Budgets)
# - Topic SNS
# - Reportes CSV ← NUEVO

python aws_monitoring_automation.py --cleanup --region us-east-1
```

## [1.5.0] - 2026-02-06

### 🔒 Cambio Importante: --customer Ahora es Obligatorio

#### Flag --customer Obligatorio
- **`--customer` es ahora OBLIGATORIO** (excepto con `--cleanup`)
- Validación automática: el script falla si no se proporciona
- Mensaje de error claro con ejemplos cuando falta el flag
- Formato requerido: `{cliente}-{entorno}` (ej: `paramo-prd`, `cliente-dev`)

#### Razón del Cambio
- **Mejor organización**: Garantiza que todos los reportes estén organizados por cliente
- **Trazabilidad**: Facilita el seguimiento de recursos por cliente/entorno
- **Mejores prácticas**: Fuerza el uso de identificadores descriptivos
- **Evita errores**: Previene la creación de reportes sin identificación

#### Comandos Actualizados
```bash
# ANTES (ya no funciona sin --customer)
python aws_monitoring_automation.py --emails user@example.com --region us-east-1

# AHORA (obligatorio)
python aws_monitoring_automation.py --emails user@example.com --region us-east-1 --customer cliente-prd
```

#### Documentación Actualizada
- ✅ Todos los ejemplos en README.md actualizados
- ✅ Todos los ejemplos en QUICKSTART.md actualizados
- ✅ Scripts de ejemplo (ejemplos.sh, ejemplos.ps1) actualizados
- ✅ verify_setup.py actualizado con ejemplos correctos
- ✅ Mensaje de ayuda (--help) actualizado

#### Excepción
El flag `--customer` NO es requerido cuando se usa `--cleanup`:
```bash
# Limpieza no requiere --customer
python aws_monitoring_automation.py --cleanup --region us-east-1
```

## [1.4.0] - 2026-02-06

### 🎨 Mejoras en Interfaz y Organización

#### Banner Mejorado
- **Banner rediseñado** para mejor visualización en consola
- Espaciado mejorado y alineación optimizada
- Caracteres box-drawing más compatibles

#### Estructura del Proyecto Reorganizada
- **Nueva carpeta `docs/`**: Toda la documentación ahora está en `docs/`
  - Movidos: CHANGELOG.md, CONFIGURATION.md, QUICKSTART.md, TROUBLESHOOTING.md
  - Movidos: ejemplos.ps1, ejemplos.sh, iam-policy.json
  - El README.md permanece en la raíz como punto de entrada principal
  
- **Nueva carpeta `accounts/`**: Reportes CSV organizados por cliente/cuenta
  - Estructura: `accounts/cliente-accountId/monitoring-accountId-region.csv`
  - Carpetas automáticas por cliente y cuenta
  - CSVs con nomenclatura mejorada

#### Identificación de Clientes
- **Nuevo flag**: `--customer <nombre>`
- Formato recomendado: `{cliente}-{entorno}`
- Ejemplos:
  - `--customer paramo-prd` → Producción de Páramo
  - `--customer paramo-sandbox` → Sandbox de Páramo
  - `--customer fullmovil-all` → Cuenta única de FullMovil
  - `--customer cliente-dev` → Desarrollo de cliente
  
- **Organización de reportes**:
  - Con flag: `accounts/paramo-prd-123456789/monitoring-123456789-us-east-1.csv`
  - Sin flag: `accounts/123456789/monitoring-123456789-us-east-1.csv`

### 📊 Mejoras en Reportes CSV

#### Nomenclatura Mejorada
- **Nuevo formato**: `monitoring-{accountId}-{region}.csv`
- Incluye región en el nombre del archivo
- Más fácil identificar reportes multi-región

#### Contenido del CSV Mejorado
- **Fecha de ejecución** incluida en encabezado
- **Región** documentada en el reporte
- **Identificador de cliente** (si se especifica)
- **Generador** identificado: "Paramo Auto Monitoring - Páramo Digital"

#### Estructura de Carpetas Automática
```
accounts/
├── paramo-prd-123456789/
│   └── monitoring-123456789-us-east-1.csv
├── paramo-sandbox-987654321/
│   └── monitoring-987654321-us-west-2.csv
└── fullmovil-all-555555555/
    └── monitoring-555555555-us-east-1.csv
```

### 📝 Documentación Actualizada

#### README.md
- **Estructura del proyecto** documentada con árbol de carpetas
- **Ejemplos actualizados** con flag `--customer`
- **Casos de uso** mejorados con identificación de cliente
- **Recomendaciones** sobre nomenclatura de clientes

#### Recomendaciones de Uso
- Se recomienda usar `--customer` para todas las ejecuciones
- Formato sugerido: `{cliente}-{entorno}` (ej: `paramo-prd`)
- Facilita organización de múltiples clientes/cuentas
- Mejora trazabilidad de reportes

### 🔧 Cambios Técnicos

#### ReportGenerator
- Constructor acepta `region` y `customer`
- Creación automática de estructura de carpetas
- Paths relativos para mejor portabilidad

#### ArgumentParser
- Nuevo argumento `--customer` opcional
- Documentación de ayuda actualizada

### Ejemplos de Uso

```bash
# Con identificación de cliente (RECOMENDADO)
python aws_monitoring_automation.py \
  --emails ops@paramodigital.co \
  --region us-east-1 \
  --customer paramo-prd

# Múltiples ambientes del mismo cliente
python aws_monitoring_automation.py --emails dev@empresa.com --region us-east-1 --customer empresa-dev
python aws_monitoring_automation.py --emails ops@empresa.com --region us-east-1 --customer empresa-prd

# Cliente con presupuesto específico
python aws_monitoring_automation.py \
  --emails finance@cliente.com \
  --region us-east-1 \
  --customer cliente-prd \
  --total-budget 500
```

## [1.3.0] - 2026-02-06

### 🎯 Mejoras en Presupuestos (Budgets)

#### Filtrado Inteligente
- **Filtro por costo mínimo**: Solo se crean budgets para servicios con costo > $5 USD
- Servicios con bajo consumo son omitidos automáticamente
- Logs debug muestran servicios omitidos

#### Redondeo Automático
- **Todos los budgets se redondean al siguiente múltiplo de 5**
- Ejemplo: Si un servicio cuesta $7.30, el budget será $10
- Función `round_to_next_multiple_of_5()` agregada a `budget_manager.py`

#### Budget Total Personalizado
- **Nuevo flag**: `--total-budget AMOUNT`
- Permite especificar monto exacto del presupuesto total (ej: `--total-budget 100`)
- Si no se especifica:
  - Calcula automáticamente: `costo_últimos_30_días + $10 USD`
  - Redondea al siguiente múltiplo de 5
  - Margen mínimo garantizado de $10 USD
- Ejemplo: Si el costo es $45, el budget será $55 (45 + 10 = 55)
- Ejemplo: Si el costo es $47, el budget será $60 (47 + 10 = 57 → redondeado a 60)

#### Ejemplos de Uso
```bash
# Budget total personalizado de $100
python aws_monitoring_automation.py --emails user@example.com --region us-east-1 --total-budget 100

# Budget calculado automáticamente (costo actual + $10, redondeado)
python aws_monitoring_automation.py --emails user@example.com --region us-east-1
```

### 📝 Documentación
- README.md actualizado con nueva sección de presupuesto personalizado
- Características principales actualizadas con comportamiento de budgets
- Ejemplos de uso del nuevo flag agregados

## [1.2.0] - 2026-02-06

### 🎨 Rebranding

#### Nombre del Proyecto
- **Proyecto renombrado a "Paramo Auto Monitoring"**
- Desarrollado por **Páramo Digital**
- Actualizado banner del script con nuevo nombre
- Actualizadas todas las referencias en documentación

#### Tags y Nomenclatura
- Tag principal cambiado de `AutoMonitoring` a `ParamoAutoMonitoring`
- **Nuevo tag agregado: `Partner: ParamoDigital`** en todos los recursos
- Prefijo de alarmas: `AutoMonitor-` → `ParamoAutoMonitor-`
- Prefijo de presupuestos: `AutoMonitor-` → `ParamoAutoMonitor-`
- Topic SNS: `AutoMonitoring-Alerts-{id}` → `ParamoAutoMonitoring-Alerts-{id}`

#### Recursos Etiquetados
Todos los recursos ahora incluyen:
- `ParamoAutoMonitoring: v1` - Identifica recursos del sistema
- `Partner: ParamoDigital` - Identifica el partner desarrollador

#### Documentación Actualizada
- README.md con nuevo título y branding
- QUICKSTART.md con logo y nombre actualizados
- Todos los ejemplos de comandos actualizados
- TROUBLESHOOTING.md con nuevos nombres de recursos
- CONFIGURATION.md con nuevas constantes de tags

---

## [1.1.0] - 2026-02-06

### ✨ Agregado

#### Modo de Limpieza Completa
- Nuevo flag `--cleanup` para eliminar todos los recursos creados por el script
- Función `cleanup_all_resources()` en script principal
- Método `delete_all_monitoring_alarms()` en AlarmManager
- Método `delete_all_monitoring_budgets()` en BudgetManager
- Método `delete_monitoring_topic()` en SNSManager
- Eliminación en lote de alarmas (hasta 100 por batch)
- Resumen detallado de recursos eliminados
- Validación de cuenta y región antes de limpieza
- Advertencias de seguridad antes de proceder

### 🔧 Mejorado

#### Usabilidad
- Argumento `--emails` ahora es opcional cuando se usa `--cleanup`
- Mejor manejo de errores durante operaciones de limpieza
- Logging detallado de cada recurso eliminado
- Contadores de recursos eliminados por categoría

#### Documentación
- **IMPORTANTE: Actualizada TODA la documentación para especificar `--region` como OBLIGATORIO en el comando**
- Todos los ejemplos ahora incluyen el flag `--region us-east-1`
- Simplificado: ahora se recomienda `--region` en el comando en lugar de variables de entorno
- Actualizado README.md con ejemplos de uso de `--cleanup` y `--region`
- Agregada sección de limpieza en QUICKSTART.md con `--region`
- Actualizado TROUBLESHOOTING.md con ejemplos usando `--region`
- Actualizados ejemplos.sh y ejemplos.ps1 con `--region` en todos los comandos
- Explicación clara de que `--region` es más confiable que variables de entorno

---

## [1.0.0] - 2026-02-06

### ✨ Agregado

#### Funcionalidades Principales
- Sistema completo de escaneo automático de recursos AWS
- Soporte para EC2, RDS, Lambda, ELB, ALB, DynamoDB y ECS
- Creación automática de alarmas de CloudWatch
- Análisis de costos con AWS Cost Explorer
- Creación automática de presupuestos AWS Budgets
- Notificaciones vía SNS con múltiples suscriptores
- Generación de reportes CSV detallados

#### Características Inteligentes
- Detección de alarmas existentes (evita duplicados)
- Detección de presupuestos existentes
- Sistema de tags para identificar recursos creados (`ParamoAutoMonitoring: v1`, `Partner: ParamoDigital`)
- Limpieza automática de alarmas huérfanas
- Detección de ejecuciones previas en la cuenta
- Manejo de recursos existentes

#### Configuración y Personalización
- Configuración centralizada en `config.py`
- Umbrales personalizables por tipo de recurso
- Umbrales de presupuesto configurables [50%, 80%, 100%, 150%]
- Soporte para múltiples regiones
- Soporte para múltiples perfiles AWS

#### Documentación
- README completo con ejemplos
- Guía de inicio rápido (QUICKSTART.md)
- Guía de troubleshooting (TROUBLESHOOTING.md)
- Ejemplos de uso en bash y PowerShell
- Política IAM completa documentada

#### Gestión de Costos
- Análisis de costos totales de la cuenta
- Identificación de top 5 servicios más costosos
- Presupuesto automático para cuenta completa
- Presupuestos individuales para servicios top
- Alertas en múltiples umbrales

#### Reportes
- Reporte CSV con nombre único por cuenta
- Información completa de alarmas creadas
- Información completa de presupuestos
- Resumen de servicios costosos
- Lista de emails suscritos

#### Línea de Comandos
- Argumentos flexibles y bien documentados
- Modo verbose para debugging
- Opción para omitir presupuestos (`--no-budgets`)
- Opción para omitir limpieza (`--no-cleanup`)
- Soporte para regiones y perfiles

#### Módulos Implementados
- `aws_client.py` - Gestión centralizada de clientes AWS
- `resource_scanner.py` - Escaneo de recursos
- `sns_manager.py` - Gestión de topics y suscripciones
- `alarm_manager.py` - Gestión de alarmas CloudWatch
- `cost_analyzer.py` - Análisis de costos
- `budget_manager.py` - Gestión de presupuestos
- `report_generator.py` - Generación de reportes CSV

### 🔒 Seguridad
- Validación de permisos IAM requeridos
- Logging completo de todas las operaciones
- No almacena credenciales en código
- Tags de identificación en todos los recursos
- Manejo seguro de errores

### 📊 Métricas Monitoreadas

#### EC2
- CPU Utilization (> 80%)

#### RDS
- CPU Utilization (> 80%)
- Database Connections (> 80%)

#### Lambda
- Errors (> 5)
- Duration (> 10000ms)

#### ELB/ALB
- UnHealthy Host Count (> 1)
- Target Response Time (> 1s)

#### DynamoDB
- User Errors (> 10)

#### ECS
- CPU Utilization (> 80%)
- Memory Utilization (> 80%)

### 🎯 Presupuestos
- Presupuesto general de cuenta
- Presupuestos individuales para top 5 servicios
- Alertas al 50%, 80%, 100% y 150%

### 📝 Notas
- Requiere Python 3.7+
- Requiere boto3 >= 1.34.0
- Cost Explorer debe estar habilitado para presupuestos
- Correos deben confirmar suscripción SNS

### 🐛 Problemas Conocidos
- Cost Explorer requiere hasta 24h para datos en cuentas nuevas
- Límite de 2 presupuestos gratuitos por cuenta AWS
- SNS requiere confirmación manual de suscripciones

---

## [Futuro] - Planeado

### 🔮 Características Planeadas
- Soporte para más servicios AWS (S3, CloudFront, etc.)
- Configuración vía archivo YAML/JSON
- Dashboard web para visualización
- Integración con Slack/Microsoft Teams
- Exportar configuración a Terraform/CloudFormation
- Análisis de tendencias de costos
- Recomendaciones de optimización
- Soporte para organizaciones AWS
- Modo dry-run (simulación)
- Tests unitarios y de integración

### 🎨 Mejoras Planeadas
- Interfaz CLI mejorada con rich/colorama
- Configuración interactiva
- Validación de configuración
- Reportes en múltiples formatos (HTML, PDF, JSON)
- Notificaciones a múltiples canales
- Histórico de ejecuciones

---

## Versionamiento

Este proyecto usa [Semantic Versioning](https://semver.org/):

- **MAJOR**: Cambios incompatibles con versiones anteriores
- **MINOR**: Nuevas funcionalidades compatibles
- **PATCH**: Correcciones de bugs

---

**Versión actual:** 1.7.0  
**Fecha de lanzamiento:** 10 de febrero de 2026  
**Estado:** Producción estable

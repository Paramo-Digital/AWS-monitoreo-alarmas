# Paramo Auto Monitoring - Guía de Inicio Rápido

**Sistema de Monitoreo Automatizado de AWS by Páramo Digital**

## ⚡ Comenzar en 5 minutos

### 0. Verificación Automática (Recomendado)

**IMPORTANTE:** Antes de comenzar, ejecuta el script de verificación para asegurarte de que todo está configurado correctamente:

```powershell
# Ejecutar script de verificación
python verify_setup.py
```

Este script verificará automáticamente:
- ✅ Versión de Python (3.7+)
- ✅ Paquetes necesarios (boto3, botocore)
- ✅ Archivos del proyecto
- ✅ Credenciales AWS
- ✅ Región configurada
- ✅ Permisos necesarios

Si alguna verificación falla, el script te indicará exactamente qué hacer para corregirlo.

**Si todas las verificaciones pasan (Exit Code: 0)**, puedes proceder directamente al **Paso 3**.

---

### 1. Verificar Requisitos (Manual)

**Nota:** Si ya ejecutaste `verify_setup.py` exitosamente, puedes saltar esta sección.

```bash
# Verificar Python
python --version
# Debe mostrar Python 3.7 o superior

# Verificar AWS CLI configurado
aws sts get-caller-identity
# Debe mostrar tu Account ID
```

### 1.1. Configurar Región AWS (Requerido)

**La forma MÁS CONFIABLE es especificar la región directamente en el comando con `--region`:**

```bash
python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --customer cliente-prd
```

**Regiones AWS comunes:**
- `us-east-1` - Norte de Virginia
- `us-west-2` - Oregón
- `eu-west-1` - Irlanda
- `sa-east-1` - São Paulo

**Alternativa (menos confiable):**

También puedes configurar la región permanentemente con AWS CLI:
```bash
aws configure set default.region us-east-1
```

> **Nota:** La región es OBLIGATORIA. Siempre especifica `--region` en el comando para evitar errores.

### 2. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 3. Ejecutar el Script Principal

**Flujo recomendado completo:**

```powershell
# 1. Verificar requisitos (opcional pero recomendado)
python verify_setup.py

# 2. Ejecutar script principal especificando región y cliente
python aws_monitoring_automation.py --emails tu-email@ejemplo.com otro-email@ejemplo.com --region us-east-1 --customer cliente-prd
```

**Ejecución directa:**
```bash
# Un solo email (--customer es OBLIGATORIO)
python aws_monitoring_automation.py --emails tu-email@ejemplo.com --region us-east-1 --customer cliente-prd

# Múltiples emails (separados por espacios)
python aws_monitoring_automation.py --emails admin@empresa.com devops@empresa.com soporte@empresa.com --region us-east-1 --customer empresa-prd

# Diferentes ambientes
python aws_monitoring_automation.py --emails ops@empresa.com --region us-east-1 --customer empresa-prd
python aws_monitoring_automation.py --emails dev@empresa.com --region us-east-1 --customer empresa-dev
```

**💡 Tip**: El flag `--customer` es **OBLIGATORIO** y debe usar formato `{cliente}-{entorno}`:
- `paramo-prd` → Producción de Páramo
- `paramo-sandbox` → Ambiente sandbox
- `fullmovil-all` → Cuenta única de FullMovil
- `cliente-dev` → Desarrollo de cliente

### 4. Confirmar Suscripción SNS

1. Revisa tu bandeja de entrada
2. Busca email de "AWS Notifications"
3. Haz clic en "Confirm subscription"

### 5. Revisar el Reporte

Los reportes se guardan en carpetas organizadas:

```
accounts/
├── paramo-prd-123456789/              # Con --customer paramo-prd
│   └── monitoring-123456789-us-east-1.csv
└── 987654321/                         # Sin --customer
    └── monitoring-987654321-us-east-1.csv
```

**Formato del CSV:** `monitoring-{accountId}-{region}.csv`

El reporte incluye:
- Fecha de ejecución
- Región de AWS
- Identificador de cliente (si se especificó)
- Alarmas de CloudWatch creadas
- Presupuestos configurados
- Servicios analizados y costos

---

## 🎯 Casos de Uso Comunes

### Caso 1: Primera Ejecución en Cuenta Nueva

```bash
python aws_monitoring_automation.py \
  --emails admin@empresa.com \
  --region us-east-1 \
  --customer empresa-prd \
  --verbose
```

**Qué hace:**
- Escanea todos los recursos
- Crea topic SNS nuevo
- Crea todas las alarmas
- Analiza costos y crea presupuestos
- Genera reporte completo

---

### Caso 2: Re-ejecución (actualización)

```bash
python aws_monitoring_automation.py \
  --emails admin@empresa.com nuevoadmin@empresa.com \
  --region us-east-1 \
  --customer empresa-prd
```

**Qué hace:**
- Reutiliza topic SNS existente
- Detecta alarmas existentes (no duplica)
- Agrega nuevos correos
- Actualiza presupuestos si cambiaron los costos
- Elimina alarmas huérfanas

---

### Caso 3: Solo Monitoreo de Recursos (sin costos)

```bash
python aws_monitoring_automation.py \
  --emails devops@empresa.com \
  --region us-east-1 \
  --customer empresa-dev \
  --no-budgets
```

**Ideal para:**
- Cuentas de desarrollo
- Cuando Cost Explorer no está habilitado
- Solo quieres alarmas de recursos

---

### Caso 4: Monitoreo Multi-Región

```bash
# Primera región: us-east-1
python aws_monitoring_automation.py \
  --emails admin@empresa.com \
  --region us-east-1 \
  --customer empresa-prd

# Segunda región: us-west-2 (misma cuenta)
python aws_monitoring_automation.py \
  --emails admin@empresa.com \
  --region us-west-2 \
  --customer empresa-prd
```

**Comportamiento automático:**
- ✅ Los presupuestos se detectan como existentes (son globales)
- ✅ Las alarmas se crean por región
- ✅ El topic SNS es independiente por región
- ✅ Se genera un CSV por cada región

**⚠️ IMPORTANTE:** Los presupuestos son globales (a nivel de cuenta), no se duplican.

---

### Caso 5: Presupuesto Total Personalizado

```bash
python aws_monitoring_automation.py \
  --emails finance@empresa.com \
  --region us-east-1 \
  --customer empresa-prd \
  --total-budget 500
```

**Ideal para:**
- Controlar presupuesto total de $500 USD
- Budget total fijo (ignora cálculo automático)
- Presupuestos de servicios siguen siendo automáticos (solo servicios > $5)

**Comportamiento sin --total-budget:**
- Costo últimos 30 días + $10 USD (redondeado al múltiplo de 5 siguiente)
- Ejemplo: Si costó $47 → Budget = $60 ($47 + $10 = $57 → $60)

---

### Caso 5: Múltiples Cuentas AWS

```bash
# Producción
python aws_monitoring_automation.py \
  --emails prod-alerts@empresa.com \
  --region us-east-1 \
  --customer empresa-prd \
  --profile prod

# Desarrollo  
python aws_monitoring_automation.py \
  --emails dev-alerts@empresa.com \
  --region us-west-2 \
  --customer empresa-dev \
  --profile dev

# Staging
python aws_monitoring_automation.py \
  --emails staging-alerts@empresa.com \
  --region us-east-1 \
  --customer empresa-staging \
  --profile staging
```

**Resultado:**
- `monitoring-111111111111.csv` (producción)
- `monitoring-222222222222.csv` (desarrollo)
- `monitoring-333333333333.csv` (staging)

---

## 🔍 ¿Qué Recursos se Monitorean?

| Servicio | Métricas | Umbral por Defecto |
|----------|----------|-------------------|
| **EC2** | CPU Utilization | > 80% |
| **RDS** | CPU Utilization, Connections | > 80% |
| **Lambda** | Errors, Duration | > 5 errores, > 10s |
| **ELB/ALB** | UnHealthy Hosts | > 1 |
| **DynamoDB** | User Errors | > 10 |
| **ECS** | CPU/Memory Utilization | > 80% |

---

## 💰 Presupuestos Automáticos

El script crea presupuestos para:

1. **Costo Total de la Cuenta**
2. **Top 5 Servicios más costosos** (ej: EC2, RDS, Lambda, etc.)

Con alertas al:
- 50% del presupuesto
- 80% del presupuesto
- 100% del presupuesto
- 150% del presupuesto

---

## 📧 Gestión de Correos

### Agregar Nuevos Correos

```bash
# Bash/Linux/Mac
python aws_monitoring_automation.py \
  --emails email1@empresa.com email2@empresa.com email3@empresa.com \
  --region us-east-1 \
  --customer empresa-prd

# PowerShell/Windows
python aws_monitoring_automation.py `
  --emails email1@empresa.com email2@empresa.com email3@empresa.com `
  --region us-east-1 `
  --customer empresa-prd

# Todos en una línea
python aws_monitoring_automation.py --emails admin@empresa.com ops@empresa.com dev@empresa.com --region us-east-1 --customer empresa-prd
```

Los nuevos correos se agregan automáticamente. Los existentes no se duplican.

### ⚠️ Importante

Cada nuevo correo debe confirmar la suscripción:
1. Revisa inbox/spam
2. Busca "AWS Notification - Subscription Confirmation"
3. Clic en el link de confirmación

Sin confirmación, **no recibirán alertas**.

---

## 🎨 Personalización Rápida

### Cambiar Umbrales de CPU para EC2

Edita [config.py](config.py):

```python
ALARM_CONFIGS = {
    "EC2": {
        "metrics": [
            {
                "name": "CPUUtilization",
                "threshold": 90,  # Cambiar de 80 a 90
                # ...
            }
        ]
    }
}
```

### Cambiar Umbrales de Presupuesto

```python
BUDGET_THRESHOLDS = [60, 85, 100, 200]  # Personalizar
```

---

## 🔄 Flujo del Script

```
1. Conectar a AWS
2. Escanear recursos (EC2, RDS, Lambda, etc.)
3. Crear/reutilizar topic SNS
4. Suscribir correos electrónicos
5. Crear alarmas CloudWatch
6. Eliminar alarmas huérfanas
7. Analizar costos (si --no-budgets no está activo)
8. Crear presupuestos
9. Generar reporte CSV
10. Mostrar resumen
```

---

## ✅ Checklist Post-Ejecución

- [ ] Script ejecutado sin errores
- [ ] Archivo CSV generado
- [ ] Topic SNS visible en consola AWS
- [ ] Correos recibieron confirmación
- [ ] Correos confirmaron suscripción ✉️
- [ ] Alarmas visibles en CloudWatch
- [ ] Presupuestos visibles en AWS Budgets

---

## 🚨 Solución Rápida de Problemas

### Error: "Cost Explorer no habilitado"

```bash
# Solución: Omitir presupuestos
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --region us-east-1 \
  --customer cliente-prd \
  --no-budgets
```

### Error: "AccessDenied"

**Causa**: Faltan permisos IAM

**Solución**: Agregar permisos (ver README.md sección de Permisos)

### No recibo alertas

**Causa**: No confirmaste la suscripción SNS

**Solución**: Revisa tu correo y confirma

---

## 📊 Interpretar el Reporte CSV

El CSV tiene 5 secciones principales:

1. **Header**: Info de cuenta y costo total
2. **Correos**: Lista de emails suscritos
3. **Servicios**: Top servicios por costo
4. **Alarmas CloudWatch**: Detalles de cada alarma
5. **Presupuestos**: Detalles de budgets creados
6. **Resumen**: Totales

---

## 🔒 Buenas Prácticas

✅ **Hacer:**
- **Ejecutar `verify_setup.py` SIEMPRE antes del script principal**
- Ejecutar con `--verbose` la primera vez
- Confirmar todas las suscripciones SNS
- Revisar el CSV generado
- Guardar CSVs de diferentes cuentas
- Personalizar umbrales en config.py

❌ **No hacer:**
- Ejecutar sin permisos adecuados
- Ignorar errores de permisos
- Commitear credenciales AWS
- Ejecutar en producción sin probar antes

---

## 🧹 Limpieza de Recursos

### ¿Necesitas eliminar todo lo creado por el script?

Usa el modo `--cleanup` para eliminar **TODOS** los recursos:

```powershell
# PowerShell
python aws_monitoring_automation.py --cleanup --region us-east-1
```

```bash
# Bash
python aws_monitoring_automation.py --cleanup --region us-east-1
```

Esto eliminará:
- ✓ Todas las alarmas de CloudWatch con prefijo `ParamoAutoMonitor-` (de la región especificada)
- ✓ El topic SNS de monitoreo y todas sus suscripciones (de la región especificada)
- ✓ Los archivos CSV de reporte (de la región especificada)
- ⚠️ Los presupuestos con prefijo `ParamoAutoMonitor-` **solo si no hay otras regiones activas**

**Nota:** No necesitas especificar `--emails` cuando usas `--cleanup`.

### Cleanup Multi-Región

Si has ejecutado el script en múltiples regiones:

```bash
# Cleanup de us-east-1 (primera región)
python aws_monitoring_automation.py --cleanup --region us-east-1
# → Alarmas y SNS eliminados
# → Presupuestos NO eliminados (us-west-2 sigue activa)

# Cleanup de us-west-2 (última región)
python aws_monitoring_automation.py --cleanup --region us-west-2
# → Alarmas y SNS eliminados
# → Presupuestos SÍ eliminados (no hay más regiones activas)
```

**⚠️ IMPORTANTE:** Los presupuestos son globales (a nivel de cuenta AWS). Solo se eliminan cuando haces cleanup de la última región activa.

---

## 📱 Próximos Pasos

Después de la primera ejecución exitosa:

1. **Personaliza umbrales** en config.py
2. **Ejecuta en otras cuentas** con diferentes perfiles
3. **Programa ejecuciones periódicas** (opcional)
4. **Revisa alarmas** en consola CloudWatch
5. **Monitorea presupuestos** en AWS Budgets

---

## 💡 Tips

- **Ejecuta siempre `python verify_setup.py` antes de usar el script principal**
- **Especifica SIEMPRE la región con `--region us-east-1`** (obligatorio)
- Usa `--verbose` para debugging
- Usa `--no-budgets` si Cost Explorer no está habilitado
- Cada cuenta genera su propio CSV
- El script es idempotente (puedes ejecutarlo múltiples veces)
- Las alarmas respetan las existentes

---

## 🆘 Ayuda

Si algo no funciona:

1. **Ejecuta primero `python verify_setup.py`** para identificar el problema
2. Ejecuta con `--verbose`
3. Revisa los logs
4. Verifica permisos IAM
5. Consulta README.md completo

**¿Todo bien?** ¡Felicidades! Tu cuenta ahora tiene monitoreo automatizado 🎉

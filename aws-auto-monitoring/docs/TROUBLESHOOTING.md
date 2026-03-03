# Guía de Troubleshooting

## 📋 Tabla de Contenidos

1. [Problemas de Instalación](#problemas-de-instalación)
2. [Problemas de Permisos](#problemas-de-permisos)
3. [Problemas con Cost Explorer](#problemas-con-cost-explorer)
4. [Problemas con SNS](#problemas-con-sns)
5. [Problemas con Alarmas](#problemas-con-alarmas)
6. [Problemas con Presupuestos](#problemas-con-presupuestos)
7. [Problemas de Red](#problemas-de-red)
8. [Problemas Generales](#problemas-generales)
9. [Limpieza de Recursos](#limpieza-de-recursos)

---

## 🔧 Problemas de Instalación

### Error: "pip: command not found"

**Síntoma:**
```
'pip' no se reconoce como un comando interno o externo
```

**Solución:**
```bash
# Windows
python -m pip install -r requirements.txt

# Linux/Mac
python3 -m pip install -r requirements.txt
```

---

### Error: "ModuleNotFoundError: No module named 'boto3'"

**Causa:** Boto3 no está instalado

**Solución:**
```bash
pip install boto3 botocore
```

---

### Error: Versión de Python incompatible

**Síntoma:**
```
SyntaxError: invalid syntax
```

**Causa:** Python < 3.7

**Solución:**
```bash
# Verificar versión
python --version

# Instalar Python 3.7+ desde python.org
# O usar pyenv/conda
```

---

## 🔐 Problemas de Permisos

### Error: "AccessDeniedException"

**Síntoma:**
```
An error occurred (AccessDeniedException) when calling the DescribeInstances operation
```

**Causa:** Faltan permisos IAM

**Solución:**

1. Verificar permisos actuales:
```bash
aws iam get-user
aws iam list-attached-user-policies --user-name TU_USUARIO
```

2. Agregar política necesaria (ver README.md)

3. O ejecutar con un rol/usuario con permisos de administrador (temporalmente)

---

### Error: "User is not authorized to perform: budgets:CreateBudget"

**Solución Temporal:**
```bash
# Ejecutar sin presupuestos
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --no-budgets
```

**Solución Permanente:**
Agregar permisos de Budgets al usuario:
```json
{
    "Effect": "Allow",
    "Action": [
        "budgets:*"
    ],
    "Resource": "*"
}
```

---

### Error: "Access Denied" al crear alarmas

**Causa:** Sin permisos CloudWatch

**Solución:**
```json
{
    "Effect": "Allow",
    "Action": [
        "cloudwatch:PutMetricAlarm",
        "cloudwatch:DescribeAlarms",
        "cloudwatch:DeleteAlarms",
        "cloudwatch:TagResource"
    ],
    "Resource": "*"
}
```

---

## 💰 Problemas con Cost Explorer

### Error: "Cost Explorer is not enabled"

**Síntoma:**
```
Error obteniendo costo total: Cost Explorer puede no estar habilitado
```

**Causa:** Cost Explorer no está habilitado en la cuenta

**Solución 1 - Habilitar Cost Explorer:**
1. Ir a AWS Console → Billing → Cost Explorer
2. Clic en "Enable Cost Explorer"
3. Esperar 24 horas para datos
4. Ejecutar el script nuevamente

**Solución 2 - Omitir presupuestos:**
```bash
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --no-budgets
```

---

### Error: "No cost data available"

**Causa:** Cuenta muy nueva o sin actividad

**Síntoma:**
```
Costo mensual estimado: $0.00
```

**Solución:**
El script continuará y creará presupuestos con valor por defecto ($100). Puedes:

1. Esperar unos días para que se acumulen datos
2. Editar manualmente los presupuestos en la consola AWS

---

## 📧 Problemas con SNS

### Error: "Invalid parameter: Email"

**Causa:** Formato de email inválido

**Solución:**
```bash
# ✅ Correcto
--emails usuario@ejemplo.com

# ❌ Incorrecto
--emails usuario
--emails @ejemplo.com
```

---

### No recibo correos de confirmación

**Posibles causas:**

1. **Email en spam**
   - Revisa carpeta de spam/junk
   - Busca "AWS Notifications"

2. **Email mal escrito**
   ```bash
   # Verificar emails en el script
   python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --verbose
   ```

3. **Restricciones de SNS**
   - Algunas cuentas tienen límites de envío
   - Verificar en AWS Console → SNS → Topics

**Solución:**
```bash
# Re-ejecutar con email correcto
python aws_monitoring_automation.py --emails correcto@email.com --region us-east-1
```

---

### Error: "Topic ARN is not valid"

**Causa:** Región incorrecta

**Solución:**
```bash
# Especificar región explícitamente
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --region us-east-1
```

---

## 🚨 Problemas con Alarmas

### Error: "Alarm already exists"

**Síntoma:** El script dice que la alarma ya existe

**Comportamiento esperado:** El script detecta alarmas existentes y no las duplica

**No es un error**, es una característica. El script agregará:
```
status: 'Existing'
```

---

### Alarmas no se disparan

**Verificar:**

1. **Alarma creada correctamente**
   ```bash
   aws cloudwatch describe-alarms --alarm-names ParamoAutoMonitor-EC2-i-xxxx-CPUUtilization
   ```

2. **Topic SNS correcto**
   - Alarma debe tener el topic ARN
   - Topic debe tener suscripciones confirmadas

3. **Métrica tiene datos**
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/EC2 \
     --metric-name CPUUtilization \
     --dimensions Name=InstanceId,Value=i-xxxx \
     --start-time 2024-01-01T00:00:00Z \
     --end-time 2024-01-02T00:00:00Z \
     --period 3600 \
     --statistics Average
   ```

4. **Umbral realista**
   - CPU > 80% puede no alcanzarse nunca
   - Ajustar umbrales en config.py

---

### ℹ️ Alarmas en estado "INSUFFICIENT_DATA"

**Síntoma:** Algunas alarmas permanecen en estado "Datos insuficientes"

**Esto es NORMAL** para ciertos recursos:

**Lambda:**
- Métricas `Errors` y `Duration` solo tienen datos cuando la función SE EJECUTA
- Si la Lambda nunca se ejecuta o se ejecuta raramente → INSUFFICIENT_DATA

**ECS:**
- Métricas `CPUUtilization` y `MemoryUtilization` requieren TAREAS ACTIVAS
- Si el cluster está vacío → INSUFFICIENT_DATA

**Solución automática implementada (v1.7.0+):**

✅ El sistema verifica datos en los últimos 7 días antes de crear alarmas
✅ Alarmas sin datos se OMITEN automáticamente
✅ Configuración `TreatMissingData: 'notBreaching'` evita alertas cuando no hay datos

**Mensaje en la salida:**
```
Alarmas creadas: 45
Alarmas omitidas (sin datos recientes): 8
  - Lambda-funcion-inactiva-Errors (sin datos en últimos 7 días)
  - ECS-cluster-vacio-CPUUtilization (sin datos en últimos 7 días)
```

**Si deseas crear alarmas SIN verificación:**

Edita `config.py` y cambia `check_data_availability` a `False`:

```python
"Lambda": {
    "metrics": [
        {
            "name": "Errors",
            "check_data_availability": False  # Crear siempre
        }
    ]
}
```

---

### Alarmas creadas pero no aparecen en consola

**Causa:** Región incorrecta

**Solución:**
1. Verificar región del script
2. En AWS Console, cambiar a la región correcta
3. Buscar alarmas con prefijo "ParamoAutoMonitor-"

---

## 💳 Problemas con Presupuestos

### ℹ️ Los presupuestos aparecen como "Existing" en una región diferente

**Comportamiento:** 
```
Presupuesto ya existe: ParamoAutoMonitor-Total-Budget
```

**Esto es NORMAL y CORRECTO:**

Los presupuestos de AWS son **globales a nivel de cuenta**, no por región. 

**Ejemplo:**
```bash
# Primera ejecución en us-east-1
python aws_monitoring_automation.py --emails admin@example.com --region us-east-1 --customer cliente-prd
# → Presupuestos CREADOS

# Segunda ejecución en us-west-2 (misma cuenta)
python aws_monitoring_automation.py --emails admin@example.com --region us-west-2 --customer cliente-prd
# → Presupuestos detectados como EXISTENTES (no se recrean)
```

**No requiere acción:** El script funciona correctamente.

---

### Los presupuestos no se eliminan durante cleanup

**Comportamiento:**
```
⚠️  Los presupuestos NO se eliminarán porque hay regiones activas: us-west-2
```

**Esto es NORMAL y CORRECTO:**

El script protege los presupuestos globales si hay otras regiones activas.

**Ejemplo:**
```bash
# Monitoreo activo en us-east-1 y us-west-2
# Cleanup de us-east-1
python aws_monitoring_automation.py --cleanup --region us-east-1
# → Presupuestos NO eliminados (us-west-2 sigue activa)

# Cleanup de us-west-2 (última región)
python aws_monitoring_automation.py --cleanup --region us-west-2
# → Presupuestos SÍ eliminados
```

**Para eliminar presupuestos manualmente:**
1. Hacer cleanup de TODAS las regiones activas
2. O eliminar manualmente desde AWS Console → Budgets

---

### Error: "Budget limit already exists"

**Causa:** Ya existe un presupuesto con ese nombre

**Comportamiento esperado:** El script detecta presupuestos existentes

**Solución:** No hacer nada, el script manejará correctamente

---

### Presupuestos no notifican

**Verificar:**

1. **Suscripciones SNS confirmadas**
   - Correos deben estar confirmados

2. **Umbrales correctos**
   - Revisar en AWS Console → Budgets

3. **Presupuesto activo**
   ```bash
   aws budgets describe-budgets --account-id ACCOUNT_ID
   ```

---

### No se pueden crear más presupuestos

**Síntoma:**
```
LimitExceededException: Budget limit reached
```

**Causa:** Límite de presupuestos gratuitos alcanzado (2 por cuenta)

**Solución:**
1. Eliminar presupuestos antiguos manualmente
2. O usar `--no-budgets` para omitir

---

## 🌐 Problemas de Red

### Error: "Could not connect to the endpoint URL"

**Causa:** Problemas de conectividad o región inválida

**Soluciones:**

1. **Verificar conectividad**
   ```bash
   ping ec2.amazonaws.com
   ```

2. **Verificar región**
   ```bash
   aws configure get region
   ```

3. **Usar proxy si es necesario**
   ```bash
   export HTTP_PROXY=http://proxy:port
   export HTTPS_PROXY=http://proxy:port
   ```

---

### Timeout errors

**Síntoma:**
```
ReadTimeoutError: Read timed out
```

**Solución:**
```bash
# Configurar timeout más alto
export AWS_METADATA_SERVICE_TIMEOUT=10
export AWS_METADATA_SERVICE_NUM_ATTEMPTS=3
```

---

## 🐛 Problemas Generales

### Script se congela/cuelga

**Posibles causas:**

1. **Muchos recursos**
   - El escaneo puede tardar en cuentas grandes
   - Usar `--verbose` para ver progreso

2. **Problemas de red**
   - Timeouts de API
   - Ver sección de problemas de red

3. **Operación bloqueada**
   - Puede estar esperando confirmación
   - Revisar logs

---

### Error: "No credentials found"

**Síntoma:**
```
NoCredentialsError: Unable to locate credentials
```

**Solución:**
```bash
# Opción 1: Configurar AWS CLI
aws configure

# Opción 2: Usar perfil específico
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --profile mi-perfil

# Opción 3: Variables de entorno
export AWS_ACCESS_KEY_ID=xxx
export AWS_SECRET_ACCESS_KEY=yyy
export AWS_DEFAULT_REGION=us-east-1
```

---

### Error: "Region not specified"

**Solución:**
```bash
# Especificar región
python aws_monitoring_automation.py \
  --emails tu@email.com \
  --region us-east-1

# O configurar por defecto
aws configure set default.region us-east-1
```

---

### Archivo CSV no se genera

**Verificar:**

1. **Permisos de escritura**
   ```bash
   # ¿Puedes escribir en el directorio?
   touch test.txt
   ```

2. **Error durante ejecución**
   ```bash
   # Ejecutar con verbose
   python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --verbose
   ```

3. **Script completó correctamente**
   - Revisar logs para errores

---

### Reporte CSV vacío o incompleto

**Causa:** Script terminó prematuramente

**Solución:**
1. Ejecutar con `--verbose`
2. Revisar errores en logs
3. Corregir errores y re-ejecutar

---

## 🔍 Debugging Avanzado

### Habilitar logging detallado de boto3

```python
# Agregar al inicio del script
import logging

logging.basicConfig(level=logging.DEBUG)
boto3.set_stream_logger('boto3', logging.DEBUG)
```

---

### Ver llamadas API exactas

```bash
# Activar debug de AWS CLI
export AWS_CLI_DEBUG=1

# Ejecutar script
python aws_monitoring_automation.py --emails tu@email.com --region us-east-1
```

---

### Verificar estado de recursos AWS

```bash
# Topic SNS
aws sns list-topics

# Alarmas CloudWatch
aws cloudwatch describe-alarms --alarm-name-prefix "ParamoAutoMonitor"

# Presupuestos
aws budgets describe-budgets --account-id $(aws sts get-caller-identity --query Account --output text)

# Cost Explorer
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-01-31 \
  --granularity MONTHLY \
  --metrics UnblendedCost
```

---

## 📞 Contacto y Soporte

Si ninguna solución funciona:

1. **Recopilar información:**
   ```bash
   python --version
   pip list | grep boto
   aws --version
   cat ~/.aws/config
   ```

2. **Ejecutar con verbose:**
   ```bash
   python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --verbose > output.log 2>&1
   ```

3. **Revisar permisos IAM**

4. **Verificar límites de servicio**

---

## ✅ Checklist de Diagnóstico

Antes de reportar un problema, verifica:

- [ ] Python 3.7+ instalado
- [ ] Boto3 instalado (`pip list | grep boto3`)
- [ ] Credenciales AWS configuradas (`aws sts get-caller-identity`)
- [ ] Permisos IAM adecuados
- [ ] Cost Explorer habilitado (si usas budgets)
- [ ] Ejecutado con `--verbose`
- [ ] Logs revisados
- [ ] Red funcionando (`ping ec2.amazonaws.com`)
- [ ] Región correcta especificada

---

## 🧹 Limpieza de Recursos

### ¿Cómo elimino todos los recursos creados por el script?

**Usa el modo `--cleanup`:**

```bash
# PowerShell
python aws_monitoring_automation.py --cleanup --region us-east-1

# Bash
python aws_monitoring_automation.py --cleanup --region us-east-1
```

Esto eliminará:
- Todas las alarmas de CloudWatch con prefijo `ParamoAutoMonitor-`
- Todos los presupuestos con prefijo `ParamoAutoMonitor-`
- El topic SNS de monitoreo y sus suscripciones

---

### Errores durante la limpieza

**Síntoma:**
```
Error eliminando alarmas/presupuestos/topic SNS
```

**Causas comunes:**
1. Permisos insuficientes para eliminar recursos
2. Recursos en uso o protegidos
3. Región incorrecta

**Solución:**

```bash
# 1. Ejecutar con verbose para ver detalles
python aws_monitoring_automation.py --cleanup --verbose

# 2. Verificar permisos IAM necesarios:
#    - cloudwatch:DeleteAlarms
#    - budgets:DeleteBudget
#    - sns:DeleteTopic
#    - sns:Unsubscribe
#    - sns:ListSubscriptionsByTopic

# 3. Verificar región correcta
aws configure get region

# 4. Eliminar manualmente si es necesario
aws cloudwatch delete-alarms --alarm-names ParamoAutoMonitor-EC2-i-xxxxx-CPUUtilization
aws sns delete-topic --topic-arn arn:aws:sns:us-east-1:123456789:ParamoAutoMonitoring-Alerts-123456789
```

---

### Limpieza parcial

**¿Qué pasa si solo se eliminaron algunas alarmas?**

El script continúa con las demás operaciones aunque algunas fallen.
Cada recurso se intenta eliminar independientemente.

**Para verificar qué quedó:**
```bash
# Listar alarmas restantes
aws cloudwatch describe-alarms --region us-east-1 --query 'MetricAlarms[?starts_with(AlarmName, `ParamoAutoMonitor-`)].AlarmName'

# Listar presupuestos restantes (budgets son globales, no regionales)
aws budgets describe-budgets --account-id YOUR_ACCOUNT_ID --query 'Budgets[?starts_with(BudgetName, `ParamoAutoMonitor-`)].BudgetName'

# Listar topics SNS
aws sns list-topics --region us-east-1 --query 'Topics[?contains(TopicArn, `ParamoAutoMonitoring`)].TopicArn'
```

---

### ¿Cómo limpiar después de pruebas?

**Mejor práctica para testing:**

```bash
# 1. Ejecutar el script de prueba
python aws_monitoring_automation.py --emails test@example.com --region us-east-1

# 2. Revisar lo creado
cat monitoring-*.csv

# 3. Limpiar todo cuando termines
python aws_monitoring_automation.py --cleanup --region us-east-1

# 4. Verificar limpieza
python aws_monitoring_automation.py --cleanup --region us-east-1 --verbose
```

---

### Limpieza en múltiples regiones

**Si ejecutaste el script en varias regiones:**

```bash
# Limpiar en cada región
python aws_monitoring_automation.py --cleanup --region us-east-1

python aws_monitoring_automation.py --cleanup --region us-west-2

python aws_monitoring_automation.py --cleanup --region eu-west-1
```

**Nota:** Presupuestos son globales (no por región), pero alarmas y SNS son regionales.

---

## 🎯 Comandos Útiles

```bash
# Ver cuenta actual
aws sts get-caller-identity

# Ver región actual
aws configure get region

# Listar perfiles
aws configure list-profiles

# Verificar instalación de boto3
python -c "import boto3; print(boto3.__version__)"

# Limpiar cache de Python
find . -type d -name __pycache__ -exec rm -rf {} +

# Verificar sintaxis del script
python -m py_compile aws_monitoring_automation.py
```

---

**Última actualización:** Febrero 2026

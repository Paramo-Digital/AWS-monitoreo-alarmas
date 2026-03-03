# Ejemplos de uso del sistema de monitoreo automatizado de AWS
# PowerShell

# ============================================================
# EJEMPLO 1: Uso básico con un solo correo
# ============================================================
Write-Host "Ejemplo 1: Uso básico" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-east-1 `
  --customer cliente-prd

# ============================================================
# EJEMPLO 2: Múltiples correos electrónicos
# ============================================================
Write-Host "`nEjemplo 2: Múltiples correos" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails admin@empresa.com devops@empresa.com monitoring@empresa.com `
  --region us-east-1 `
  --customer empresa-prd

# ============================================================
# EJEMPLO 3: Especificar región específica
# ============================================================
Write-Host "`nEjemplo 3: Región específica" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-west-2 `
  --customer cliente-prd

# ============================================================
# EJEMPLO 4: Usar perfil de AWS específico
# ============================================================
Write-Host "`nEjemplo 4: Perfil específico" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-east-1 `
  --customer cliente-prd `
  --profile produccion

# ============================================================
# EJEMPLO 5: Solo alarmas, sin presupuestos
# ============================================================
Write-Host "`nEjemplo 5: Solo alarmas" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-east-1 `
  --customer cliente-dev `
  --no-budgets

# ============================================================
# EJEMPLO 6: Sin limpieza de recursos huérfanos
# ============================================================
Write-Host "`nEjemplo 6: Sin limpieza" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-east-1 `
  --customer cliente-prd `
  --no-cleanup

# ============================================================
# EJEMPLO 7: Modo verbose para debugging
# ============================================================
Write-Host "`nEjemplo 7: Modo verbose" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails usuario@ejemplo.com `
  --region us-east-1 `
  --customer cliente-prd `
  --verbose

# ============================================================
# EJEMPLO 8: Configuración completa para producción
# ============================================================
Write-Host "`nEjemplo 8: Producción completo" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails ops-team@empresa.com alerts@empresa.com `
  --region us-east-1 `
  --customer empresa-prd `
  --profile produccion `
  --verbose

# ============================================================
# EJEMPLO 9: Desarrollo sin presupuestos, sin limpieza
# ============================================================
Write-Host "`nEjemplo 9: Ambiente de desarrollo" -ForegroundColor Green
python aws_monitoring_automation.py `
  --emails dev-team@empresa.com `
  --region us-east-1 `
  --customer empresa-dev `
  --profile desarrollo `
  --no-budgets `
  --no-cleanup

# ============================================================
# EJEMPLO 10: Ejecutar en múltiples cuentas
# ============================================================
Write-Host "`nEjemplo 10: Múltiples cuentas" -ForegroundColor Green

# Cuenta 1
Write-Host "  - Procesando cuenta de producción..." -ForegroundColor Yellow
python aws_monitoring_automation.py `
  --emails team@empresa.com `
  --customer empresa-prd `
  --profile cuenta-produccion `
  --region us-east-1

# Cuenta 2
Write-Host "  - Procesando cuenta de desarrollo..." -ForegroundColor Yellow
python aws_monitoring_automation.py `
  --emails team@empresa.com `
  --customer empresa-dev `
  --profile cuenta-desarrollo `
  --region us-west-2

# Cuenta 3
Write-Host "  - Procesando cuenta de staging..." -ForegroundColor Yellow
python aws_monitoring_automation.py `
  --emails team@empresa.com `
  --customer empresa-stg `
  --profile cuenta-staging `
  --region eu-west-1

# ============================================================
# EJEMPLO 11: Limpieza de recursos
# ============================================================
Write-Host "`nEjemplo 11: Limpieza completa" -ForegroundColor Green
Write-Host "⚠️  ADVERTENCIA: Esto eliminará TODAS las alarmas, presupuestos y topic SNS" -ForegroundColor Yellow

# Limpieza básica
python aws_monitoring_automation.py --cleanup --region us-east-1

# Limpieza con perfil específico
python aws_monitoring_automation.py --cleanup --region us-east-1 --profile production

# Limpieza con logs detallados
python aws_monitoring_automation.py --cleanup --region us-east-1 --verbose

Write-Host "`nTodos los ejemplos completados" -ForegroundColor Cyan
Write-Host "Los reportes se generaron como monitoring-(account-id).csv" -ForegroundColor Cyan

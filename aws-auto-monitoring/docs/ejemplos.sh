#!/bin/bash
# Ejemplos de uso del sistema de monitoreo automatizado de AWS

# ============================================================
# EJEMPLO 1: Uso básico con un solo correo
# ============================================================
echo "Ejemplo 1: Uso básico"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-east-1 \
  --customer cliente-prd

# ============================================================
# EJEMPLO 2: Múltiples correos electrónicos
# ============================================================
echo "Ejemplo 2: Múltiples correos"
python aws_monitoring_automation.py \
  --emails admin@empresa.com devops@empresa.com monitoring@empresa.com \
  --region us-east-1 \
  --customer empresa-prd

# ============================================================
# EJEMPLO 3: Especificar región específica
# ============================================================
echo "Ejemplo 3: Región específica"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-west-2 \
  --customer cliente-prd

# ============================================================
# EJEMPLO 4: Usar perfil de AWS específico
# ============================================================
echo "Ejemplo 4: Perfil específico"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-east-1 \
  --customer cliente-prd \
  --profile produccion

# ============================================================
# EJEMPLO 5: Solo alarmas, sin presupuestos
# ============================================================
echo "Ejemplo 5: Solo alarmas"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-east-1 \
  --customer cliente-dev \
  --no-budgets

# ============================================================
# EJEMPLO 6: Sin limpieza de recursos huérfanos
# ============================================================
echo "Ejemplo 6: Sin limpieza"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-east-1 \
  --customer cliente-prd \
  --no-cleanup

# ============================================================
# EJEMPLO 7: Modo verbose para debugging
# ============================================================
echo "Ejemplo 7: Modo verbose"
python aws_monitoring_automation.py \
  --emails usuario@ejemplo.com \
  --region us-east-1 \
  --customer cliente-prd \
  --verbose

# ============================================================
# EJEMPLO 8: Configuración completa para producción
# ============================================================
echo "Ejemplo 8: Producción completo"
python aws_monitoring_automation.py \
  --emails ops-team@empresa.com alerts@empresa.com \
  --region us-east-1 \
  --customer empresa-prd \
  --profile produccion \
  --verbose

# ============================================================
# EJEMPLO 9: Desarrollo sin presupuestos, sin limpieza
# ============================================================
echo "Ejemplo 9: Ambiente de desarrollo"
python aws_monitoring_automation.py \
  --emails dev-team@empresa.com \
  --region us-east-1 \
  --customer empresa-dev \
  --profile desarrollo \
  --no-budgets \
  --no-cleanup

# ============================================================
# EJEMPLO 10: Ejecutar en múltiples cuentas
# ============================================================
echo "Ejemplo 10: Múltiples cuentas"

# Cuenta 1
python aws_monitoring_automation.py \
  --emails team@empresa.com \
  --customer empresa-prd \
  --profile cuenta-produccion \
  --region us-east-1

# Cuenta 2
python aws_monitoring_automation.py \
  --emails team@empresa.com \
  --customer empresa-dev \
  --profile cuenta-desarrollo \
  --region us-west-2

# Cuenta 3
python aws_monitoring_automation.py \
  --emails team@empresa.com \
  --customer empresa-stg \
  --profile cuenta-staging \
  --region eu-west-1

# ============================================================
# EJEMPLO 11: Limpieza de recursos
# ============================================================
echo "Ejemplo 11: Limpieza completa"
echo "⚠️  ADVERTENCIA: Esto eliminará TODAS las alarmas, presupuestos y topic SNS"

# Limpieza básica
python aws_monitoring_automation.py --cleanup --region us-east-1

# Limpieza con perfil específico
python aws_monitoring_automation.py --cleanup --region us-east-1 --profile production

# Limpieza con logs detallados
python aws_monitoring_automation.py --cleanup --region us-east-1 --verbose

echo "Todos los ejemplos completados"
echo "Los reportes se generaron como monitoring-(account-id).csv"

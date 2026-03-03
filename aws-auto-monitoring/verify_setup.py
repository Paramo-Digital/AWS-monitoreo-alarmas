#!/usr/bin/env python3
"""
Script de verificación previo a la ejecución
Verifica que todos los requisitos estén cumplidos antes de ejecutar el sistema de monitoreo
"""

import sys
import subprocess
import importlib.util
import os

def print_header(text):
    """Imprime un encabezado formateado"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)

def print_result(check_name, passed, message=""):
    """Imprime el resultado de una verificación"""
    status = "✓ PASS" if passed else "✗ FAIL"
    color = "\033[92m" if passed else "\033[91m"
    reset = "\033[0m"
    
    print(f"{color}{status}{reset} - {check_name}")
    if message:
        print(f"      → {message}")
    
    return passed

def check_python_version():
    """Verifica la versión de Python"""
    version = sys.version_info
    required = (3, 7)
    
    passed = version >= required
    message = f"Python {version.major}.{version.minor}.{version.micro}"
    
    if not passed:
        message += f" (Se requiere >= {required[0]}.{required[1]})"
    
    return print_result("Versión de Python", passed, message)

def check_package(package_name):
    """Verifica si un paquete de Python está instalado"""
    spec = importlib.util.find_spec(package_name)
    
    if spec is not None:
        try:
            module = importlib.import_module(package_name)
            version = getattr(module, '__version__', 'unknown')
            return print_result(f"Paquete {package_name}", True, f"v{version}")
        except Exception as e:
            return print_result(f"Paquete {package_name}", False, str(e))
    else:
        return print_result(f"Paquete {package_name}", False, "No instalado")

def get_aws_region():
    """Obtiene la región de AWS de variables de entorno o configuración"""
    # Intentar obtener región de variables de entorno
    region = os.environ.get('AWS_REGION') or os.environ.get('AWS_DEFAULT_REGION')
    
    if region:
        return region
    
    # Intentar obtener de la sesión de boto3
    try:
        import boto3
        session = boto3.Session()
        region = session.region_name
        return region
    except:
        return None

def check_aws_credentials():
    """Verifica las credenciales de AWS"""
    try:
        import boto3
        region = get_aws_region()
        
        # Crear cliente con región si está disponible
        if region:
            sts = boto3.client('sts', region_name=region)
        else:
            sts = boto3.client('sts')
        
        identity = sts.get_caller_identity()
        
        account = identity.get('Account')
        arn = identity.get('Arn')
        
        return print_result("Credenciales AWS", True, 
                          f"Account: {account}\n      ARN: {arn}")
    except Exception as e:
        return print_result("Credenciales AWS", False, str(e))

def check_aws_region():
    """Verifica la región de AWS configurada"""
    try:
        region = get_aws_region()
        
        if region:
            return print_result("Región AWS", True, region)
        else:
            msg = "No configurada. Usa:\n"
            msg += "      PowerShell: $env:AWS_REGION = 'us-east-1'\n"
            msg += "      Bash: export AWS_REGION='us-east-1'\n"
            msg += "      O: aws configure set default.region us-east-1"
            return print_result("Región AWS", False, msg)
    except Exception as e:
        return print_result("Región AWS", False, str(e))

def check_cost_explorer():
    """Verifica si Cost Explorer está accesible"""
    try:
        import boto3
        from datetime import datetime, timedelta
        
        region = get_aws_region()
        
        # Cost Explorer normalmente usa us-east-1
        if region:
            ce = boto3.client('ce', region_name='us-east-1')
        else:
            ce = boto3.client('ce', region_name='us-east-1')
        
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=1)
        
        ce.get_cost_and_usage(
            TimePeriod={
                'Start': start_date.strftime('%Y-%m-%d'),
                'End': end_date.strftime('%Y-%m-%d')
            },
            Granularity='DAILY',
            Metrics=['UnblendedCost']
        )
        
        return print_result("Cost Explorer", True, 
                          "Disponible (presupuestos habilitados)")
    except Exception as e:
        error_msg = str(e)
        if "AccessDeniedException" in error_msg:
            return print_result("Cost Explorer", False, 
                              "Sin permisos (usar --no-budgets)")
        else:
            return print_result("Cost Explorer", False, 
                              "No disponible (usar --no-budgets)")

def check_permissions():
    """Verifica permisos básicos de AWS"""
    try:
        import boto3
        
        region = get_aws_region()
        
        if not region:
            print_result("Permisos AWS", False, 
                        "No se puede verificar sin región configurada")
            return False
        
        permissions_ok = True
        
        # EC2
        try:
            ec2 = boto3.client('ec2', region_name=region)
            ec2.describe_instances(MaxResults=5)
            print_result("Permisos EC2", True, "describe_instances OK")
        except Exception as e:
            print_result("Permisos EC2", False, str(e))
            permissions_ok = False
        
        # CloudWatch
        try:
            cw = boto3.client('cloudwatch', region_name=region)
            cw.describe_alarms(MaxRecords=1)
            print_result("Permisos CloudWatch", True, "describe_alarms OK")
        except Exception as e:
            print_result("Permisos CloudWatch", False, str(e))
            permissions_ok = False
        
        # SNS
        try:
            sns = boto3.client('sns', region_name=region)
            sns.list_topics()
            print_result("Permisos SNS", True, "list_topics OK")
        except Exception as e:
            print_result("Permisos SNS", False, str(e))
            permissions_ok = False
        
        return permissions_ok
        
    except Exception as e:
        return print_result("Permisos AWS", False, str(e))

def check_config_file():
    """Verifica que el archivo de configuración sea válido"""
    try:
        import config
        
        # Verificar que existan las variables necesarias
        required_vars = [
            'MONITORING_TAG_KEY',
            'MONITORING_TAG_VALUE',
            'ALARM_CONFIGS',
            'BUDGET_THRESHOLDS',
            'TOP_COST_SERVICES',
            'COST_ANALYSIS_DAYS'
        ]
        
        missing = []
        for var in required_vars:
            if not hasattr(config, var):
                missing.append(var)
        
        if missing:
            return print_result("Archivo config.py", False, 
                              f"Faltan variables: {', '.join(missing)}")
        
        # Verificar que ALARM_CONFIGS tenga contenido
        if not config.ALARM_CONFIGS:
            return print_result("Archivo config.py", False, 
                              "ALARM_CONFIGS está vacío")
        
        return print_result("Archivo config.py", True, 
                          f"{len(config.ALARM_CONFIGS)} tipos de recursos configurados")
        
    except ImportError:
        return print_result("Archivo config.py", False, "No encontrado")
    except Exception as e:
        return print_result("Archivo config.py", False, str(e))

def check_utils_modules():
    """Verifica que los módulos de utils existan"""
    modules = [
        'utils.aws_client',
        'utils.resource_scanner',
        'utils.sns_manager',
        'utils.alarm_manager',
        'utils.cost_analyzer',
        'utils.budget_manager',
        'utils.report_generator'
    ]
    
    all_ok = True
    for module_name in modules:
        try:
            importlib.import_module(module_name)
            print_result(f"Módulo {module_name}", True)
        except ImportError as e:
            print_result(f"Módulo {module_name}", False, str(e))
            all_ok = False
    
    return all_ok

def main():
    """Función principal"""
    print_header("VERIFICACIÓN DE REQUISITOS - Sistema de Monitoreo AWS")
    
    results = []
    
    # Verificaciones básicas
    print("\n📦 Verificando Entorno Python:")
    results.append(check_python_version())
    results.append(check_package('boto3'))
    results.append(check_package('botocore'))
    
    # Verificar archivos del proyecto
    print("\n📁 Verificando Archivos del Proyecto:")
    results.append(check_config_file())
    results.append(check_utils_modules())
    
    # Verificaciones de AWS
    print("\n☁️  Verificando Configuración AWS:")
    results.append(check_aws_credentials())
    results.append(check_aws_region())
    
    print("\n🔐 Verificando Permisos AWS:")
    results.append(check_permissions())
    
    print("\n💰 Verificando Servicios Opcionales:")
    cost_explorer_ok = check_cost_explorer()
    # Cost Explorer es opcional
    
    # Resumen final
    print_header("RESUMEN")
    
    total = len(results)
    passed = sum(results)
    failed = total - passed
    
    print(f"\nTotal de verificaciones: {total}")
    print(f"✓ Pasadas: {passed}")
    print(f"✗ Fallidas: {failed}")
    
    if failed == 0:
        print("\n" + "="*70)
        print("🎉 ¡Todas las verificaciones pasaron!")
        print("="*70)
        print("\nPuedes ejecutar el script principal:")
        print("  python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --customer cliente-prd")
        print("\nO con verbose para ver más detalles:")
        print("  python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --customer cliente-prd --verbose")
        if not cost_explorer_ok:
            print("\n⚠️  Nota: Cost Explorer no está disponible.")
            print("   Usa --no-budgets para omitir presupuestos:")
            print("   python aws_monitoring_automation.py --emails tu@email.com --region us-east-1 --customer cliente-dev --no-budgets")
        print()
        return 0
    else:
        print("\n" + "="*70)
        print("⚠️  Algunas verificaciones fallaron")
        print("="*70)
        print("\nPor favor, corrige los errores antes de ejecutar el script.")
        print("\nConsulta README.md y TROUBLESHOOTING.md para más información.")
        print()
        return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nVerificación interrumpida por el usuario")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n✗ Error inesperado: {e}")
        sys.exit(1)

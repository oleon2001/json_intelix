import paramiko
import json
import re
import os
from datetime import datetime

def extraer_json_por_fecha(ips, usuario, contraseña, ruta_log, fecha_inicio_str, fecha_fin_str):
    formato_fecha = "%Y-%m-%d"
    fecha_inicio = datetime.strptime(fecha_inicio_str, formato_fecha)
    fecha_fin = datetime.strptime(fecha_fin_str, formato_fecha)

    resultados = {}

    for ip in ips:
        print(f"--- Conectando a {ip} ---")
        resultados[ip] = []
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            ssh.connect(ip, port=22, username=usuario, password=contraseña, timeout=10)
            stdin, stdout, stderr = ssh.exec_command(f"cat {ruta_log}")

            en_json = False
            json_buffer = []

            for linea in stdout:
                linea = linea.strip()
                if not en_json:
                    match_fecha = re.match(r"^(\d{4}-\d{2}-\d{2})", linea)
                    if match_fecha:
                        fecha_log = datetime.strptime(match_fecha.group(1), formato_fecha)
                        if fecha_inicio <= fecha_log <= fecha_fin:
                            if "{" in linea and "ActionSendDigitalInvoice" in linea:
                                en_json = True
                                json_buffer.append("{")
                else:
                    json_buffer.append(linea)
                    if linea.startswith("}"):
                        en_json = False
                        try:
                            json_parseado = json.loads("\n".join(json_buffer))
                            resultados[ip].append(json_parseado)
                        except:
                            pass
                        json_buffer = []
        except Exception as e:
            print(f"Error en {ip}: {e}")
        finally:
            ssh.close()
    return resultados

def guardar_resultados_locales(datos):
    """Guarda los datos en la misma carpeta que el script."""
    # Obtener la ruta de la carpeta donde está este script
    carpeta_actual = os.path.dirname(os.path.abspath(__file__))
    
    if not datos:
        print("No hay datos para guardar.")
        return

    # 1. Guardar un archivo individual por cada IP
    for ip, lista_json in datos.items():
        if lista_json:
            nombre_archivo = f"resultados_{ip.replace('.', '_')}.json"
            ruta_completa = os.path.join(carpeta_actual, nombre_archivo)
            
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                json.dump(lista_json, f, indent=4, ensure_ascii=False)
            print(f"Archivo creado: {nombre_archivo}")

    # 2. Guardar un archivo con TODO el contenido
    ruta_total = os.path.join(carpeta_actual, "todos_los_resultados.json")
    with open(ruta_total, 'w', encoding='utf-8') as f:
        json.dump(datos, f, indent=4, ensure_ascii=False)
    print(f"Archivo resumen creado: todos_los_resultados.json")

# ==========================================
# CONFIGURACIÓN
# ==========================================
if __name__ == "__main__":
    lista_ips = ["10.18.33.56"] 
     # Cambia por tus IPs
    USER = "cajero"
    PASS = "cajero"
    RUTA_DEL_LOG = "/opt/CR/logs/logCr.log_2026-04-20.0.log" # Ajusta la ruta real del log en la IP
    
    FECHA_INICIAL = "2026-04-20"
    FECHA_FINAL = "2026-04-20"

    # Paso 1: Extraer
    datos_extraidos = extraer_json_por_fecha(lista_ips, USER, PASS, RUTA_DEL_LOG, FECHA_INICIAL, FECHA_FINAL)

    # Paso 2: Guardar en la misma carpeta
    guardar_resultados_locales(datos_extraidos)
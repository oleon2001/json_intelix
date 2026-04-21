import paramiko
import json
import os

def extraer_json(ips, usuario, contraseña, ruta_log):
    resultados = {}

    for ip in ips:
        print(f"\n--- Conectando a la IP: {ip} ---")
        # Ahora estructuramos los resultados por categorías para cada IP
        resultados[ip] = {
            "invalidacion": [],
            "venta": [],
            "notaDeCredito": []
        }
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            # Conexión SSH
            ssh.connect(ip, port=22, username=usuario, password=contraseña, timeout=10)
            print("Conexión exitosa. Analizando logs, por favor espera...")
            
            # Ejecutamos el comando cat para leer el log
            stdin, stdout, stderr = ssh.exec_command(f"cat {ruta_log}")

            en_json = False
            json_buffer = []
            tipo_actual = None # Para saber qué tipo de evento estamos leyendo

            for linea in stdout:
                linea_limpia = linea.strip()
                
                # 1. Buscar el inicio del JSON y categorizar el tipo
                if not en_json:
                    if "{" in linea:
                        if "ActionSendDigitalInvoice" in linea:
                            en_json = True
                            tipo_actual = "invalidacion"
                            json_buffer = ["{"]
                        elif "SendFel" in linea:
                            en_json = True
                            tipo_actual = "sendfel_raw" # Aún no sabemos si es venta o nota de crédito
                            json_buffer = ["{"]
                
                # 2. Acumular el contenido del JSON
                else:
                    json_buffer.append(linea_limpia)
                    
                    # 3. Detectar posibles finales del JSON
                    if linea_limpia.startswith("}"):
                        try:
                            json_str = "\n".join(json_buffer)
                            json_parseado = json.loads(json_str)
                            
                            # CLASIFICACIÓN DEL JSON
                            if tipo_actual == "invalidacion":
                                resultados[ip]["invalidacion"].append(json_parseado)
                            
                            elif tipo_actual == "sendfel_raw":
                                folio = json_parseado.get("folio", "")
                                # Comprobamos si el folio tiene "05" en la posición 5 y 6 (índices 4 y 5)
                                # Ejemplo: D T E - 0 5 -> índices: 0 1 2 3 4 5
                                if len(folio) >= 6 and folio[4:6] == "05":
                                    resultados[ip]["notaDeCredito"].append(json_parseado)
                                else:
                                    resultados[ip]["venta"].append(json_parseado)
                            
                            # Reiniciamos las variables para el siguiente bloque
                            en_json = False
                            json_buffer = []
                            tipo_actual = None
                            
                        except json.JSONDecodeError:
                            # Si da error, significa que era una llave "}" de un sub-arreglo como en SendFel
                            pass
                        
            # Resumen de lo extraído para esta IP
            total_inv = len(resultados[ip]['invalidacion'])
            total_ven = len(resultados[ip]['venta'])
            total_nc = len(resultados[ip]['notaDeCredito'])
            print(f"Extracción completada para {ip}.")
            print(f"  -> Invalidaciones: {total_inv} | Ventas: {total_ven} | Notas de Crédito: {total_nc}")

        except Exception as e:
            print(f"Error procesando {ip}: {e}")
        finally:
            ssh.close()
            
    return resultados

def guardar_resultados_locales(datos):
    """Guarda los datos en una subcarpeta para mayor orden y por categorías."""
    # Obtenemos el directorio actual desde donde se ejecuta la consola
    directorio_actual = os.getcwd()
    carpeta_resultados = os.path.join(directorio_actual, "Resultados_Extraidos")
    
    # Crear la carpeta si no existe
    if not os.path.exists(carpeta_resultados):
        os.makedirs(carpeta_resultados)
        print(f"\n[+] Se creó la carpeta: {carpeta_resultados}")

    if not datos:
        print("No hay datos extraídos para guardar.")
        return

    print("\n--- Guardando Archivos ---")
    
    # 1. Guardar los archivos individuales por categorías para cada IP
    for ip, categorias in datos.items():
        ip_limpia = ip.replace('.', '_')
        
        # Guardar Invalidaciones
        archivo_inv = os.path.join(carpeta_resultados, f"{ip_limpia}_invalidacion.json")
        with open(archivo_inv, 'w', encoding='utf-8') as f:
            json.dump(categorias["invalidacion"], f, indent=4, ensure_ascii=False)
            
        # Guardar Ventas
        archivo_ven = os.path.join(carpeta_resultados, f"{ip_limpia}_venta.json")
        with open(archivo_ven, 'w', encoding='utf-8') as f:
            json.dump(categorias["venta"], f, indent=4, ensure_ascii=False)
            
        # Guardar Notas de Crédito
        archivo_nc = os.path.join(carpeta_resultados, f"{ip_limpia}_notaDeCredito.json")
        with open(archivo_nc, 'w', encoding='utf-8') as f:
            json.dump(categorias["notaDeCredito"], f, indent=4, ensure_ascii=False)
            
        print(f"[*] Archivos guardados para IP {ip}")

    # 2. Guardar el archivo general con todo el contenido (Opcional, pero útil para tener todo agrupado)
    ruta_total = os.path.join(carpeta_resultados, "todos_los_resultados.json")
    with open(ruta_total, 'w', encoding='utf-8') as f:
        json.dump(datos, f, indent=4, ensure_ascii=False)
    print(f"[*] Guardado general: todos_los_resultados.json")
    print(f"\nTodos los archivos están en la carpeta:\n-> {carpeta_resultados}")

# ==========================================
# CONFIGURACIÓN
# ==========================================
if __name__ == "__main__":
    lista_ips = ["10.18.33.57", "10.18.33.56", "10.18.33.55", "10.18.33.54", "10.18.33.53", "10.18.33.52", 
                   "10.18.33.51", "10.18.33.50", "10.18.33.49", "10.18.33.48", "10.18.33.47", "10.18.33.46","10.18.33.45", 
                   "10.18.33.44", "10.18.33.43", "10.18.33.42", "10.18.33.41"] 
    # Cambia por tus IPs
    USER = "cajero"
    PASS = "cajero"
    RUTA_DEL_LOG = "/opt/CR/logs/logCr.log_2026-04-20.0.log" # Ajusta la ruta real del log en la IP

    # Paso 1: Extraer
    datos_extraidos = extraer_json(lista_ips, USER, PASS, RUTA_DEL_LOG)

    # Paso 2: Guardar
    guardar_resultados_locales(datos_extraidos)
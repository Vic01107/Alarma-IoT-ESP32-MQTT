"""
OBJETIVO: Establecer comunicación bidireccional MQTT publicando telemetría de sensores y suscribiéndose a comandos para controlar los actuadores mediante la HAL.
INTEGRANTES: Victor Manuel Ortega Gomez 23240031, Luis Fernando Mireles Rodriguez 23240002 , JOSE RODOLFO LOPEZ TORRES 22240496 
PROYECTO: Alarma Básica de Habitación IoT
"""

from SensoresYdispositivos import GestorSensores, GestorActuadores
from umqtt.simple import MQTTClient
import network
import json
import time

# --- CONFIGURACIÓN DE RED Y BROKER ---
WIFI_SSID = "MIOSOSSOS"
WIFI_PASS = "Kja09120@0"
MQTT_BROKER = "192.168.1.10" # IP de tu PC

UMBRAL_DISTANCIA = 15.0  
UMBRAL_LUZ = 95.0       
CONFIRMACIONES_REQ = 3  

sensores = GestorSensores()
actuadores = GestorActuadores()
contador_deteccion = 0
causa_alerta = "Ninguna"

# Nuevas variables para "recordar" las órdenes del celular
modo_manual_led = False
modo_manual_buzzer = False
modo_manual_relevador = False

def conectar_wifi():
    red = network.WLAN(network.STA_IF)
    red.active(True)
    red.connect(WIFI_SSID, WIFI_PASS)
    print("Conectando a WiFi", end="")
    while not red.isconnected():
        print(".", end="")
        time.sleep(0.5)
    print("\n¡WiFi Conectado! IP:", red.ifconfig()[0])

# FUNCIÓN CALLBACK: Recibe comandos MQTT y usa la HAL para controlar hardware ---
def callback_recepcion(topic, msg):
    global modo_manual_led, modo_manual_buzzer, modo_manual_relevador
    
    print(f"\n[COMANDO MQTT RECIBIDO] Tópico: {topic.decode()} | Mensaje: {msg.decode()}")
    comando = msg.decode('utf-8')
    encender = (comando == "ON")
    
    # Encapsulamiento HAL: Se invocan métodos de la clase
    if topic == b"equipo6/alarma/control/led":
        actuadores.controlar_alerta_visual(encender)
        modo_manual_led = encender # Guardamos que tú lo prendiste/apagaste
        
    elif topic == b"equipo6/alarma/control/buzzer":
        actuadores.accionar_alarma_sonora(encender)
        modo_manual_buzzer = encender
        
    elif topic == b"equipo6/alarma/control/relevador":
        actuadores.controlar_relevador(encender)
        modo_manual_relevador = encender

# Inicialización
actuadores.estado_seguro()
conectar_wifi()

try:
    cliente = MQTTClient("ESP32_Victor_Luis_Jose", MQTT_BROKER)
    cliente.set_callback(callback_recepcion) # Vinculamos el callback
    cliente.connect()
    
    # Nos suscribimos a los comandos de los actuadores
    cliente.subscribe(b"equipo6/alarma/control/led")
    cliente.subscribe(b"equipo6/alarma/control/buzzer")
    cliente.subscribe(b"equipo6/alarma/control/relevador")
    print("¡Conectado a Mosquitto y suscrito a comandos de control!")
except Exception as e:
    print("Error MQTT:", e)

print("Vigilando habitación y transmitiendo...\n")

while True:
    try:
        # Revisamos si llegó un mensaje desde el Celular (No bloqueante)
        cliente.check_msg() 
        
        datos = sensores.obtener_resumen_sensores()
        dist = datos["distancia_cm"]
        luz = datos["luz_porcentaje"]
        temp = datos["temperatura_c"]
        hum = datos["humedad_porcentaje"]
        
        detecta_ultra = (2.0 < dist < UMBRAL_DISTANCIA)
        detecta_ldr = (luz > UMBRAL_LUZ)
        
        if detecta_ultra or detecta_ldr:
            contador_deteccion += 1
            if detecta_ultra and detecta_ldr: causa_alerta = "AMBOS (DISTANCIA Y LUZ)"
            elif detecta_ultra: causa_alerta = "SENSOR ULTRASONICO"
            else: causa_alerta = "SENSOR LDR"
        else:
            contador_deteccion = 0
            causa_alerta = "Ninguna"

        peligro_confirmado = (contador_deteccion >= CONFIRMACIONES_REQ)
        
        # Logica Automatica Inteligente (Ya no apaga a la fuerza)
        if peligro_confirmado:
            actuadores.controlar_alerta_visual(True)
            actuadores.accionar_alarma_sonora(True)
            print(f"🚨 ALERTA CONFIRMADA POR: {causa_alerta}")
        elif contador_deteccion == 0:
            # Solo apaga los actuadores si NO están encendidos desde el celular
            if not modo_manual_led: actuadores.controlar_alerta_visual(False)
            if not modo_manual_buzzer: actuadores.accionar_alarma_sonora(False)
            if not modo_manual_relevador: actuadores.controlar_relevador(False)

        # Publicar telemetría
        paquete = {
            "distancia": round(dist, 1),
            "luz": round(luz, 1),
            "temp": temp,
            "hum": hum,
            "peligro": peligro_confirmado,
            "causa": causa_alerta
        }
        
        cliente.publish(b"equipo6/alarma/telemetria", json.dumps(paquete).encode())
        time.sleep(1) 
        
    except KeyboardInterrupt:
        print("\nApagando sistema...")
        actuadores.estado_seguro()
        break
    except Exception as e:
        pass
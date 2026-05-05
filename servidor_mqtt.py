"""
OBJETIVO: Servidor local en Python para recibir telemetría con timestamps.
INTEGRANTES: Victor Manuel Ortega Gomez, Luis Fernando Mireles Rodriguez, JOSE RODOLFO LOPEZ TORRES
PROYECTO: Alarma Básica de Habitación IoT
"""
import paho.mqtt.client as mqtt
import json
from datetime import datetime

BROKER = "192.168.1.10" # IP de tu PC (misma que en la ESP32)
TOPIC_TELEMETRIA = "equipo6/alarma/telemetria"

def on_connect(client, userdata, flags, rc):
    print("Servidor conectado al Broker MQTT. Código de resultado:", rc)
    client.subscribe(TOPIC_TELEMETRIA)

def on_message(client, userdata, msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    datos = json.loads(msg.payload.decode())
    print(f"[{timestamp}] TELEMETRÍA RECIBIDA -> Clima: {datos['temp']}°C | Distancia: {datos['distancia']}cm | Peligro: {datos['peligro']}")

# Configuración del cliente MQTT en Python
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Nos conectamos a Mosquitto
client.connect(BROKER, 1883, 60)

# Iniciamos el ciclo infinito para que el programa se quede escuchando
print("Escuchando telemetría... (Presiona Ctrl+C para salir)")
client.loop_forever()
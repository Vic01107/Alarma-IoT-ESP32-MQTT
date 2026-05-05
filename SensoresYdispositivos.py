# Practica: Alarma Basica de Habitacion Con Sensores Ultrasonicos,DH11,Relevador,Buzzer y LDR
#
# Integrantes:
# - LUIS FERNANDO MIRELES RODRIGUEZ (23240002)
# - JOSE RODOLFO LOPEZ TORRES (22240496)
# - VICTOR MANUEL ORTEGA GOMEZ (23240031)
# Carrera: Ingenieria en Sistemas
#
# Objetivo del programa:
# Alarma basica para una Habitacion es encapsularlo los actuadores y sensores y llamarlo
# desde el main
# ======================
from machine import Pin, ADC, PWM, time_pulse_us
import dht
import time

class GestorSensores:
    # esta funcion nos permite leer los sensores de temperatura asi como el utrasonico
    def __init__(self):
        # Configuracion del LDR Sensor de Luz
        self.sensor_luz = ADC(Pin(34))
        self.sensor_luz.atten(ADC.ATTN_11DB)
        
        # Configuracion del Sensor DHT11
        self.sensor_dht = dht.DHT11(Pin(4))
        
        # Configuracion del Sensor Ultrasónico (HC-SR04)
        self.pin_trigger = Pin(5, Pin.OUT)
        self.pin_echo = Pin(18, Pin.IN)
        # funcion para que el ultrasonico no de falso positivo
    def leer_luz_estabilizada(self):
        # Realiza la lectura 5 veces y conforme la lectura saca un promedio
        suma = 0
        for _ in range(5):
            suma += self.sensor_luz.read()
            time.sleep(0.01)
        promedio = suma / 5
        return (promedio / 4095) * 100
    
    #Funcion de este metodo es leer la temperatura y humedad DH11
    def leer_clima(self):
        # Lectura con protección por si el sensor es lento al iniciar
        try:
            self.sensor_dht.measure()
            return self.sensor_dht.temperature(), self.sensor_dht.humidity()
        except Exception:
            return 0, 0
            
    # Funcion para leer distancia del ultrasonico esta funcion nos permite no de falsos positivos
    def leer_distancia_cm(self):
        muestras = []
        # Tomamos 3 muestras rapidísimas para evitar falsos positivos
        for _ in range(3):
            self.pin_trigger.value(0)
            time.sleep_us(2)
            self.pin_trigger.value(1)
            time.sleep_us(10)
            self.pin_trigger.value(0)
            
            duracion = time_pulse_us(self.pin_echo, 1, 30000)
            # Si el sonido sí regresó (no hubo timeout), lo guardamos
            if duracion > 0:
                distancia = (duracion * 0.0343) / 2
                muestras.append(distancia)
            
            # Pequeña pausa para no mezclar los ecos de sonido en el aire
            time.sleep_ms(10)
            
        # Si de plano ningún sonido regresó, marcamos error (-1)
        if not muestras:
            return -1
            
        # Retornamos el promedio matemático para que la distancia sea estable
        return sum(muestras) / len(muestras)
    
# mostramos los sensores dh11 Mandamos a imprimir los datos a consola
    def obtener_resumen_sensores(self):
        temp, hum = self.leer_clima()
        return {
            "luz_porcentaje": self.leer_luz_estabilizada(),
            "temperatura_c": temp,
            "humedad_porcentaje": hum,
            "distancia_cm": self.leer_distancia_cm()
        }
    
# clase actuadores
class GestorActuadores:
    def __init__(self):
        # LED de Alerta Conexion en pin 2
        self.led_alerta = PWM(Pin(2), freq=1000)
        self.led_alerta.duty(0)
        
        #Activivamos el zumbador
        self.buzzer = Pin(21, Pin.OUT)
        self.buzzer.value(0)
        
        # Relevador en Pin 19
        self.relevador = Pin(19, Pin.OUT)
        self.relevador.value(0)
        
    # Activa el led
    def controlar_alerta_visual(self, activar):
        if activar:
            self.led_alerta.duty(1023)
        else:
            self.led_alerta.duty(0)
            
    # Activa el zumbador
    def accionar_alarma_sonora(self, activar):
        if activar:
            self.buzzer.value(1) 
        else:
            self.buzzer.value(0)
            
    # Controla el relevador cuando detecta o no
    # en pocas palabras se prende o se apaga
    def controlar_relevador(self, encender):
        if encender:
            self.relevador.value(1)
        else:
            self.relevador.value(0)
            
# cuando no detecta ningun intruso
    def estado_seguro(self):
        self.led_alerta.duty(0)
        self.buzzer.value(0)
        self.relevador.value(0)

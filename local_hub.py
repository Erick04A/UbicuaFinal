import cv2
import mediapipe as mp
import serial
import time
import socket
import json
import requests
import threading
import os

UBIDOTS_TOKEN = os.environ.get("UBIDOTS_TOKEN", "TOKEN_FALTA_CONFIGURAR_ENV")
DEVICE_LABEL = "monitor-ubicua"
SERIAL_PORT = "COM4"
BAUD_RATE = 115200

UNITY_IP = "127.0.0.1"
UNITY_PORT = 5005
unity_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

ubidots_url = f"https://industrial.api.ubidots.com/api/v1.6/devices/{DEVICE_LABEL}"
ubidots_headers = {
    "X-Auth-Token": UBIDOTS_TOKEN,
    "Content-Type": "application/json"
}

try:
    arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"Conexión serial establecida en {SERIAL_PORT}")
except Exception as e:
    print(f"Error abriendo puerto serial: {e}")
    arduino = None

last_ubidots_send = 0
ubidots_interval = 5.0

def enviar_a_ubidots(datos):
    if UBIDOTS_TOKEN == "TOKEN_FALTA_CONFIGURAR_ENV":
        print("Advertencia: UBIDOTS_TOKEN no configurado en las variables de entorno.")
        return
    try:
        payload = {
            "luminosidad": datos.get("luminosidad", 0),
            "pulso": datos.get("pulso", 0)
        }
        res = requests.post(ubidots_url, headers=ubidots_headers, json=payload, timeout=3)
        print(f"Ubidots HTTP POST: {res.status_code}")
    except Exception as ex:
        print(f"Error enviando a Ubidots: {ex}")

def hilo_lectura_serial():
    global last_ubidots_send
    while arduino and arduino.is_open:
        try:
            linea = arduino.readline().decode("utf-8").strip()
            if not linea:
                continue
                
            if linea.startswith("{") and linea.endswith("}"):
                try:
                    datos = json.loads(linea)
                    temp = datos.get("temperatura", 0)
                    hum = datos.get("humedad", 0)
                    
                    udp_msg = f"DATA,{temp},{hum}"
                    unity_socket.sendto(udp_msg.encode(), (UNITY_IP, UNITY_PORT))
                    
                    ahora = time.time()
                    if ahora - last_ubidots_send >= ubidots_interval:
                        last_ubidots_send = ahora
                        t = threading.Thread(target=enviar_a_ubidots, args=(datos,))
                        t.daemon = True
                        t.start()
                except json.JSONDecodeError:
                    pass
        except Exception as ex:
            print(f"Error de lectura serial: {ex}")
            break

if arduino:
    t_read = threading.Thread(target=hilo_lectura_serial)
    t_read.daemon = True
    t_read.start()

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

def contar_dedos(landmarks):
    dedos = []
    tips = [8, 12, 16, 20]
    
    if landmarks[4].x < landmarks[3].x:
        dedos.append(1)
    else:
        dedos.append(0)
        
    for tip in tips:
        if landmarks[tip].y < landmarks[tip - 2].y:
            dedos.append(1)
        else:
            dedos.append(0)
            
    return dedos

def clasificar_gesto(dedos):
    total = sum(dedos)
    if total == 0:
        return "PUÑO"
    elif total == 5:
        return "MANO_ABIERTA"
    elif dedos[1] == 1 and total == 1:
        return "UNO"
    return "NINGUNO"

cap = cv2.VideoCapture(0)
gesto_anterior = ""

print("Iniciando bucle de visión artificial y control local...")
while True:
    ret, frame = cap.read()
    if not ret:
        break
        
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    resultado = hands.process(rgb)

    gesto = "NINGUNO"
    if resultado.multi_hand_landmarks:
        for hand_landmarks in resultado.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            dedos = contar_dedos(hand_landmarks.landmark)
            gesto = clasificar_gesto(dedos)

    if gesto != gesto_anterior and gesto != "NINGUNO":
        if arduino and arduino.is_open:
            try:
                cmd = f"GESTO:{gesto}\n"
                arduino.write(cmd.encode())
                print(f"Cambio de gesto enviado: {gesto}")
            except Exception as e:
                print(f"Error escribiendo en serial: {e}")
        gesto_anterior = gesto

    cv2.putText(frame, f"Gesto: {gesto}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow("Sistema Ubicuo - MediaPipe & Local Hub", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
if arduino:
    arduino.close()
unity_socket.close()

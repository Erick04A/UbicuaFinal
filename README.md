# UbicuaFinal – Proyecto Integrador de Computación Ubicua

Este repositorio contiene los códigos fuente correspondientes al **Proyecto Integrador de Computación Ubicua** de la **Universidad de las Américas (UDLA)**. El sistema integra sensores físicos, procesamiento distribuido en un Hub local (Python), visualización en Realidad Aumentada (Unity) e IoT en la nube (Ubidots).

## 🚀 Arquitectura del Sistema

El sistema implementa una topología de comunicación en estrella coordinada por un **Hub Concentrador Local** en Python:

```
  Sensado (Arduino Nano 33 IoT)
              │
              ▼ (Serial USB COM4 - JSON)
      [local_hub.py] (Python Central) ◄─── Vision (MediaPipe Hands Webcam)
       /          \
      / (UDP:5005) \ (HTTPS POST en Hilo Daemon)
     ▼              ▼
Unity AR UI     Ubidots Cloud
```

---

## 📁 Componentes del Repositorio

1. **`arduino_ubicua/`**:
   * **`arduino_ubicua.ino`**: Código de firmware en C++ para el microcontrolador. Realiza lecturas de sensores, gestiona alarmas locales (LEDs y OLED), controla mecánicamente el servomotor y publica en paralelo variables vía Serial-JSON y Bluetooth BLE.
2. **`local_hub.py`**:
   * Concentrador central en Python. Infiere gestos sin contacto con **MediaPipe Hands** y los escribe por Serial al Arduino para mover el servomotor. Al leer telemetría serial del Arduino, la parsea y la envía por socket **UDP** (puerto 5005) a Unity y por **HTTPS** a la nube de Ubidots de manera asíncrona.
3. **`UDPARReceiver.cs`**:
   * Script receptor de red UDP en C# para la escena de Realidad Aumentada en Unity, actualizando en tiempo real la información en la pantalla tridimensional.

---

## 🛠️ Requisitos de Instalación (Python Host)

Instala las dependencias necesarias en la máquina host ejecutando:

```bash
pip install opencv-python mediapipe pyserial requests
```

## 🔑 Configuración del Token de Ubidots

Para evitar la exposición de credenciales privadas, el Hub lee el token desde las variables de entorno de tu sistema operativo. Configúralo antes de iniciar:

### En Windows (PowerShell):
```powershell
$env:UBIDOTS_TOKEN="TU_TOKEN_DE_UBIDOTS"
```

### En Linux/macOS (Terminal):
```bash
export UBIDOTS_TOKEN="TU_TOKEN_DE_UBIDOTS"
```

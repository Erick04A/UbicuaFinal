#include <ArduinoBLE.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>
#include <Servo.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

BLEService dataService("19B10000-E8F2-537E-4F6C-D104768A1214");
BLEStringCharacteristic dataChar("19B10001-E8F2-537E-4F6C-D104768A1214", BLERead | BLENotify, 128);

#define DHTPIN 15
#define DHTTYPE DHT22
DHT dht(DHTPIN, DHTTYPE);

#define PIN_PULSO A0
#define PIN_LUZ A2
#define PIN_TOUCH 2

#define LED_VERDE 3
#define LED_AMARILLO 4
#define LED_ROJO 5

Servo servoMotor;
#define PIN_SERVO 6

const float TEMP_BAJA = 20.0;
const float TEMP_ALTA = 28.0;
const float HUM_LIMITE = 60.0;

unsigned long lastSerialSend = 0;
const unsigned long SERIAL_INTERVAL = 500;

void setup() {
  Serial.begin(115200);
  dht.begin();

  pinMode(PIN_TOUCH, INPUT);
  pinMode(LED_VERDE, OUTPUT);
  pinMode(LED_AMARILLO, OUTPUT);
  pinMode(LED_ROJO, OUTPUT);

  servoMotor.attach(PIN_SERVO);
  servoMotor.write(90);

  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();
  display.display();

  if (BLE.begin()) {
    BLE.setLocalName("SistemaUbicuo");
    BLE.setAdvertisedService(dataService);
    dataService.addCharacteristic(dataChar);
    BLE.addService(dataService);
    BLE.advertise();
  }
}

void actualizarLEDs(float temp) {
  digitalWrite(LED_VERDE, LOW);
  digitalWrite(LED_AMARILLO, LOW);
  digitalWrite(LED_ROJO, LOW);
  
  if (temp < TEMP_BAJA) {
    digitalWrite(LED_VERDE, HIGH);
  } else if (temp <= TEMP_ALTA) {
    digitalWrite(LED_AMARILLO, HIGH);
  } else {
    digitalWrite(LED_ROJO, HIGH);
  }
}

void actualizarServoPorHumedad(float hum) {
  if (hum > HUM_LIMITE) {
    servoMotor.write(180);
  } else {
    servoMotor.write(90);
  }
}

void mostrarOLED(float t, float h, int p, int l, String gesto) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  
  display.setCursor(0, 0);
  display.println("--- MONITOR IOT ---");
  
  display.setCursor(0, 12); 
  display.print("T:"); 
  display.print(t, 1); 
  display.print("C H:"); 
  display.print(h, 0); 
  display.println("%");
  
  display.setCursor(0, 24); 
  display.print("Pulso:"); 
  display.print(p); 
  display.println(" bpm");
  
  display.setCursor(0, 36); 
  display.print("Luz:"); 
  display.println(l);
  
  display.setCursor(0, 50); 
  display.print("Gesto: "); 
  display.println(gesto);
  
  display.display();
}

void procesarGestoSerial(String gesto) {
  if (gesto == "PUÑO") { 
    servoMotor.write(45); 
  } else if (gesto == "MANO_ABIERTA") { 
    servoMotor.write(90); 
  } else if (gesto == "UNO") { 
    servoMotor.write(180); 
  }
}

void loop() {
  BLE.poll();

  float temp = dht.readTemperature();
  float hum = dht.readHumidity();
  int pulso = analogRead(PIN_PULSO);
  int luz = analogRead(PIN_LUZ);
  bool touchActivo = digitalRead(PIN_TOUCH) == HIGH;

  if (isnan(temp) || isnan(hum)) {
    return;
  }

  actualizarLEDs(temp);
  actualizarServoPorHumedad(hum);

  static String gestoActual = "NINGUNO";
  if (Serial.available()) {
    String linea = Serial.readStringUntil('\n');
    linea.trim();
    if (linea.startsWith("GESTO:")) {
      gestoActual = linea.substring(6);
      procesarGestoSerial(gestoActual);
    }
  }

  mostrarOLED(temp, hum, pulso, luz, gestoActual);

  if (millis() - lastSerialSend >= SERIAL_INTERVAL) {
    lastSerialSend = millis();

    Serial.print("{\"temperatura\":");
    Serial.print(temp);
    Serial.print(",\"humedad\":");
    Serial.print(hum);
    Serial.print(",\"luminosidad\":");
    Serial.print(luz);
    Serial.print(",\"pulso\":");
    Serial.print(pulso);
    Serial.println("}");
  }

  if (touchActivo) {
    String payload = "T:" + String(temp, 1) + ",H:" + String(hum, 0) + ",P:" + String(pulso) + ",L:" + String(luz);
    dataChar.writeValue(payload);
  }

  delay(50);
}

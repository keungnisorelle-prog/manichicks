#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHT.h>

const char* BROKER = "ee1cf936.aka.eu-central-1.emqxsl.com";
const char* UTILISATEUR = "capteur";
const char* MOT_DE_PASSE = "A_REMPLACER_DANS_WOKWI_SEULEMENT";
const char* SUJET = "manichicks/batiment/1";   // mets le numero de ton batiment

DHT dht(15, DHT22);
const int GAZ = 34, VENT = 26, CHAUF = 27, ALERTE = 2;
WiFiClientSecure reseau;        // connexion chiffree (TLS)
PubSubClient mqtt(reseau);
int chauds = 0;

void connecter() {
  while (!mqtt.connected()) {
    Serial.print("Connexion MQTT... ");
    if (mqtt.connect("esp32-manichicks", UTILISATEUR, MOT_DE_PASSE)) {
      Serial.println("OK");
    } else {
      Serial.printf("echec, code %d\n", mqtt.state());
      delay(3000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  pinMode(VENT, OUTPUT);
  pinMode(CHAUF, OUTPUT);
  pinMode(ALERTE, OUTPUT);
  WiFi.begin("Wokwi-GUEST", "", 6);          // Wi-Fi simule de Wokwi
  while (WiFi.status() != WL_CONNECTED) delay(200);
  Serial.println("Wi-Fi OK");
  reseau.setInsecure();       // chiffre, mais ne verifie pas le certificat (prototype)
  mqtt.setServer(BROKER, 8883);
}

void loop() {
  connecter();
  mqtt.loop();
  float t = dht.readTemperature();
  float h = dht.readHumidity();
  int gaz = analogRead(GAZ);

  if (!isnan(t) && !isnan(h)) {
    // Decisions locales (Fog) : elles marchent meme sans internet
    digitalWrite(VENT, t > 30 || gaz > 2000);
    digitalWrite(CHAUF, t < 18);
    chauds = (t > 35) ? chauds + 1 : 0;
    digitalWrite(ALERTE, chauds >= 3);

    char message[96];
    snprintf(message, sizeof(message),
             "{\"temperature\":%.1f,\"humidite\":%.1f,\"gaz\":%d}", t, h, gaz);
    mqtt.publish(SUJET, message);
    Serial.println(message);
  }
  delay(5000);
}

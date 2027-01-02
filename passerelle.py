"""Passerelle : reçoit les mesures par MQTT et les envoie au site en HTTPS.
Usage : python passerelle.py ADRESSE_DU_SITE NUMERO_BATIMENT
Les secrets sont demandés au lancement : ils ne sont écrits dans aucun fichier."""
import sys
import urllib.request
from getpass import getpass

import paho.mqtt.client as mqtt

BROKER = "ee1cf936.aka.eu-central-1.emqxsl.com"
site, numero = sys.argv[1].rstrip("/"), sys.argv[2]
mot_de_passe = getpass("Mot de passe MQTT : ")
cle = getpass("Clé du capteur (page Supervision) : ").strip()


def a_la_connexion(client, userdata, flags, code, proprietes):
    print("Broker :", code)
    client.subscribe(f"manichicks/batiment/{numero}")


def a_la_reception(client, userdata, message):
    requete = urllib.request.Request(
        f"{site}/api/mesures/{numero}/", data=message.payload,
        headers={"Content-Type": "application/json", "X-Cle": cle})
    try:
        urllib.request.urlopen(requete, timeout=10)
        print("Transmis :", message.payload.decode())
    except OSError as erreur:
        print("Échec :", erreur)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set("capteur", mot_de_passe)
client.tls_set()          # vérifie le certificat du broker
client.on_connect = a_la_connexion
client.on_message = a_la_reception
client.connect(BROKER, 8883)
client.loop_forever()

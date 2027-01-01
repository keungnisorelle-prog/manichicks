"""Faux capteur : envoie une mesure toutes les 5 secondes.
Usage : python simulateur.py ADRESSE_DU_SITE NUMERO_BATIMENT CLE"""
import json
import random
import sys
import time
import urllib.request

site, numero, cle = sys.argv[1:4]
temperature = 28.0

while True:
    temperature = min(40, max(15, temperature + random.uniform(-1, 2)))
    mesure = {"temperature": round(temperature, 1),
              "humidite": random.randint(50, 75), "gaz": random.randint(600, 2300)}
    requete = urllib.request.Request(
        f"{site.rstrip('/')}/api/mesures/{numero}/",
        data=json.dumps(mesure).encode(),
        headers={"Content-Type": "application/json", "X-Cle": cle})
    try:
        urllib.request.urlopen(requete, timeout=10)
        print("Envoyé :", mesure)
    except OSError as erreur:
        print("Échec :", erreur)
    time.sleep(5)

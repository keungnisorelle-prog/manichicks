"""Arbre de décision : faut-il ventiler ? (données simulées)"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # dessine dans des fichiers, sans fenêtre
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, plot_tree

dossier = Path(__file__).parent
rng = np.random.default_rng(42)           # mêmes données à chaque lancement

# 1. Données simulées
df = pd.DataFrame({"temperature": rng.uniform(15, 40, 1000).round(1),
                   "humidite": rng.integers(45, 85, 1000),
                   "gaz": rng.integers(500, 3000, 1000)})
# La « bonne réponse » vient de la même règle que notre ESP32
df["ventiler"] = ((df.temperature > 30) | (df.gaz > 2000)).astype(int)
df.to_csv(dossier / "donnees_simulees.csv", index=False)
print(df.describe().round(1))

# 2. Graphique
plt.scatter(df.temperature, df.gaz, c=df.ventiler, cmap="RdYlGn_r", s=10)
plt.xlabel("Température (°C)")
plt.ylabel("Gaz")
plt.title("Quand faut-il ventiler ?")
plt.savefig(dossier / "nuage.png", dpi=120)
plt.close()

# 3. Apprentissage : 80 % pour apprendre, 20 % pour vérifier
colonnes = ["temperature", "humidite", "gaz"]
X_app, X_test, y_app, y_test = train_test_split(df[colonnes], df.ventiler,
                                                test_size=0.2, random_state=42)
modele = DecisionTreeClassifier(max_depth=3, random_state=42).fit(X_app, y_app)
prevu = modele.predict(X_test)
print("Précision :", round(accuracy_score(y_test, prevu), 3))
print("Matrice de confusion :\n", confusion_matrix(y_test, prevu))

# 4. Dessin de l'arbre
plt.figure(figsize=(12, 6))
plot_tree(modele, feature_names=colonnes, class_names=["non", "oui"], filled=True)
plt.savefig(dossier / "arbre.png", dpi=120)

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Charger le dataset brut depuis ton dossier local
print("Chargement de 'dataset_brut.csv'...")
df = pd.read_csv('dataset_brut.csv')

print(f"Nombre de lignes initiales : {len(df)}")

# --- 2. NETTOYAGE DES DONNÉES ---
# A. Suppression des doublons
df_clean = df.drop_duplicates()

# B. Gestion des valeurs manquantes (imputation sur is_active et suppression des lignes vides critiques)
mode_is_active = df_clean['is_active'].mode()[0] if not df_clean['is_active'].mode().empty else True
df_clean['is_active'] = df_clean['is_active'].fillna(mode_is_active)
df_clean = df_clean.dropna(subset=['member_id', 'email'])

# C. Standardisation du format texte
df_clean['email'] = df_clean['email'].str.lower().str.strip()
df_clean['nom'] = df_clean['nom'].str.title().str.strip()
df_clean['prenom'] = df_clean['prenom'].str.title().str.strip()

print(f"Nombre de lignes après nettoyage : {len(df_clean)}")

# Sauvegarde du nouveau fichier propre
df_clean.to_csv('dataset_nettoye.csv', index=False)
print("Fichier 'dataset_nettoye.csv' mis à jour avec succès.")


# --- 3. GÉNÉRATION DU GRAPHIQUE EN BARRES (Bar Chart) ---
# Configuration du style du graphique
plt.figure(figsize=(10, 5))
sns.countplot(data=df_clean, x='specialite', hue='is_active', palette='Set2')

# Ajout des titres et des labels
plt.title("Répartition des membres par Spécialité et par Statut Actif", fontsize=14, fontweight='bold')
plt.xlabel("Spécialité", fontsize=12)
plt.ylabel("Nombre de membres", fontsize=12)
plt.xticks(rotation=45)
plt.legend(title="Is Active")
plt.tight_layout()

# Sauvegarde de l'image du graphique en local
graph_path = 'graphique_specialite.png'
plt.savefig(graph_path)


# Affichage du graphique à l'écran
plt.show()
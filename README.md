# Analyse des controverses autour du bien-être équin sur YouTube (FR / EN)

Projet de **Data Analyse & NLP** explorant la construction médiatique et numérique des débats sur la maltraitance animale dans le monde équestre (JO de Paris 2024, pratiques d'entraînement, statut juridique du cheval).

## 🎯 Objectifs du projet
Comparer la réception et le cadrage des controverses selon **trois catégories d'acteurs émetteurs** (*Médias généralistes*, *Associations animales*, *Monde équestre*) et sur **deux langues différentes** (francophone et anglophone).

## 🛠️ Stack technique & Architecture
* **Collecte & Anonymisation (`01_collecte_api.py`) :** Extraction via l'**API REST YouTube Data v3** (`requests`, pagination `nextPageToken`, extraction hiérarchique des commentaires et réponses) et hachage SHA-256 des pseudos (`hashlib`) conforme au **RGPD**.
* **Base de données relationnelle (`controverses.db`) :** Stockage sous **SQLite** articulant deux tables (`videos` et `commentaires` avec clé étrangère et lien parent-enfant `parent_id`).
* **Exploration SQL (`02_exploration_sql.py`) :** Jointures (`JOIN`), agrégations conditionnelles (`CASE WHEN`), calcul du taux d'engagement relatif (pour 1 000 vues) et mesure de la conflictualité (taux de réponses).
* **NLP & Visualisation (`03_analyse_nlp.py`) :** Nettoyage textuel, filtrage des *stopwords* bilingues (`NLTK`), extraction lexicale par acteur, analyse de sentiment (`VADER` pour l'anglais, `TextBlob-fr` pour le français) et visualisation (`Matplotlib` / `Seaborn`).

## 📊 Principaux résultats (14 vidéos • 6 984 messages analysés)
* **Chambre d'écho vs arène de débat :** Les vidéos d'associations animales génèrent un fort volume de réactions mais un faible taux de réponse (**10,2 %**), à l'inverse des chaînes du monde équestre où près d'un message sur deux est une réponse (**49,3 %** en FR, **36,1 %** en EN).
* **Engagement relatif :** Les chaînes spécialisées équestres affichent un taux d'engagement **7 fois supérieur** aux médias généralistes francophones (5,2 à 5,6 commentaires pour 1 000 vues contre 0,75).
* **Polarité lexicale :** Prédominance de la sanction morale dans les médias anglophones (*abuse, whip, banned*) face à un registre juridique et de soutien dans le corpus francophone (*justice, courage*).

![Tonalité des commentaires selon le type d'acteur](result/graphique_sentiments.png)

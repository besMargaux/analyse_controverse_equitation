import sqlite3
import pandas as pd

# Affichage lisible des tableaux dans le terminal
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

conn = sqlite3.connect("controverses.db")

# Requête 1 : Volume collecté et intensité des débats (taux de réponse) par acteur et langue
q1 = """
SELECT 
    v.langue,
    v.categorie,
    COUNT(DISTINCT v.video_id) AS nb_videos,
    SUM(CASE WHEN c.type = 'principal' THEN 1 ELSE 0 END) AS nb_principaux,
    SUM(CASE WHEN c.type = 'reponse' THEN 1 ELSE 0 END) AS nb_reponses,
    ROUND(100.0 * SUM(CASE WHEN c.type = 'reponse' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_reponses
FROM videos v
JOIN commentaires c ON v.video_id = c.video_id
GROUP BY v.langue, v.categorie
ORDER BY v.langue, nb_principaux DESC;
"""

# Requête 2 : Taux d'engagement relatif (nombre de commentaires pour 1 000 vues)
q2 = """
SELECT 
    v.langue,
    v.categorie,
    SUM(v.vues) AS total_vues,
    SUM(v.nb_commentaires_total) AS total_coms_youtube,
    ROUND(1000.0 * SUM(v.nb_commentaires_total) / SUM(v.vues), 2) AS coms_pour_1000_vues
FROM videos v
GROUP BY v.langue, v.categorie
ORDER BY coms_pour_1000_vues DESC;
"""

# Requête 3 : Top 5 des commentaires principaux ayant généré le plus de réponses (les "points chauds")
q3 = """
SELECT 
    v.langue,
    v.categorie,
    p.likes,
    COUNT(r.comment_id) AS nb_reponses_recues,
    SUBSTR(REPLACE(p.texte, CHAR(10), ' '), 1, 90) || '...' AS extrait_commentaire
FROM commentaires p
JOIN commentaires r ON p.comment_id = r.parent_id
JOIN videos v ON p.video_id = v.video_id
WHERE p.type = 'principal'
GROUP BY p.comment_id
ORDER BY nb_reponses_recues DESC
LIMIT 5;
"""

# Requête 4 : Internautes les plus actifs (pour repérer les militants ou débatteurs récurrents)
q4 = """
SELECT 
    v.langue,
    c.auteur_hash,
    COUNT(*) AS nb_messages_postes,
    COUNT(DISTINCT c.video_id) AS nb_videos_commentees
FROM commentaires c
JOIN videos v ON c.video_id = v.video_id
GROUP BY v.langue, c.auteur_hash
HAVING nb_messages_postes >= 5
ORDER BY nb_messages_postes DESC
LIMIT 10;
"""

requetes = [
    ("1. RÉPARTITION ET INTENSITÉ DES DÉBATS (TAUX DE RÉPONSE)", q1),
    ("2. ENGAGEMENT RELATIF (COMMENTAIRES POUR 1 000 VUES)", q2),
    ("3. TOP 5 DES COMMENTAIRES LES PLUS DÉBATTUS", q3),
    ("4. INTERNAUTES LES PLUS ACTIFS", q4),
]

for titre, sql in requetes:
    print(f"\n{'='*70}\n{titre}\n{'='*70}")
    print(pd.read_sql(sql, conn))

conn.close()

import os
import time
import hashlib
import sqlite3
import requests
import pandas as pd
from dotenv import load_dotenv

# 1. Chargement sécurisé de la clé API depuis .env
load_dotenv()
API_KEY = os.getenv("YOUTUBE_API_KEY")

if not API_KEY:
    raise ValueError("Clé API introuvable. Vérifie ton fichier .env.")

# 2. Corpus des 14 vidéos (8 FR + 6 EN)
CORPUS_VIDEOS = [
    # --- CORPUS FRANCOPHONE (8 vidéos) ---
    {"video_id": "nOS-Y09XPCM", "categorie": "Media_Generaliste", "langue": "fr"},
    {"video_id": "a47UwFIDHyw", "categorie": "Media_Generaliste", "langue": "fr"},
    {"video_id": "uBftNAavZV4", "categorie": "Media_Generaliste", "langue": "fr"},
    {"video_id": "V3ptmkI_zog", "categorie": "Association_Animale", "langue": "fr"},
    {"video_id": "7R_iYyfaJSA", "categorie": "Association_Animale", "langue": "fr"},
    {"video_id": "jZsPOqHTB98", "categorie": "Association_Animale", "langue": "fr"},
    {"video_id": "gCsC5p1pkrM", "categorie": "Monde_Equestre", "langue": "fr"},
    {"video_id": "x_ClGl3YGVk", "categorie": "Monde_Equestre", "langue": "fr"},

    # --- CORPUS ANGLOPHONE (6 vidéos) ---
    {"video_id": "KcudpwRpLgg", "categorie": "Media_Generaliste", "langue": "en"},
    {"video_id": "3Y8_ROb0ZUk", "categorie": "Media_Generaliste", "langue": "en"},
    {"video_id": "1RFkM-s23-8", "categorie": "Monde_Equestre", "langue": "en"},
    {"video_id": "lHlYlXRJa1g", "categorie": "Monde_Equestre", "langue": "en"},
    {"video_id": "PvigMIBgy4c", "categorie": "Monde_Equestre", "langue": "en"},
    {"video_id": "SrzzkiLFi84", "categorie": "Monde_Equestre", "langue": "en"},
]

BASE_URL = "https://www.googleapis.com/youtube/v3"


def anonymiser_auteur(nom_auteur):
    """Transforme le pseudo en identifiant anonyme (RGPD)."""
    if not nom_auteur:
        return "anonyme"
    return hashlib.sha256(nom_auteur.encode("utf-8")).hexdigest()[:12]


def recuperer_infos_video(video_id, categorie, langue):
    """Récupère les métadonnées d'une vidéo via /videos."""
    url = f"{BASE_URL}/videos"
    params = {
        "part": "snippet,statistics",
        "id": video_id,
        "key": API_KEY,
    }
    reponse = requests.get(url, params=params).json()
    items = reponse.get("items", [])
    if not items:
        print(f"Vidéo introuvable ou privée : {video_id}")
        return None

    info = items[0]
    snippet = info["snippet"]
    stats = info.get("statistics", {})

    return {
        "video_id": video_id,
        "categorie": categorie,
        "langue": langue,
        "titre": snippet.get("title"),
        "chaine": snippet.get("channelTitle"),
        "date_publication": snippet.get("publishedAt"),
        "vues": int(stats.get("viewCount", 0)),
        "likes_video": int(stats.get("likeCount", 0)),
        "nb_commentaires_total": int(stats.get("commentCount", 0)),
    }


def recuperer_commentaires(video_id, max_pages=15):
    """Récupère les commentaires principaux ET leurs réponses."""
    url = f"{BASE_URL}/commentThreads"
    commentaires = []
    next_page_token = None
    page = 0

    while page < max_pages:
        params = {
            "part": "snippet,replies",
            "videoId": video_id,
            "maxResults": 100,
            "textFormat": "plainText",
            "key": API_KEY,
        }
        if next_page_token:
            params["pageToken"] = next_page_token

        reponse = requests.get(url, params=params).json()

        if "error" in reponse:
            print(f"Erreur API sur {video_id} : {reponse['error']['message']}")
            break

        for item in reponse.get("items", []):
            # Commentaire principal
            top_comment = item["snippet"]["topLevelComment"]["snippet"]
            top_id = item["id"]
            commentaires.append({
                "comment_id": top_id,
                "parent_id": None,
                "type": "principal",
                "video_id": video_id,
                "auteur_hash": anonymiser_auteur(top_comment.get("authorDisplayName")),
                "texte": top_comment.get("textDisplay"),
                "likes": int(top_comment.get("likeCount", 0)),
                "date_commentaire": top_comment.get("publishedAt"),
            })

            # Réponses associées
            if "replies" in item:
                for reply in item["replies"]["comments"]:
                    rep_snippet = reply["snippet"]
                    commentaires.append({
                        "comment_id": reply["id"],
                        "parent_id": top_id,
                        "type": "reponse",
                        "video_id": video_id,
                        "auteur_hash": anonymiser_auteur(rep_snippet.get("authorDisplayName")),
                        "texte": rep_snippet.get("textDisplay"),
                        "likes": int(rep_snippet.get("likeCount", 0)),
                        "date_commentaire": rep_snippet.get("publishedAt"),
                    })

        next_page_token = reponse.get("nextPageToken")
        page += 1
        if not next_page_token:
            break
        time.sleep(0.2)

    return commentaires


def main():
    liste_videos = []
    liste_commentaires = []

    for item in CORPUS_VIDEOS:
        vid = item["video_id"]
        cat = item["categorie"]
        lang = item["langue"]
        print(f"Collecte en cours : {vid} ({cat} - {lang})...")

        infos = recuperer_infos_video(vid, cat, lang)
        if infos:
            liste_videos.append(infos)
            coms = recuperer_commentaires(vid, max_pages=15)
            liste_commentaires.extend(coms)
            print(f"  -> {len(coms)} messages récupérés.")

    df_videos = pd.DataFrame(liste_videos)
    df_commentaires = pd.DataFrame(liste_commentaires)

    conn = sqlite3.connect("controverses.db")
    df_videos.to_sql("videos", conn, if_exists="replace", index=False)
    df_commentaires.to_sql("commentaires", conn, if_exists="replace", index=False)
    conn.close()

    print(f"\nTerminé ! {len(df_videos)} vidéos et {len(df_commentaires)} messages enregistrés dans 'controverses.db'.")


if __name__ == "__main__":
    main()

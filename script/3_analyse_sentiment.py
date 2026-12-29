import re
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import nltk
from nltk.corpus import stopwords
from collections import Counter
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import Blobber
from textblob_fr import PatternTagger, PatternAnalyzer

# Téléchargement des listes de mots vides (stopwords)
nltk.download("stopwords", quiet=True)
STOPWORDS_FR = set(stopwords.words("french")) | {
    "cest", "ça", "plus", "tout", "tous", "fait", "faire", "être", "avoir",
    "comme", "si", "bien", "rien", "quand", "aussi", "même", "faites", "faut",
    "dire", "dit", "peut", "font", "trop", "très", "sans", "donc", "alors",
    "car", "où", "cela", "celui", "ceux", "elles", "ils", "nous", "vous", "leur",
    "leurs", "ces", "ses", "mes", "tes", "nos", "vos", "mon", "ton", "son", "ma",
    "ta", "sa", "cet", "cette", "quil", "quils", "quelle", "quelles", "quel", "quels",
    "jai", "nest", "quil", "dun", "dune", "des", "les", "aux", "est", "sont", "ont",
    "été", "etre", "vidéo", "video", "gens", "ans", "fois", "va", "vais", "vont"
}
STOPWORDS_EN = set(stopwords.words("english")) | {
    "like", "just", "get", "would", "one", "even", "also", "really", "much",
    "know", "see", "make", "way", "people", "video", "horse", "horses"
}

# Initialisation des analyseurs de sentiment
vader = SentimentIntensityAnalyzer()
tb_fr = Blobber(pos_tagger=PatternTagger(), analyzer=PatternAnalyzer())


def nettoyer_texte(texte, langue):
    """Nettoie le texte et retourne la liste des mots significatifs."""
    if not isinstance(texte, str):
        return []
    texte = texte.lower()
    texte = re.sub(r"http\S+|www\S+", "", texte)  # Supprime les URLs
    texte = re.sub(r"[^a-zàâäéèêëîïôöùûüç\s]", " ", texte)  # Garde lettres et accents
    mots = texte.split()
    stops = STOPWORDS_FR if langue == "fr" else STOPWORDS_EN
    return [m for m in mots if len(m) > 2 and m not in stops]


def calculer_sentiment(texte, langue):
    """Calcule un score de polarité entre -1 (très négatif) et +1 (très positif)."""
    if not isinstance(texte, str) or not texte.strip():
        return 0.0
    if langue == "en":
        return vader.polarity_scores(texte)["compound"]
    else:
        return tb_fr(texte).sentiment[0]


def main():
    conn = sqlite3.connect("controverses.db")
    df = pd.read_sql("""
        SELECT c.*, v.categorie, v.langue
        FROM commentaires c
        JOIN videos v ON c.video_id = v.video_id
    """, conn)
    conn.close()

    print("Nettoyage et calcul des sentiments en cours...")
    df["tokens"] = df.apply(lambda r: nettoyer_texte(r["texte"], r["langue"]), axis=1)
    df["score_sentiment"] = df.apply(lambda r: calculer_sentiment(r["texte"], r["langue"]), axis=1)

    # Catégorisation du sentiment
    df["polarite"] = pd.cut(
        df["score_sentiment"],
        bins=[-1.01, -0.05, 0.05, 1.01],
        labels=["Négatif", "Neutre", "Positif"]
    )

    # 1. Top 10 des mots par langue et catégorie
    print("\n" + "="*60 + "\nTOP 10 MOTS-CLÉS PAR ACTEUR\n" + "="*60)
    for (lang, cat), groupe in df.groupby(["langue", "categorie"]):
        tous_mots = [mot for liste in groupe["tokens"] for mot in liste]
        top10 = Counter(tous_mots).most_common(10)
        mots_str = ", ".join([f"{m} ({n})" for m, n in top10])
        print(f"[{lang.upper()} - {cat}] : {mots_str}\n")

    # 2. Répartition des sentiments par catégorie
    print("="*60 + "\nRÉPARTITION DES SENTIMENTS (%)\n" + "="*60)
    tab_sent = pd.crosstab(
        [df["langue"], df["categorie"]],
        df["polarite"],
        normalize="index"
    ) * 100
    print(tab_sent.round(1))

    # 3. Génération d'un graphique comparatif prêt pour GitHub / Mémoire
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)

    for ax, lang, titre in zip(axes, ["fr", "en"], ["Corpus Francophone", "Corpus Anglophone"]):
        sous_df = df[df["langue"] == lang]
        prop = pd.crosstab(sous_df["categorie"], sous_df["polarite"], normalize="index") * 100
        prop[["Négatif", "Neutre", "Positif"]].plot(
            kind="bar",
            stacked=True,
            color=["#d9534f", "#bdc3c7", "#5cb85c"],
            ax=ax,
            legend=(lang == "en")
        )
        ax.set_title(titre, fontsize=12, fontweight="bold")
        ax.set_xlabel("")
        ax.set_ylabel("Part des commentaires (%)" if lang == "fr" else "")
        ax.tick_params(axis="x", rotation=20)

    plt.suptitle("Tonalité des commentaires selon le type d'acteur émetteur", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig("graphique_sentiments.png", dpi=300)
    print("\nGraphique sauvegardé sous 'graphique_sentiments.png' !")


if __name__ == "__main__":
    main()

# YouasgoLab — Go Horizon 1.1

Chat style ChatGPT, **minimaliste sur fond noir**, avec sidebar de conversations.
IA **gratuite et sans clé** : [Pollinations](https://github.com/pollinations/pollinations) (open-source sur GitHub).

## Lancer

```bash
cd noir-chat
python3 -m http.server 8000 --bind 0.0.0.0
# puis ouvre http://localhost:8000
```

Ou double-clique sur `index.html` — tout est dans un seul fichier, aucune installation.

## Fonctionnalités

- Sidebar : nouvelle conversation, recherche, groupes (Aujourd'hui / Hier / 7 jours), renommer, supprimer
- Réponses en streaming avec Markdown (code, listes, tableaux, images)
- Génération d'images : tape `/image un chat dans l'espace` ou clique sur l'icône image
- Copier / Régénérer, exporter en Markdown, tout sauvegardé dans le navigateur (localStorage)
- Responsive mobile (sidebar coulissante)

## IA utilisée (gratuite, sans clé)

| Fournisseur | Endpoint | Modèle | Clé |
|---|---|---|---|
| **Pollinations** (principal) | `https://text.pollinations.ai/openai` | `gpt-oss-20b` | aucune |
| **LLM7** (secours auto) | `https://api.llm7.io/v1` | `gpt-oss:20b` | `unused` |

Mode **Auto** : Pollinations d'abord, LLM7 en secours si la limite gratuite est atteinte.

> Limite honnête du gratuit anonyme : ~1 requête / 30 s sur Pollinations.
> Le site attend automatiquement et affiche le compte à rebours.

## Aller plus loin (optionnel, clés 100% gratuites)

Dans **Réglages** (engrenage en bas à gauche), tu peux brancher ta propre clé gratuite — elle reste dans ton navigateur :

- **Groq** (ultra rapide, 1 000 req/jour) : https://console.groq.com — modèle `openai/gpt-oss-120b`
- **Google Gemini** (très puissant) : https://aistudio.google.com — modèle `gemini-2.0-flash`
- **OpenRouter** (modèles `:free`) : https://openrouter.ai/keys — modèle `openrouter/free`

## Déployer gratuitement

- **Netlify / Vercel / GitHub Pages** : glisse-dépose le dossier `noir-chat`, c'est tout.
- **GitHub Pages** : pousse `index.html` dans un repo, Settings → Pages → activer.

## Confidentialité

Aucun serveur, aucun compte. Les conversations vivent dans le `localStorage` de ton navigateur.
Les messages partent directement vers Pollinations/LLM7 (ou ton fournisseur) — ne partage pas de données sensibles avec une IA gratuite.

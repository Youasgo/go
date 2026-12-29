# Mettre Go Horizon en public : GitHub + Render + ton domaine DuckDNS

Ton adresse publique visée : **https://youasgo.duckdns.org**

## Le principe (pourquoi GitHub « ne servait à rien » avant)

- **GitHub** = le rangement des fichiers (le code). GitHub Pages, tout seul, ne
  sait faire tourner que des pages statiques : il ne peut pas lancer notre
  `server.py`, d'où l'ancien échec.
- **Render** = l'hébergeur gratuit qui lit le dépôt GitHub et fait tourner
  `server.py` pour de vrai, 24 h/24 (avec une mise en veille après
  15 minutes sans visite, réveil ~1 minute ; PC éteint = aucun impact).
- **DuckDNS** (`youasgo.duckdns.org`) = ton nom public, branché sur Render
  à l'étape 6, pour l'écran de consentement Google.

Tout est gratuit : compte GitHub, compte Render (plan Free, 2 domaines
personnalisés inclus), sous-domaine DuckDNS déjà créé.

Ce que je t'ai préparé :

- **`go-horizon-web.zip`** (dans l'espace de travail) : le site prêt à
  téléverser sur GitHub depuis le navigateur (fichiers à la racine + dossier
  `sons`), **vérifié sans aucun secret** (ni `google_oauth.json`, ni `.env`).
  Aucun logiciel à installer sur ton PC : tout se fait en ligne.
- `render.yaml` dans le zip : la configuration Render prête à l'emploi.

> Avant de publier : ouvre `politique-confidentialite.html` et
> `conditions-utilisation.html` dans le dossier dézippé, et remplace le texte
> « à compléter avec ton adresse e-mail de contact » par ton vrai e-mail.

---

## Étape 1 — Publier le code sur GitHub (100 % en ligne, dans le navigateur)

**Aucun logiciel à télécharger ni à installer.** Tout se fait sur github.com,
dans ton navigateur. La seule manipulation sur ton PC : dézipper le fichier
préparé (clic droit → *Extraire tout* : c'est une fonction intégrée à
Windows, rien à installer).

1. Télécharge **`go-horizon-web.zip`** depuis l'espace de travail, puis
   dézippe-le (clic droit sur le zip → *Extraire tout*). Tu obtiens un
   dossier `go-horizon` contenant les fichiers du site + un dossier `sons`.
2. Sur **github.com**, connecte-toi, puis bouton **+** (en haut à droite) →
   **New repository**.
3. **Repository name** : `go-horizon`. Public ou privé : les deux marchent.
   **Ne coche pas** « Add a README file » (le dépôt doit démarrer vide).
   Clique **Create repository**.
4. Sur la page du dépôt vide, clique le lien **« uploading an existing
   file »** (dans les instructions affichées).
5. Ouvre le dossier dézippé `go-horizon` dans l'explorateur Windows,
   sélectionne **tout** (`Ctrl+A` : tous les fichiers **et** le dossier
   `sons`), puis **glisse-dépose** la sélection dans la zone GitHub
   (« Drag additional files here »).
   - Si le glisser-dépose ne prend pas : bouton **« choose your files »**,
     sélectionne tous les fichiers de la racine, joins-les ; puis refais une
     deuxième fois pour le contenu du dossier `sons`.
6. Clique le bouton vert **Commit changes** (le message proposé convient).
7. Vérifie la liste affichée : `server.py`, `index.html`, `render.yaml`,
   `requirements.txt`, `politique-confidentialite.html`… et le dossier
   `sons` avec ses 3 fichiers `.wav`.
   - Si les `.wav` se retrouvent à la racine au lieu du dossier `sons` :
     le site fonctionnera quand même (sons désactivés). Dis-le-moi, on
     corrigera sans logiciel, depuis le navigateur.
   - ⚠️ N'ajoute **jamais** `google_oauth.json` ni un fichier `.env` :
     ils ne sont pas dans le zip, et `.gitignore` les exclut.

---

## Étape 2 — Créer le service Render

1. Va sur **render.com** → **Sign up** → choisis **« Continue with GitHub »**
   (le plus simple : Render pourra lire ton dépôt).
2. **New +** → **Web Service**.
3. Sélectionne ton dépôt **`go-horizon`** → **Connect**.
4. Remplis exactement :
   - **Name** : `go-horizon`
   - **Region** : Frankfurt (la plus proche de la France)
   - **Branch** : `main`
   - **Runtime** : Python 3
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `python server.py`
   - **Plan / Instance type** : **Free**
5. Continue jusqu'à la page des variables d'environnement (étape 3) — ou
   crée le service puis ajoute-les dans **Settings → Environment**.

## Étape 3 — Les variables d'environnement (les secrets restent ici)

Dans Render → ton service → **Environment** → ajoute :

| Variable | Valeur |
|---|---|
| `GOOGLE_CLIENT_ID` | L'**ID client** de ton client OAuth (Google Cloud → Clients → ton client). À recopier depuis ton écran, **pas en capture**. |
| `GOOGLE_CLIENT_SECRET` | **Nouveau secret régénéré** : dans Google Cloud → Clients → ton client → *Régénérer le secret*, copie le nouveau, puis colle-le ici. (L'ancien a été vu dans une capture : la régénération l'annule.) |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `MISTRAL_API_KEY` | Les clés IA que tu as déjà sur ton PC dans le fichier `litellm/.env` : recopie les valeurs ici. **N'envoie jamais le fichier `.env` lui-même.** |
| `BRAVE_SEARCH_API_KEY` | Seulement si tu as une clé Brave (recherche web), sinon laisse vide. |
| `GOOGLE_REDIRECT_URI` | **Laisse vide pour l'instant** (étape 5). Le serveur déduit l'adresse tout seul. Tu la rempliras à l'étape 7 avec ton domaine DuckDNS. |

## Étape 4 — Premier déploiement et test sur l'adresse Render

1. Clique **Create Web Service** / **Deploy**. Le premier déploiement prend
   quelques minutes. Quand l'état est **Live**, Render te donne une adresse
   type `https://go-horizon-xxxx.onrender.com`.
2. Ouvre cette adresse : le site doit s'afficher. (S'endormi = page de
   chargement Render ~1 minute au réveil, c'est normal.)
3. **Google Cloud → Clients → ton client → URI de redirection autorisés** :
   ajoute exactement
   `https://go-horizon-xxxx.onrender.com/api/auth/google/callback`
   (avec **ton** adresse Render exacte), puis **Enregistrer**.
   L'URI `http://localhost:8000/...` peut rester en plus.
4. **Audience** : vérifie que ton e-mail est bien dans les **utilisateurs
   test** (mode test) pour l'instant.
5. En navigation privée, ouvre l'adresse Render → sidebar → **Se connecter**
   → **Continuer avec Google** → choisis ton compte → retour connecté avec
   ta photo. ✅ Le site est public et la connexion marche.

## Étape 5 — Brancher ton domaine DuckDNS sur Render

1. Dans Render → ton service → **Settings** → section **Custom Domains** →
   **+ Add Custom Domain** → tape `youasgo.duckdns.org` → **Save**.
2. Chez **DuckDNS** (ta page actuelle) :
   - Dans le champ **adresse IP actuelle** de `youasgo`, colle
     **`216.24.57.1`** (c'est l'adresse du répartiteur Render, prévue pour
     pointer un domaine vers Render quand le fournisseur ne fait pas de
     CNAME — DuckDNS ne fait que des IP, pas de CNAME).
   - Laisse le champ **IPv6 vide**.
   - Clique **mettre à jour l'adresse IP**.
   - ⚠️ N'utilise **plus** d'outil qui mettrait à jour cette IP avec celle
     de ta box pour ce domaine : elle doit rester `216.24.57.1`.
3. Retour dans Render → **Verify** à côté du domaine. Si ça échoue, attends
   quelques minutes (propagation DNS) et réessaie.
4. Quand c'est vérifié, Render met en place le certificat HTTPS tout seul.
   Ouvre **https://youasgo.duckdns.org** : le site doit s'afficher
   (une page d'erreur 502 les premières minutes peut arriver : attends et
   réessaie).
   - Si la vérification refuse malgré l'IP correcte et après 10 minutes :
     reste sur l'adresse `.onrender.com` (le site fonctionne déjà dessus) et
     dis-le-moi, on verra un plan B pour le domaine.

## Étape 6 — Prouver le domaine à Google (Search Console + TXT DuckDNS)

C'est la méthode DNS dont tu te souvenais :

1. Va sur **search.google.com/search-console** → **Ajouter une propriété**
   → type **Domaine** → tape `youasgo.duckdns.org`.
2. Google affiche un enregistrement **TXT** à placer, du type
   `google-site-verification=XXXXXXXXXXXX` (copie la valeur entière).
3. Place ce TXT chez DuckDNS via son API : dans ton navigateur, ouvre
   exactement cette URL (remplace les deux valeurs) :

   ```
   https://www.duckdns.org/update?domains=youasgo&token=TON_TOKEN_DUCKDNS&txt=google-site-verification=XXXXXXXXXXXX
   ```

   - `TON_TOKEN_DUCKDNS` = le token affiché en haut de ta page DuckDNS
     (garde-le secret : ne le mets jamais dans une capture).
   - La page répond `OK` si c'est accepté. (DuckDNS n'affiche pas le TXT
     dans son interface, c'est normal.)
4. Attends quelques minutes, puis dans Search Console clique **Vérifier**.
   Une fois la propriété vérifiée, le domaine est « prouvé » pour Google.

## Étape 7 — Google Cloud : adresse publique, branding, publication

1. **Clients → ton client → URI de redirection autorisés** : ajoute
   `https://youasgo.duckdns.org/api/auth/google/callback`, puis
   **Enregistrer**.
2. Dans Render → **Environment** : ajoute/modifie `GOOGLE_REDIRECT_URI` =
   `https://youasgo.duckdns.org/api/auth/google/callback`, puis redéploie
   le service (bouton **Manual Deploy → Deploy latest commit** si la mise à
   jour des variables ne redéploie pas toute seule).
3. **Google Auth Platform → Branding** (la section « Domaine de
   l'application » de ta capture) :
   - **Page d'accueil** : `https://youasgo.duckdns.org/`
   - **Règles de confidentialité** : `https://youasgo.duckdns.org/politique-confidentialite.html`
   - **Conditions d'utilisation** : `https://youasgo.duckdns.org/conditions-utilisation.html`
   - **Domaines autorisés** : `youasgo.duckdns.org`
   - **Coordonnées du développeur** : ton e-mail (déjà rempli).
   Puis **Enregistrer**.
4. **Audience → Publier l'app** (*Publish app*). Nos accès sont basiques
   (profil + e-mail) : pas de longue vérification à prévoir.
5. **Origines JavaScript autorisées** (dans le client) : laisse vide. Si
   Google exige une valeur un jour, mets uniquement `https://youasgo.duckdns.org`
   (jamais de chemin `/api/...`, jamais de slash final).

## Étape 8 — Test final

1. En **navigation privée**, ouvre `https://youasgo.duckdns.org`.
2. **Se connecter → Continuer avec Google** → ton compte → retour connecté,
   photo affichée.
3. Teste le chat (réveil ~1 minute si le service dormait), le calendrier,
   puis déconnexion/reconnexion.

---

## Dépannage

- **« redirect_uri_mismatch »** : l'URI envoyée par le site doit exister
  exactement dans le client Google. Selon l'adresse utilisée :
  `https://youasgo.duckdns.org/api/auth/google/callback` (domaine) ou
  `https://…onrender.com/api/auth/google/callback` (adresse Render).
  Ajoute-la, clique **Enregistrer**, réessaie après une minute.
- **Page Render « service not responding to port » / déploiement rouge** :
  ouvre les **Logs** du déploiement. Vérifie que le *Start Command* est bien
  `python server.py` (le serveur écoute déjà sur le port imposé par Render).
- **502 les premières visites** : le service se réveille ou Render met à
  jour ses règles. Attends 2-3 minutes et réessaie.
- **Chat sans réponse IA** : les clés API sont absentes de l'environnement
  Render (étape 3). Le site fonctionne, mais sans clés le relais IA échoue.
- **Connexion Google bloquée** : soit l'app n'est pas publiée (étape 7.4),
  soit ton compte n'est pas dans **Audience → Utilisateurs test** (mode test).
- **Vérification du domaine Render qui échoue** : chez DuckDNS, l'IP doit
  être exactement `216.24.57.1`, IPv6 vide, bouton « mettre à jour » cliqué,
  puis attendre la propagation (parfois 5-10 minutes) avant **Verify**.
- **Search Console ne voit pas le TXT** : attends quelques minutes, puis
  revérifie l'URL DuckDNS (elle doit répondre `OK`) et que la valeur
  `google-site-verification=…` est copiée sans espace ni guillemets.
- **Le site s'endort** : normal en gratuit (15 min sans visite). Premier
  chargement ensuite ~1 minute. Ton PC n'a plus besoin de rester allumé.

## Sécurité (rappels)

- Le secret Google vit uniquement dans les **variables d'environnement
  Render**. Régénère-le s'il a été vu (capture) et n'envoie plus jamais de
  capture le montrant.
- Le **token DuckDNS** te donne le contrôle de `youasgo.duckdns.org` :
  ne le partage jamais, ne le mets dans aucune capture.
- Dépôt GitHub : jamais `google_oauth.json`, jamais `.env` (le `.gitignore`
  du zip les exclut déjà).

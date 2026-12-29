# Go Horizon sur Netlify (gratuit, pas d'endormissement, 100 % navigateur)

## Le principe

- Ton dépôt GitHub `go` contient déjà les fichiers du site.
- On ajoute juste 4 fichiers Netlify : `netlify.toml` et le dossier
  `netlify/functions/` (3 fichiers `.mjs`). C'est le « mini-serveur »
  (connexion Google + chat IA + recherche web) réécrit en Functions Netlify.
  Je l'ai préparé et testé : même comportement que `server.py`.
- Netlify héberge le site gratuitement. **Pas d'endormissement façon Render** :
  les Functions démarrent à la demande en moins d'une seconde.
- Limite honnête du gratuit Netlify : une enveloppe de **300 crédits/mois**
  partagée entre bande passante (~15 Go, soit ~3 000 visites de la page) et
  temps de calcul des Functions (~30 heures de calcul/mois). Pour un site
  personnel, c'est large. Si l'enveloppe est épuisée, le site s'arrête
  jusqu'au mois suivant (rien n'est perdu).

Ce que tu fais est entièrement dans le navigateur. Aucun logiciel à installer.

---

## Étape 1 — Mettre tous les fichiers sur GitHub (une seule fois)

1. Télécharge **`go-horizon-netlify.zip`** depuis l'espace de travail, puis
   dézippe-le (clic droit → *Extraire tout*). Tu obtiens un dossier
   `go-horizon` complet : les fichiers du site, `netlify.toml`, le dossier
   `netlify/functions/` (3 fichiers `.mjs`) et le dossier `sons`.
2. Sur **github.com**, ouvre ton dépôt **`go`** → bouton **Add file** →
   **Upload files**.
3. Ouvre le dossier dézippé `go-horizon` dans l'explorateur Windows,
   sélectionne **tout** (`Ctrl+A`), puis **glisse-dépose** toute la
   sélection dans la zone GitHub.
   ⚠️ Le glisser-dépose est indispensable : il conserve les dossiers.
   Le bouton « choose your files », lui, écrase les fichiers à la racine
   et perd les dossiers `netlify/functions` et `sons`. Ne l'utilise pas.
4. Bouton vert **Commit changes**.
5. Vérifie la liste du dépôt : un dossier **`netlify`** contenant
   `functions`, avec `_go.mjs`, `api.mjs`, `v1.mjs` ; le dossier `sons` ;
   `netlify.toml` et `index.html` à la racine. Si le dossier `netlify`
   n'apparaît pas, dis-le-moi avant de continuer (capture d'écran).

---

## Étape 2 — Créer le site Netlify depuis GitHub

1. Va sur **netlify.com** → **Sign up** → **« Continue with GitHub »**,
   connecte-toi avec ton compte Youasgo.
2. Autorise GitHub si demandé (choisis ton dépôt **`go`** ou « All
   repositories »).
3. **New site from Git** → **GitHub** → sélectionne le dépôt **`go`**.
4. Réglages de déploiement :
   - **Build command** : laisse **vide** (notre site n'a rien à construire).
   - **Publish directory** : `.` (point) — le fichier `netlify.toml` du
     dépôt contient déjà ce réglage, Netlify peut le pré-remplir.
5. Clique **Deploy site**. Attends la fin du premier déploiement
   (quelques minutes). Netlify affiche l'adresse du site, du type
   `https://go-xxxx.netlify.app` — **note-la**, c'est ton URL publique.

## Étape 3 — Les variables d'environnement (les secrets)

1. Dans Netlify, ouvre ton site → **Site configuration** →
   **Environment variables** → **Add a variable** (répète pour chaque ligne) :

   | Variable | Valeur |
   |---|---|
   | `GOOGLE_CLIENT_ID` | L'ID client de ton client OAuth (Google Cloud → Clients). À recopier depuis ton écran, **pas en capture**. |
   | `GOOGLE_CLIENT_SECRET` | Un **secret nouvellement régénéré** dans Google Cloud (Clients → ton client → *Régénérer le secret*), collé ici. L'ancien a été vu dans une capture : la régénération l'annule. |
   | `SESSION_SECRET` | Une longue phrase inventée par toi (ex. 4 mots + chiffres). Elle signe les sessions de connexion. |
   | `GEMINI_API_KEY` | Valeur depuis ton fichier `litellm/.env` (sur ton PC) — ou vide si tu ne l'as pas. |
   | `GROQ_API_KEY` | Idem. |
   | `OPENROUTER_API_KEY` | Idem. |
   | `MISTRAL_API_KEY` | Idem. |
   | `BRAVE_SEARCH_API_KEY` | Seulement si tu as une clé Brave, sinon vide. |

   Sans aucune clé IA, les secours gratuits intégrés (pollinations, llm7)
   répondent quand même, avec plus de limites.
2. **Ne mets pas** `GOOGLE_REDIRECT_URI` : la Function déduit l'adresse
   Netlify toute seule.

## Étape 4 — Redéployer avec les variables

1. Onglet **Deploys** → **Trigger deploy** → **Deploy site**.
2. Attends la fin. Les Functions prennent alors en compte tes variables.

## Étape 5 — Google Cloud : l'adresse Netlify dans le client OAuth

**Google Auth Platform → Clients → ton client OAuth** :

1. **URI de redirection autorisés** → ajoute exactement :
   `https://go-xxxx.netlify.app/api/auth/google/callback`
   (avec **ton** adresse Netlify exacte de l'étape 2), puis **Enregistrer**.
   Les anciennes URI (localhost, onrender) peuvent rester.
2. **Origines JavaScript autorisées** : laisse vide.

## Étape 6 — Tester (navigation privée)

1. En **navigation privée**, ouvre `https://go-xxxx.netlify.app`.
2. Sidebar → **Se connecter** → **Continuer avec Google** → ton compte
   (il doit être dans **Audience → Utilisateurs test** tant que l'app n'est
   pas publiée) → retour connecté avec ta photo ✅.
3. Teste le chat (une question simple), puis une question d'actualité
   (recherche web), puis déconnexion/reconnexion.

## Étape 7 — Domaine personnalisé et publication (à faire ensuite)

- **Ton domaine DuckDNS** : Netlify demande un enregistrement **CNAME** pour
  brancher un sous-domaine, et DuckDNS ne fait que des adresses IP (pas de
  CNAME). Donc `youasgo.duckdns.org` ne peut pas être branché proprement tel
  quel. Deux voies plus tard :
  1. garder l'adresse `…netlify.app` comme adresse publique (le site et la
     connexion fonctionnent déjà dessus) ;
  2. prendre un petit domaine chez un registrar (quelques euros) : là, un
     CNAME vers Netlify + la vérification Search Console marchent normalement.
- **Publier l'app** (Audience → *Publish app*) : quand tu seras prêt.
  En mode test, seuls les comptes listés dans les utilisateurs test peuvent
  se connecter — parfait pour tes essais.

---

## Dépannage

- **Page du site OK mais chat en erreur (« tous les fournisseurs… »)** :
  les clés IA ne sont pas dans les variables (étape 3) ou le redéploiement
  de l'étape 4 n'a pas été fait.
- **« redirect_uri_mismatch »** à la connexion Google : l'URI ajoutée dans
  Google Cloud doit être exactement
  `https://go-xxxx.netlify.app/api/auth/google/callback` (la tienne).
  Enregistre, attends une minute, réessaie.
- **La connexion renvoie une erreur `go_error=...`** dans l'adresse :
  `state` = session de connexion expirée (recommence), `token` = secret
  Google faux ou régénéré sans mettre à jour Netlify (étape 3).
- **Erreurs 404 sur les fonctions** : les fichiers `.mjs` ne sont pas au bon
  endroit dans le dépôt (ils doivent être dans `netlify/functions/`,
  étape 1.6). Refais l'upload au bon endroit.
- **« Crédits épuisés » / site arrêté** : l'enveloppe gratuite mensuelle
  (300 crédits) est consommée. Elle se réinitialise le mois suivant ;
  surveille l'usage dans Netlify → **Usage**.
- **Logs utiles** : Netlify → ton site → **Logs** (Functions) montre les
  erreurs des fonctions. Envoie-moi une capture si tu bloques.

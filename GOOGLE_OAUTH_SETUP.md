# Connexion Google du site Go Horizon — configuration complète (une seule fois)

Le bouton « Continuer avec Google » fait la vraie connexion officielle Google
(OAuth2) : le visiteur choisit son compte sur une page Google, Google renvoie
le site (e-mail, nom, photo du compte), et le serveur du site ouvre une session.

Pour que Google accepte notre site, il faut **un ID client OAuth** créé dans
**ton** compte Google Cloud. Ensuite, tu colles l'ID et la clé secrète **dans
le site** (fenêtre de connexion → « ⚙️ Configurer Google pour ce site »).
Le secret est gardé sur ton serveur, dans le fichier `google_oauth.json`
(à côté de `server.py`, permissions restreintes) et n'est **jamais renvoyé
au navigateur**.

> Prérequis : le serveur du site doit tourner (port 8000) — lance-le avec
> `demarrer-go.bat` (Windows) ou `demarrer-go.sh` (Mac/Linux), puis ouvre le
> site. C'est lui qui enregistre la configuration et qui reçoit le retour de
> Google : sans lui, la configuration ne peut pas être sauvegardée.

---

## Vue d'ensemble

1. **Projet** Google Cloud (un nom, pour ranger tes réglages Google).
2. **Google Auth Platform — Branding** : le nom affiché « Go Horizon » + ton e-mail.
3. **Google Auth Platform — Audience** : type **Externe** + ton e-mail en **utilisateur test**.
4. **Google Auth Platform — Clients** : créer un client « **Application Web** » avec **l'URI de redirection** du site.
5. Copier **l'ID client** et la **clé secrète** dans le site → **Enregistrer**.
6. Tester : « Continuer avec Google » → choisir ton compte → retour connecté.

Attention : les écrans de Google Cloud changent souvent de nom. Depuis 2025,
l'ancien « Écran de consentement OAuth » (API et services → Écran de
consentement OAuth) est devenu **« Google Auth Platform »** avec trois pages :
**Branding**, **Audience**, **Clients**. Les deux chemins mènent au même endroit.

---

## Étape 1 — Créer (ou choisir) un projet

1. Va sur **console.cloud.google.com** et connecte-toi avec ton compte Google.
2. En haut de l'écran, clique le **sélecteur de projet** (il affiche le nom du
   projet actuel).
3. Clique **Nouveau projet** (*New Project*).
4. Nom du projet : `Go Horizon` (le nom n'a aucune importance technique).
5. Organisation / emplacement : laisse **Aucune organisation** si c'est un
   compte personnel. Clique **Créer**.
6. **Vérifie en haut de l'écran que le projet « Go Horizon » est bien
   sélectionné** : si tu travailles dans un autre projet, tes réglages
   d'identifiants sont perdus (erreur `invalid_client` plus tard).

## Étape 2 — Branding (le nom affiché aux visiteurs)

1. Menu ☰ (en haut à gauche) → **Google Auth Platform** → **Branding**.
   (Astuce : tape « Google Auth Platform » dans la barre de recherche du haut.)
2. **Nom de l'application** (obligatoire) : `Go Horizon`.
   C'est ce nom qui s'affiche sur l'écran de connexion Google.
3. **E-mail d'assistance utilisateur** (obligatoire) : ton adresse e-mail.
4. **Logo de l'application** : *optionnel* — laisse vide pour commencer.
5. **Domaines autorisés** : laisse vide pour commencer.
   `localhost` et `127.0.0.1` **ne sont pas** des domaines à mettre ici.
6. Clique **Enregistrer et continuer** (*Save and Continue*).

## Étape 3 — Audience (qui peut se connecter : externe + utilisateurs test)

1. Page **Audience** (*Audience*).
2. **Type d'utilisateur** : choisis **Externe** (*External*).
   - *Interne* = uniquement les comptes d'une organisation Google Workspace :
     impossible avec un Gmail personnel, donc **Externe** pour toi.
   - Clique **Créer** / **Enregistrer et continuer** selon l'écran.
3. **Statut de l'application : Test ou Publié** — les deux options :
   - **Test** *(recommandé pour démarrer)* : seuls les e-mails ajoutés comme
     **utilisateurs test** peuvent se connecter. Ajoute **ton adresse Gmail**
     dans **Utilisateurs test** (*Test users*) → **+ Ajouter des utilisateurs**.
     Limite : 100 utilisateurs test, largement assez.
   - **Publié** (*Publish app*) : tout le monde peut se connecter avec son
     compte Google. Nos accès demandés sont basiques (profil + e-mail,
     pas de scopes sensibles), donc **aucune vérification Google n'est
     exigée** pour publier. Tu pourras publier plus tard, quand tu veux.
4. Si tu restes en **Test** et qu'un compte non listé essaie de se connecter,
   Google bloque avec un message du type « Accès bloqué » / « ton compte
   n'est pas un utilisateur de test » : c'est normal, ajoute son e-mail ici.

## Étape 4 — Clients : créer l'ID client « Application Web »

1. Page **Clients** (*Clients*) → **+ Créer un client** (*Create client*).
2. **Type de client** : **Application Web** (*Web application*).
   (Les autres types — Android, iOS, Bureau — ne servent pas ici.)
3. **Nom** : libre, par exemple `Go Horizon Site`.
4. **URI de redirection autorisés** (*Authorized redirect URIs*) :
   - Clique **+ Ajouter une URI** (*Add URI*).
   - Colle l'URI affichée **dans la fenêtre de configuration du site**
     (elle ressemble à `http://127.0.0.1:8000/api/auth/google/callback`
     ou `http://localhost:8000/api/auth/google/callback` selon l'adresse
     avec laquelle tu ouvres le site).
   - **Ajoute aussi la deuxième variante** si tu ouvres parfois le site avec
     l'autre adresse : ajoute une ligne
     `http://localhost:8000/api/auth/google/callback` **et** une ligne
     `http://127.0.0.1:8000/api/auth/google/callback`, comme ça les deux
     adresses marchent. (Le bouton **Copier** dans le site copie l'URI exacte.)
   - Règles à respecter, sinon Google refuse (`redirect_uri_mismatch`) :
     URI **exacte au caractère près** — bon schéma `http`, bon hôte
     (`localhost` ≠ `127.0.0.1` pour Google), bon port `8000`,
     pas d'espace, pas de `/` final en trop.
5. **Origines JavaScript autorisées** (*Authorized JavaScript origins*) :
   laisse **vide** — inutile pour notre connexion, qui passe entièrement
   par le serveur du site.
6. Clique **Créer** (*Create*).

## Étape 5 — Récupérer l'ID client et la clé secrète

1. Juste après la création, Google affiche une fenêtre avec
   **Votre ID client** et **Votre clé secrète**, chacun avec un bouton copier.
2. Si la fenêtre est fermée : page **Clients** → clique sur le nom de ton
   client → l'ID client et le secret du client sont affichés sur sa page
   (icônes « copier » à côté).
3. Si tu as perdu le secret : sur la page du client, bouton **Régénérer** /
   **Réinitialiser le secret** (*Reset secret*) — colle ensuite le nouveau
   secret dans le site.
4. La page **Accès aux données** (*Data Access* / scopes) : **ne touche à
   rien**. Notre site demande seulement `openid email profile`, déjà inclus
   par défaut, et c'est ce qui évite toute vérification Google.

## Étape 6 — Coller les identifiants dans le site

1. Ouvre le site (serveur lancé, port 8000).
2. Barre latérale, en bas → **Se connecter** (ou clique ton avatar si déjà
   connecté localement).
3. Clique **⚙️ Configurer Google pour ce site**, ou directement le bouton
   **Continuer avec Google** : sans configuration, le bloc s'ouvre tout seul.
4. Vérifie que **l'URI affichée** dans le site est **exactement** celle que
   tu as ajoutée à l'étape 4 (copie-la ici si besoin pour corriger Google).
5. Colle **l'ID client** et la **clé secrète**, puis
   **Enregistrer la configuration sur le serveur**.
   Le statut passe à **« configuré ✓ »** et le champ secret se vide
   (normal : il est gardé côté serveur, jamais renvoyé au navigateur).

## Étape 7 — Tester

1. Clique **Continuer avec Google**.
2. Choisis ton compte Google (celui ajouté en utilisateur test) → **Continuer**.
3. Google affiche l'écran de consentement (« Go Horizon veut accéder à ton
   compte ») → **Continuer / Autoriser**.
4. Retour sur le site : tu es connecté, ta **photo** et ton nom s'affichent
   en bas de la barre latérale. La même adresse relie Gmail, Drive, Docs,
   Sheets, Slides et Agenda dans le panneau **Connexions**.
5. Teste aussi : menu du compte → **Se déconnecter** → reconnexion.
   Et si tu veux : essaie avec un compte Google **pas** en utilisateur test
   (en mode Test, Google doit le bloquer — comportement normal).

---

## Options expliquées (pour ne plus te poser de questions)

- **Externe vs Interne** : Externe = tout compte Google (Gmail perso inclus).
  Interne = seulement les comptes d'une entreprise Google Workspace. → Externe.
- **Test vs Publié** : Test = seuls les e-mails listés en « utilisateurs test »
  peuvent se connecter (parfait pour démarrer). Publié = tout le monde.
  Tu peux changer quand tu veux, page **Audience**.
- **Deux URI de redirection** (localhost + 127.0.0.1) : autorise les deux
  adresses avec lesquelles tu peux ouvrir le site.
- **Origines JavaScript** : à laisser vide pour nous (pas de bouton Google
  « magique » dans la page, tout passe par le serveur).
- **Logo et domaines autorisés** : optionnels au démarrage.
- **Nom du projet / nom du client** : libres, ils ne changent rien au
  fonctionnement, ils servent à t'organiser.
- **Scopes (accès aux données)** : ne rien ajouter ; `openid email profile`
  suffit et évite la vérification Google des applications.

## Dépannage

- **`redirect_uri_mismatch`** (Google affiche une erreur rouge) :
  l'URI envoyée par le site ≠ celle enregistrée dans Google Client.
  Recopie celle affichée dans « Configurer Google pour ce site », mot pour
  mot (schéma, hôte localhost/127.0.0.1, port 8000, `/api/auth/google/callback`,
  sans slash final), ajoute-la dans le client, **Enregistrer**, réessaie.
  Changement pris en compte en quelques secondes.
- **« Accès bloqué » / « pas un utilisateur test »** : tu es en mode Test et
  le compte utilisé n'est pas dans **Audience → Utilisateurs test**.
  Ajoute son e-mail, ou clique **Publier l'app**.
- **`invalid_client`** : mauvais ID client ou mauvaise clé secrète collés,
  ou client créé dans un **autre projet** que celui sélectionné en haut.
  Re-vérifie le projet en haut de Google Cloud, puis recopie ID + secret
  depuis la page du client (étape 5).
- **Le site dit « Configuration Google requise » alors que tu as enregistré** :
  le serveur du site (port 8000) n'est peut-être pas celui qui sert la page,
  ou la configuration n'a pas été enregistrée jusqu'au bout (statut resté
  « non configuré »). Réessaie l'enregistrement en regardant le statut passer
  à « configuré ✓ ».
- **Page blanche / serveur injoignable pendant l'enregistrement** : relance le
  serveur du site (`demarrer-go.bat` / `demarrer-go.sh`), recharge la page
  (Ctrl+F5) et recommence.
- **Tu ouvres le site avec une autre adresse/port** (ex. l'aperçu en ligne) :
  l'URI de redirection doit être celle de **cette** adresse-là. Ajoute-la
  aussi dans le client Google, rouvre la configuration du site depuis cette
  adresse et ré-enregistre (l'URI enregistrée suivra) — sinon Google bloquera.
- **Secret perdu ou partagé par erreur** : page du client →
  **Régénérer le secret**, puis recolle le nouveau dans le site. L'ancien
  cesse de fonctionner immédiatement.

## Sécurité (rappels)

- La **clé secrète** est comme un mot de passe d'application : ne la partage
  jamais, ne la mets pas dans un message public. Elle vit dans
  `google_oauth.json` sur ton serveur.
- Le **mot de passe Google** du visiteur n'est jamais saisi ni gardé dans
  Go Horizon : il ne transite que sur les pages officielles de Google.
- Après connexion, le serveur garde une session (`go_site_session`, cookie
  HttpOnly) ; la déconnexion la ferme côté serveur aussi.

# Démarrer Go Horizon

Le site fonctionne par écrit, sans mode vocal. Le serveur sert le site sur le port 8000 et relaie les demandes à l'IA.

## Sur ton ordinateur (Windows)

1. Installe **Python** depuis https://www.python.org (coche « Add python.exe to PATH »).
2. Double-clique **`demarrer-go.bat`** dans ce dossier.
3. Ouvre **http://localhost:8000**
4. Laisse la fenêtre noire ouverte pendant que tu utilises le site.

## Sur Mac / Linux

```sh
./demarrer-go.sh
```

puis ouvre http://localhost:8000

## Fichiers

- `server.py` — sert le site sur le port 8000 et relaie les demandes à l'IA.
- `demarrer-go.bat` / `demarrer-go.sh` — lanceurs du serveur.
- Aucune dépendance à installer (bibliothèque standard Python uniquement).

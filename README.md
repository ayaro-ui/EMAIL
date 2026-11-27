# Courrier : tableau de bord e-mail

Application web en Python pour gérer une boîte Gmail depuis un tableau de bord.
Elle existe en deux versions qui font la même chose :

| Fichier | Technologie | Adresse après lancement |
|---|---|---|
| `app.py` (ou `TP.py`) | Flask | http://127.0.0.1:5000 |
| `streamlit_app.py` | Streamlit | http://localhost:8501 |

## Fonctionnalités

1. **Envoyer** : e-mail personnalisé (prénom, nom, message) avec pièce jointe facultative.
2. **Non lus** : affiche les 5 derniers messages non lus (expéditeur, objet, date) sans les marquer comme lus.
3. **Filtrer** : combine expéditeur, objet, date et expression régulière dans le corps du message.
4. **Archiver** : range les 50 derniers messages dans `Archive/<catégorie>` selon des mots-clés (copie ou déplacement).
5. **Alertes** : envoie un e-mail d'alerte si un mot-clé apparaît dans un nouveau message non lu, avec vérification automatique chaque minute.

L'accueil affiche aussi des compteurs : messages envoyés, archivés et alertes déclenchées.

## Prérequis

- Python 3.9 ou plus récent
- Un compte Gmail avec la **validation en 2 étapes** activée
- Un **mot de passe d'application** Gmail (voir plus bas)
- Environ 200 à 300 Mo d'espace libre si vous installez Streamlit (Flask est beaucoup plus léger)

## Installation

Version Flask :
```
python -m pip install flask
```

Version Streamlit :
```
python -m pip install streamlit
```

## Lancement

Version Flask :
```
python app.py
```
Puis ouvrez http://127.0.0.1:5000. Laissez le terminal ouvert, et arrêtez le serveur avec `Ctrl + C`.

Version Streamlit :
```
python -m streamlit run streamlit_app.py
```
Le navigateur s'ouvre automatiquement.

## Créer un mot de passe d'application Gmail

1. Allez sur https://myaccount.google.com/security et activez la **validation en 2 étapes**.
2. Allez sur https://myaccount.google.com/apppasswords.
3. Donnez un nom (par exemple `Tableau de bord TP`) et cliquez sur **Créer**.
4. Copiez le code de 16 lettres affiché : il n'apparaît qu'une seule fois.

Votre mot de passe Gmail habituel ne fonctionne pas ici.

## Connexion

Dans l'application, saisissez votre adresse Gmail et le mot de passe d'application, puis cliquez sur « Tester et enregistrer ». Les identifiants restent en mémoire pendant l'exécution et ne sont écrits dans aucun fichier.

Serveurs Gmail par défaut : `smtp.gmail.com` (SMTP, port 465) et `imap.gmail.com` (IMAP).
Pour un autre fournisseur, modifiez ces deux serveurs.

Version Flask uniquement : vous pouvez aussi définir les variables d'environnement `MAIL_USER`, `MAIL_PWD`, `SMTP_HOST` et `IMAP_HOST` avant le lancement.

## Scénario de test

Envoyez-vous les 5 messages suivants (destinataire : votre propre adresse) :

| Objet | Message |
|---|---|
| Facture novembre | Votre facture de 250 DH, paiement avant le 30. Code 123456 |
| URGENT : validation du rapport | Merci de valider ce document important. |
| Réunion projet PFE | La réunion du projet est demain, deadline vendredi. |
| Anniversaire de Sara | Fête de famille samedi. |
| Newsletter | Rien de spécial. |

Puis vérifiez :

- **Non lus** : les 5 messages apparaissent, et restent non lus dans Gmail.
- **Filtrer** : objet `Facture` donne 1 résultat. La regex `\b\d{6}\b` ne trouve que la facture. La regex `(` affiche une erreur « Expression régulière invalide ».
- **Archiver** (règles par défaut, copie) : `factures : 1, personnel : 1, projets : 1`. Trois libellés `Archive/...` apparaissent dans Gmail.
- **Alertes** (mots-clés `urgent, important`) : le message URGENT est détecté, et vous recevez un e-mail « [ALERTE] ... ». Une seconde vérification ne renvoie pas d'e-mail.

## Erreurs fréquentes

| Message ou symptôme | Cause et solution |
|---|---|
| `No module named 'flask'` | Flask n'est pas installé : `python -m pip install flask` |
| `No space left on device` pendant l'installation | Disque plein : videz la corbeille et les fichiers temporaires, puis `python -m pip install flask --no-cache-dir` |
| Le programme se termine immédiatement | Le fichier n'est pas enregistré ou est incomplet. Enregistrez avec `Ctrl + S` et vérifiez la fin du fichier (`app.run(debug=False)`) |
| `Missing end of comment tag` | Dans `index()`, remplacez `render_template_string(PAGE)` par `return PAGE` |
| « Connexion refusée » | Mauvais mot de passe : utilisez un mot de passe d'application, pas le mot de passe Gmail |
| « Serveur IMAP injoignable » | Vérifiez la connexion Internet et le nom du serveur |
| Streamlit oublie la connexion | Normal après un rechargement de la page (F5) : reconnectez-vous |

## Sécurité

- N'écrivez jamais votre mot de passe d'application dans le code ni dans un dépôt public.
- Le serveur Flask intégré est prévu pour un usage local uniquement (ne pas l'exposer sur Internet).
- Vous pouvez supprimer un mot de passe d'application à tout moment sur la page https://myaccount.google.com/apppasswords.

## Structure du projet

```
TP EAMIL/
├── app.py              # version Flask (ou TP.py)
├── streamlit_app.py    # version Streamlit
└── README.md
```

## Modules utilisés

`smtplib` (envoi), `imaplib` (réception), `email` (lecture des messages), `re` (expressions régulières), `Flask` ou `Streamlit` (interface web).

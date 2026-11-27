# Courrier : tableau de bord e-mail (TP.py)

Application web en Python (Flask) pour gérer une boîte Gmail depuis un tableau de bord.
Tout le projet tient dans **un seul fichier : `TP.py`**.

## Fonctionnalités

1. **Envoyer** : e-mail personnalisé (prénom, nom, message) avec pièce jointe facultative.
2. **Non lus** : affiche les 5 derniers messages non lus (expéditeur, objet, date) sans les marquer comme lus.
3. **Filtrer** : combine expéditeur, objet, date et expression régulière dans le corps du message.
4. **Archiver** : range les 50 derniers messages dans `Archive/<catégorie>` selon des mots-clés (copie ou déplacement).
5. **Alertes** : envoie un e-mail d'alerte si un mot-clé apparaît dans un nouveau message non lu, avec vérification automatique chaque minute.

L'accueil affiche aussi des compteurs : messages envoyés, archivés et alertes déclenchées.

## Prérequis

- Python 3.9 ou plus récent
- Flask : `python -m pip install flask`
- Un compte Gmail avec la **validation en 2 étapes** et un **mot de passe d'application**

## Lancement

```
python TP.py
```

Ouvrez ensuite http://127.0.0.1:5000 dans le navigateur. Laissez le terminal ouvert, et arrêtez le serveur avec `Ctrl + C`.

## Mot de passe d'application Gmail

1. Activez la validation en 2 étapes : https://myaccount.google.com/security
2. Créez le mot de passe : https://myaccount.google.com/apppasswords
3. Copiez le code de 16 lettres (il n'est affiché qu'une fois).

Le mot de passe Gmail habituel ne fonctionne pas.

## Connexion

Onglet **Connexion** : saisissez l'adresse Gmail et le mot de passe d'application, puis cliquez sur « Tester et enregistrer ».
Les identifiants restent en mémoire pendant l'exécution, ils ne sont écrits dans aucun fichier.
Serveurs par défaut : `smtp.gmail.com` (port 465) et `imap.gmail.com`.

## Scénario de test

Envoyez-vous (destinataire : votre propre adresse) ces 5 messages :

| Objet | Message |
|---|---|
| Facture novembre | Votre facture de 250 DH, paiement avant le 30. Code 123456 |
| URGENT : validation du rapport | Merci de valider ce document important. |
| Réunion projet PFE | La réunion du projet est demain, deadline vendredi. |
| Anniversaire de Sara | Fête de famille samedi. |
| Newsletter | Rien de spécial. |

Vérifications :

- **Non lus** : les 5 messages apparaissent et restent non lus dans Gmail.
- **Filtrer** : objet `Facture` donne 1 résultat ; la regex `\b\d{6}\b` ne trouve que la facture ; la regex `(` affiche « Expression régulière invalide ».
- **Archiver** (règles par défaut, copie) : `factures : 1, personnel : 1, projets : 1`.
- **Alertes** (mots-clés `urgent, important`) : le message URGENT est détecté et un e-mail « [ALERTE] ... » est reçu.

## Erreurs fréquentes

| Symptôme | Solution |
|---|---|
| `No module named 'flask'` | `python -m pip install flask` |
| `No space left on device` | Libérer de la place sur C:, puis `python -m pip install flask --no-cache-dir` |
| Le programme se termine tout de suite | Enregistrer `TP.py` (`Ctrl + S`) et vérifier que le fichier finit par `app.run(debug=False)` |
| `Missing end of comment tag` | Dans `index()`, utiliser `return PAGE` |
| « Connexion refusée » | Utiliser un mot de passe d'application |
| « Serveur IMAP injoignable » | Vérifier Internet et le nom du serveur |

## Sécurité

- Ne jamais écrire le mot de passe d'application dans le code.
- Le serveur Flask intégré est réservé à un usage local.

## Modules utilisés

`smtplib` (envoi), `imaplib` (réception), `email` (lecture des messages), `re` (expressions régulières), `Flask` (interface web).

# Kenny CAPTCHA Intelligence — laboratoire indépendant

Ce dossier est volontairement **isolé** : aucun fichier de l'application Kenny Browser ou Kenny Web Explorer n'est modifié et aucun composant n'est encore branché à WebView.

## Objectif

Fournir un moteur de détection en lecture seule qui distingue :
- challenge Cloudflare actif ;
- widget Turnstile, reCAPTCHA ou hCaptcha ;
- CAPTCHA personnalisé ou signal visuel suspect ;
- page normale / challenge probablement terminé ;
- page de connexion ;
- Dashboard authentifié lorsque des preuves suffisantes sont présentes ;
- état indéterminé.

Le moteur ne résout, ne clique, ne contourne et ne soumet aucun CAPTCHA. Il sert uniquement à reconnaître l'état et à demander une intervention humaine lorsque nécessaire.

## Architecture

- `CloudflareDetector` : routes de challenge, marqueurs DOM, textes et présence éventuelle du nom du cookie `cf_clearance`.
- `GoogleCaptchaDetector` : marqueurs reCAPTCHA.
- `HCaptchaDetector` : marqueurs hCaptcha.
- `TurnstileDetector` : marqueurs Cloudflare Turnstile.
- `VisualTextDetector` : signaux issus d'un OCR fourni par l'application hôte (aucune dépendance Android/ML Kit dans ce noyau).
- `UniversalSignalDetector` : formulations et indices génériques.
- `CaptchaDecisionEngine` : fusion des preuves, confiance et état final.

## Règles de sécurité

1. `cf_clearance` seul n'est jamais une preuve que tous les CAPTCHA sont résolus, ni une preuve d'authentification.
2. Un jeton Turnstile ou reCAPTCHA n'est pas assimilé à une session utilisateur authentifiée.
3. Une page publique accessible n'autorise pas l'archivage du Dashboard.
4. L'autorisation de capture n'est vraie que pour un Dashboard explicitement reconnu, stable, sans formulaire de connexion, sur un hôte autorisé et avec des marqueurs d'authentification.
5. Toute ambiguïté reste bloquante : l'application hôte doit attendre ou demander une vérification manuelle.

## Entrée

L'application hôte devra fournir un instantané de page : URL, titre, texte visible, HTML, noms des cookies (jamais leurs valeurs), texte OCR facultatif, marqueurs visibles, stabilité et indices de connexion.

## État

Prototype autonome de détection. Il doit être testé sur des pages de challenge réelles et des pages normales avant toute intégration. Il ne modifie aucune application existante.

# Kenny CAPTCHA Intelligence — laboratoire indépendant

Ce module reste **isolé** : aucun fichier de Kenny Browser ni de Kenny Web Explorer n'est modifié. Aucun branchement Android/WebView n'est effectué à ce stade.

## Moteurs indépendants
- Cloudflare : route de challenge, signaux DOM et texte visible.
- Turnstile, Google reCAPTCHA et hCaptcha : distinction entre simple présence de widget dans le HTML et marqueur confirmé visible par l'adaptateur hôte.
- OCR : interprétation de texte fourni par un adaptateur externe (le noyau n'embarque pas encore ML Kit).
- Signaux universels : formulations génériques et marqueurs DOM.
- Décision : fusion des signaux, état prudent et autorisation d'archivage.

## États
- `CAPTCHA_ACTIVE` : preuve visible/forte d'un challenge actif.
- `VERIFICATION_SUSPECTED` : widget ou balisage présent, mais activité non confirmée. L'archivage reste bloqué.
- `VERIFICATION_PASSED_PAGE_NOT_AUTHENTICATED` : page accessible ou indice de clearance, sans preuve de compte connecté.
- `LOGIN_REQUIRED`, `AUTHENTICATED_DASHBOARD`, `NORMAL_PAGE`, `INDETERMINATE`.

## Règles de sécurité
1. Le nom `cf_clearance` n'est ni une preuve universelle de résolution, ni une preuve de connexion.
2. Un widget caché/embarqué n'est pas automatiquement déclaré CAPTCHA actif.
3. Un widget présent uniquement dans le HTML déclenche une suspicion prudente et bloque l'archivage.
4. Un CAPTCHA visible détecté ou un état ambigu bloque toujours l'archivage.
5. L'archivage n'est autorisé que sur l'hôte Dashboard autorisé, avec marqueur de compte connecté, page stable et absence de formulaire de connexion.
6. Le moteur est en lecture seule : il ne clique pas, ne résout pas, ne contourne pas et ne soumet aucun CAPTCHA.

## Limites actuelles
Le noyau ne réalise pas lui-même l'analyse visuelle d'une capture d'écran : il consomme le texte OCR et les marqueurs de visibilité fournis par l'application hôte. Les sélecteurs doivent être validés sur des pages réelles et les adaptateurs doivent calculer correctement la visibilité DOM. Les tests sont des scénarios synthétiques, pas une certification de compatibilité universelle.

## Exécution
Depuis ce dossier : `gradle run`.

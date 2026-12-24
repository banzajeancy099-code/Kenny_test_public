# Kenny Web Explorer — prototype Android

## Fonctionnalités présentes
- Navigateur WebView intégré avec JavaScript et stockage local activés.
- Exploration des liens HTTPS du même hôte que l'adresse de départ, dans une limite de 60 pages.
- Export ZIP contenant le texte, le HTML, les métadonnées JSON et les images accessibles (limite de 20 images par page et 8 Mo par image).
- Bouton flottant affiché après activation volontaire du service d'accessibilité Android ; il ouvre l'application.
- Détection indicative des pages CAPTCHA / Cloudflare : la page bloquée reste affichée dans la WebView pour permettre une résolution manuelle. L’application vérifie ensuite périodiquement si le contrôle a disparu et reprend automatiquement le crawl. Un bouton de reprise manuelle reste disponible en secours.

## Limites et sécurité
- La session persistante appartient à la WebView de l'application. Les cookies, mots de passe et données privées de Chrome ne sont pas importés et ne sont pas accessibles à cette application.
- Le service d'accessibilité ne pilote pas encore les clics dans Chrome et ne lit pas son DOM complet.
- Les CAPTCHA, authentifications et autres contrôles d'accès ne sont jamais contournés : l'utilisateur doit les résoudre lui-même dans la WebView. La reprise automatique ne démarre qu'après détection de la disparition du contrôle ; aucune soumission automatique de formulaire n'est effectuée.
- Utiliser uniquement sur des sites et contenus que vous êtes autorisé à archiver, en respectant les conditions du site, les règles d'accès et les limites de charge.
- Le détecteur de CAPTCHA est heuristique : il peut manquer certains contrôles ou mettre en pause une page contenant ces mots.

## Build
Le workflow GitHub Actions `.github/workflows/web-explorer-android.yml` est prévu pour construire un APK debug et le publier comme artifact. Un APK n'est disponible qu'après un build GitHub Actions réussi.

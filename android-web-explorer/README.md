# Kenny Web Explorer — prototype Android

## Fonctionnalités présentes
- Navigateur WebView intégré avec JavaScript et stockage local activés.
- Exploration des liens HTTPS du même hôte que l'adresse de départ, dans une limite de 60 pages.
- Export ZIP contenant le texte, le HTML, les métadonnées JSON et les images accessibles (limite de 20 images par page et 8 Mo par image).
- Bouton flottant via le service d'accessibilité Android ; l'application demande son activation au démarrage si nécessaire.
- Le service d'accessibilité est limité au package Google Chrome et tente de lire l'URL exposée par la barre d'adresse. Le bouton flottant présente ensuite une confirmation explicite avant de transmettre cette URL au moteur actuel.
- Notifications Android de progression et d'alerte CAPTCHA, sous réserve de l'autorisation de notification Android 13+.
- Détection indicative des pages CAPTCHA / Cloudflare dans la WebView de Kenny : la collecte se met en pause et vérifie périodiquement si le contrôle a disparu.

## Limites et sécurité
- Cette version est une première intégration : après confirmation, l'activité Kenny s'ouvre et le moteur WebView existant démarre. Le moteur n'est pas encore migré vers un service de collecte autonome en arrière-plan.
- Chrome n'expose pas librement le DOM complet, ses cookies ou sa session à une application Android tierce. L'accessibilité ne lit ici que les informations disponibles dans l'interface de Chrome, notamment l'URL lorsque la barre d'adresse la rend accessible.
- La collecte se déroule dans la WebView de Kenny, qui possède une session distincte de Chrome. Résoudre un CAPTCHA dans Chrome ne résout donc pas automatiquement le CAPTCHA de la WebView de Kenny. Dans cette version, l'alerte CAPTCHA demande de résoudre le contrôle dans Kenny Web Explorer.
- Le bouton flottant ne lit pas les mots de passe, champs de saisie ou cookies Chrome et n'agit pas sur les pages sans confirmation de l'utilisateur.
- Les CAPTCHA, authentifications et autres contrôles d'accès ne sont jamais contournés. Utiliser uniquement sur des sites et contenus que vous êtes autorisé à archiver, en respectant les conditions du site, les règles d'accès et les limites de charge.
- La lecture de l'URL dépend de ce que Chrome expose au service d'accessibilité ; si elle n'est pas détectée, afficher la barre d'adresse puis réessayer.
- Le détecteur de CAPTCHA est heuristique : il peut manquer certains contrôles ou mettre en pause une page contenant ces mots.

## Build
Le workflow GitHub Actions `.github/workflows/web-explorer-android.yml` construit un APK debug et le publie comme artifact après un build réussi.

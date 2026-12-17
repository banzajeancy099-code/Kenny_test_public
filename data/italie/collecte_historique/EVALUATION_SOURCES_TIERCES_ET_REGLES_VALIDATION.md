# Évaluation des sources tierces proposées — validation des données Serie A

Date : 17 décembre 2026  
Périmètre : validation des données historiques Kenny, Serie A 2023/24–2025/26.

## Décision générale

La liste proposée est utile comme inventaire de pistes, mais **elle ne constitue pas une autorisation de scraping ni une base homogène pour valider les compositions, blessures et suspensions**. Les conditions d'accès et les droits d'utilisation diffèrent selon les fournisseurs. Les faits post-match peuvent aider à contrôler une donnée descriptive ; ils ne deviennent pas des informations disponibles avant le coup d'envoi.

Kenny interdit l'utilisation des cotes. Tout champ de cote doit être exclu à la lecture et ne doit jamais être stocké, affiché, transformé en feature ou transmis au modèle.

## Décision par fournisseur

| Fournisseur | Décision Kenny | Utilité possible | Limite / motif |
|---|---|---|---|
| football-data.co.uk | **EXCLU pour entraînement et collecte automatisée** | Contrôle descriptif ponctuel de résultats/statistiques si une permission compatible est établie | Le site indique que les fichiers gratuits sont destinés à l'usage privé/personnel ou académique, et exclut les produits commerciaux ou d'entraînement de données IA, ainsi que les bots/scrapers. La politique de téléchargement demande au plus une récupération automatisée légère deux fois par semaine. Les fichiers contiennent aussi des cotes : ne jamais importer ces colonnes. |
| FBref / Sports Reference | **EXCLU pour KTE et scraping automatisé non autorisé** | Vérification manuelle limitée d'un fait public seulement si les conditions applicables l'autorisent | Les conditions interdisent l'usage de contenu pour entraîner, affiner, prompter ou instruire des modèles IA, et restreignent la constitution de bases substitutives. La page bot indique une limite technique de 10 requêtes/minute, mais cette limite n'est pas une licence. En janvier 2026, FBref a annoncé la suppression des données avancées Opta après fin de licence : ne pas supposer que les xG historiques y sont encore disponibles. |
| Transfermarkt | **EXCLU pour scraping automatisé sans autorisation écrite** | Aucune collecte automatisée planifiée | Les conditions Transfermarkt interdisent l'accès/copie par bots, spiders, screen scraping et autres processus automatisés, et interdisent l'utilisation de contenu pour l'entraînement/développement IA. Les bibliothèques communautaires ne confèrent aucun droit. |
| Understat | **EN ATTENTE — pas d'automatisation tant que les règles d'accès ne sont pas vérifiées** | xG et tirs post-match, comme source secondaire distincte si usage autorisé | Les bibliothèques communautaires sont des scrapers non officiels, pas une API contractuelle. La disponibilité technique d'URL AJAX n'est pas une permission. La politique robots et les conditions doivent être vérifiées directement avant tout appel automatisé. Les valeurs xG sont propres au modèle Understat et ne doivent pas être mélangées avec d'autres fournisseurs. Données post-match, non H-3 par défaut. |
| worldfootball.net | **EXCLU si la méthode contourne Cloudflare ou une protection anti-bot** | Consultation manuelle éventuelle si autorisée | Une bibliothèque qui « simule un comportement humain » pour contourner une protection n'est pas acceptable. Ne pas utiliser de proxy, d'empreinte navigateur, de CAPTCHA solver ou de contournement. |
| Sofascore | **EXCLU sans consentement écrit explicite** | Aucun scraping | Les conditions interdisent l'extraction/réutilisation de parties substantielles de la base et le scraping/agrégation/reproduction sans consentement exprès ; elles interdisent aussi la surcharge par requêtes automatisées. Sofascore indique ne pas fournir ses endpoints API en raison d'accords fournisseurs. |

## Adéquation aux deux besoins prioritaires

### Compositions officielles sur 1 140 matchs

- football-data.co.uk : ne fournit pas les feuilles de match détaillées requises.
- FBref : les tableaux de joueurs ne remplacent pas une feuille officielle titulaire/remplaçant et l'usage KTE est interdit par les conditions consultées.
- Transfermarkt : ne pas scraper.
- Understat : ne pas le considérer comme source de feuilles officielles.
- worldfootball.net : ne pas contourner les protections.
- Sofascore : ne pas scraper sans consentement.

**Source prioritaire :** rapports de match PDF officiels Lega Serie A déjà identifiés dans le registre de sources officielles. Construire l'index des rapports par match et extraire les titulaires, bancs et formations. Ces rapports post-match peuvent valider la composition finale, mais pas prouver qu'elle était disponible H-3. Pour H-3, il faut une archive horodatée de la publication initiale avant le coup d'envoi.

### Blessures et suspensions historiques

- Suspensions : privilégier les décisions officielles du Giudice Sportivo/FIGC, avec décisions d'appel et dates d'effet reliées aux matchs.
- Blessures : privilégier les communiqués médicaux officiels des clubs et les annonces de disponibilité d'avant-match. Distinguer diagnostic publié, doute, retour, maladie et simple non-sélection.
- Les fournisseurs statistiques généralistes ne doivent pas servir à déduire une blessure à partir d'une absence de minutes ou d'une non-titularisation.

## Règles de validation à appliquer

1. Identité : faire correspondre sans ambiguïté le match, le club et le joueur ; conserver les identifiants source et Kenny.
2. Sémantique : ne pas assimiler annonce, publication, enregistrement fédéral, date d'effet et date d'observation.
3. Corroboration : conserver les contradictions ; une source secondaire ne remplace pas une décision officielle ou un communiqué médical.
4. Temporalité : pour toute utilisation pré-match, exiger une preuve indépendante que `source_available_at_utc <= kickoff_utc - 3 heures`. Un rapport final, une date de collecte, un champ HTTP Last-Modified ou une date d'article non corroborée ne suffit pas.
5. Isolation : conserver le fournisseur, son modèle statistique, sa version et sa provenance ; ne jamais fusionner les xG de sources différentes comme s'ils étaient équivalents.
6. Cotes : exclues intégralement, sans exception.
7. Licence : conserver la version des conditions consultées et le statut d'autorisation avant toute collecte automatisée ou utilisation de données dérivées.

## Sources de politique consultées

- Football-Data, notice d'utilisation : https://football-data.co.uk/data
- Football-Data, fair data usage policy : https://football-data.co.uk/contact.php
- Sports Reference, Terms of Use : https://static.fbref.com/termsofuse.html
- Sports Reference, Bot/Scraping/Crawler Traffic : https://www.sports-reference.com/bot-traffic.html
- Sports Reference, annonce de suppression des données avancées FBref (20 janvier 2026) : https://www.sports-reference.com/blog/category/advanced-stats/
- Transfermarkt, Terms of Use : https://www.transfermarkt.us/intern/anb
- Sofascore, Terms & Conditions : https://www.sofascore.com/terms-and-conditions
- Sofascore, API availability FAQ : https://sofascore.helpscoutdocs.com/article/129-sports-data-api-availability

Pour Understat et worldfootball.net, l'autorisation d'automatisation n'a pas été établie par une source contractuelle officielle dans cette revue : leur statut reste bloqué jusqu'à vérification directe.

## Exécution

Cette revue est documentaire uniquement. Aucun scraper de ces fournisseurs n'a été lancé, aucun fichier de données n'a été téléchargé depuis eux, aucune clé/API payante n'a été utilisée, aucune écriture Neon et aucun entraînement KTE n'ont eu lieu.

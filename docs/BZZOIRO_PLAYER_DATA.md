# Bzzoiro — données joueurs et mercato

Périmètre transféré dans le dépôt de test public pour valider les routes joueurs Bzzoiro.

Routes à contrôler :
- `/api/v2/players/?name=...` : recherche d'un joueur.
- `/api/v2/players/{id}/` : profil.
- `/api/v2/players/{id}/transfers/` : historique des mouvements et clubs.
- `/api/v2/players/{id}/stats/` : statistiques individuelles.
- `/api/v2/teams/{id}/player-stats/` : statistiques par équipe (à tester séparément après validation du contrat des routes joueur).

Règles Kenny :
- Ne retenir que la date effective d'arrivée au club.
- Pour un prêt, retenir la date effective de début du prêt.
- Pour un retour de prêt, retenir la date effective du retour.
- Ne pas confondre date d'annonce, date d'enregistrement et date effective.
- Une date non vérifiable reste `NULL`.
- Rapprocher les identifiants Transfermarkt avec le nom, le club, la nationalité et le poste ; ne jamais joindre sur le nom seul.
- Le contexte mercato doit être reconstruit à la date de chaque coup d'envoi : aucun transfert futur ne peut apparaître dans une rencontre antérieure.

Le smoke test appelle uniquement les quatre routes joueurs, sur un joueur de contrôle, sans écriture Neon, sans entraînement, sans cotes et sans intégration au modèle. Il ne publie que les noms des champs et les nombres d'enregistrements, pas les réponses personnelles complètes.

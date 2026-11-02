# Dépannage — Alya Skin

## Vérifier version et environnement

Exécuter la commande de version avec le Python du virtualenv Odoo 19, pas le Python global. Le résultat observé sur le poste est Odoo Server 19.0 avec Python 3.12.15.

## Port 8069 déjà utilisé

Ne démarrez pas une deuxième instance sur le port. Vérifiez l’instance active et ouvrez son interface. Arrêtez uniquement le processus que vous avez vous-même lancé, avec Ctrl+C dans son terminal.

## PostgreSQL

Odoo 19 accepte PostgreSQL 13 ou plus. PostgreSQL 15.19 est présent et a répondu « accepting connections » sur 127.0.0.1:5432. Si la base ne répond pas, vérifier l’état du service sans redémarrer/modifier la configuration globale sans autorisation.

## Base incorrecte sélectionnée

Toujours démarrer avec `--database=alya_skin_dev --no-database-list`. Un lancement sans base explicite a utilisé la base par défaut `tp_odoo`; son cron d’entretien Odoo a purgé des lignes temporaires internes. Aucun enregistrement métier n’a été volontairement modifié, mais il y a eu cette écriture technique. Ne pas démarrer le projet avec une base non choisie.

## Écriture refusée au démarrage

Le premier essai a tenté de créer un répertoire relatif dans l’installation Odoo existante, ce qui a été refusé. Le démarrage de vérification utilise désormais data/odoo-runtime dans le projet. Garder les données d’exécution hors du cœur Odoo.

## Connexion HTTP 200 mais modules absents

Une page de connexion valide ne prouve pas que la base Alya existe, que les applications sont installées ni que les modules personnalisés sont chargés. Vérifier explicitement la base utilisée, l’addons_path et l’état des modules.

## Courriels

Un e-mail « envoyé » par un cron peut uniquement être mis en file Odoo. Vérifier SMTP et la file technique avant d’affirmer la réception par un client.

## Fiche PDF QWeb

Le rapport Alya est déclaré dans le module et son HTML a été rendu, mais l’impression Odoo reste bloquée : `wkhtmltopdf` n’est pas présent dans le PATH. La page amont liste un installateur macOS 64 bits sans architecture Apple Silicon distincte et le dépôt de packaging est archivé. Aucun paquet n’a été installé; ne pas annoncer que le PDF Odoo a été généré. Voir les sources et l’analyse dans `GUIDE_INSTALLATION_MAC.md`.

## Fiche produit eCommerce 403

Si un visiteur public reçoit une erreur d’accès `stock.warehouse` sur une fiche d’un produit épuisé, vérifier le rendu du nouveau champ `free_qty`. Le template Alya emploie maintenant `product_variant.sudo()` pour cette simple lecture d’affichage. Le serveur doit être arrêté puis le module mis à jour avant nouvelle vérification.

## Export PDF et SMTP

Un courriel à l’état `outgoing` est dans la file, pas nécessairement livré. Configurer un serveur sortant uniquement avec des secrets fournis de manière appropriée, puis observer son état sans publier le mot de passe ni les données privées.


### Le nouveau guide `/guide-routine` renvoie 404 sur un ancien serveur

Le code de contrôleur est importé au démarrage du processus Odoo. Après ajout d’une route, arrêter l’ancienne instance depuis le terminal qui la sert puis redémarrer Odoo avec les chemins du projet. Le code final a été testé sur `http://localhost:8073/`; les processus précédemment ouverts sur 8069/8072 peuvent servir une ancienne version.

### L’adresse/le logo n’a pas changé

Recharger avec `⌘⇧R` après le redémarrage du serveur; le logo et les bundles frontend sont mis en cache. Vérifier sur le site que l’en-tête montre Alya Skin et que le footer montre El Jadida et `06 56 04 27 32`.

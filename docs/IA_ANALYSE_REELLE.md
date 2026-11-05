# Analyse de peau par IA réelle

Le module `alyaskin_ai_advisor` peut analyser la photo de la cliente avec un vrai modèle de
vision, au lieu du bilan fictif du mode « mock ». Le parcours d'achat ne change pas : 50 DH,
paiement, accès valable 7 jours, une analyse par achat. La règle ne change pas non plus : le
modèle ne décrit que des signes cosmétiques visibles, jamais un diagnostic médical.

## Fournisseurs

| Code | Service | Modèle par défaut | Clé (variable d'environnement) |
|---|---|---|---|
| `mock` | Démo locale, aucun envoi | — | — |
| `gemini` | Google AI Studio, API `generateContent` | `gemini-3.5-flash-lite` | `GEMINI_API_KEY` |
| `anthropic` | API Claude Messages | `claude-sonnet-5-5` | `ANTHROPIC_API_KEY` |
| `openai_compatible` | `/chat/completions` (Groq, proxy) | `qwen/qwen3.8-27b` | `ALYA_AI_API_KEY` |

Les modèles et les formats d'image ont été vérifiés dans les documentations officielles en
novembre 2026 :

- `gemini-3.5-flash-lite` et `gemini-3.8-flash` sont stables, acceptent les images et produisent
  une sortie JSON structurée. Le 5 novembre 2026, `gemini-3.8-flash` répondait 503 (« high
  demand ») ou ne répondait pas en 90 s au palier gratuit. Flash-Lite répondait en 2 à 6 s :
  c'est donc le modèle par défaut. Pour essayer `gemini-3.8-flash`, saisissez-le dans « Modèle ».
- Les modèles Claude acceptent les images et produisent une sortie structurée avec
  `output_config.format`.
- Sur Groq, la documentation ne cite que deux modèles qui acceptent les images :
  `qwen/qwen3.8-27b` et `meta-models/muse-spark-open`, ce dernier en accès restreint. Un autre
  modèle Groq retire l'analyse de la vente.

Pour Gemini, l'API `generateContent` est utilisée plutôt que la nouvelle API Interactions, car
Interactions conserve les requêtes côté Google par défaut.

Le code se trouve dans `models/ai_providers.py`. Chaque fournisseur a une seule méthode,
`analyser(image, contexte)`, et le reste du module ne sait pas lequel est actif.

## Configuration

Les réglages sont dans **Paramètres → Conseiller IA Alya** et sont enregistrés comme paramètres
système :

| Paramètre | Rôle | Défaut |
|---|---|---|
| `alyaskin_ai.provider` | `mock`, `gemini`, `anthropic` ou `openai_compatible` | `mock` |
| `alyaskin_ai.model` | Modèle. Vide, ou modèle d'un autre fournisseur : la valeur par défaut est utilisée. | vide |
| `alyaskin_ai.tier` | `free` ou `paid` | `free` |
| `alyaskin_ai.base_url` | URL du service compatible OpenAI | `https://api.groq.com/openai/v1` |
| `alyaskin_ai.timeout` | Délai d'attente en secondes | 60 |
| `alyaskin_ai.max_retries` | Nouveaux essais après une panne réseau ou un délai dépassé | 1 |
| `alyaskin_ai.hourly_cap` | Appels par heure, par IP et par compte | 10 |
| `alyaskin_ai.production` | `1` force le mode production | vide |
| `alyaskin_ai.api_key` | Clé de repli, pour le développement uniquement | vide |

Le préfixe `alyaskin_ai.` existait déjà et a été conservé, ce qui évite une migration des
réglages.

### Clés

- **En production, utilisez uniquement la variable d'environnement** du processus Odoo. Une clé
  saisie dans les paramètres est stockée en base, donc copiée dans chaque sauvegarde.
- Une clé n'apparaît jamais dans le code, dans Git, dans le journal ni dans un message affiché à
  la cliente. Pour Gemini, elle passe dans l'en-tête `x-goog-api-key` et jamais dans l'URL.
- Pour définir la clé sous Windows pour votre compte, puis relancer Odoo :

```bash
setx GEMINI_API_KEY "votre-clé"
```

- Avec un service Windows ou Docker, définissez la variable dans la configuration du service.
  Les fichiers `.env` sont exclus de Git.

## Passer du mode mock au mode réel

1. Créez une clé dans Google AI Studio et définissez `GEMINI_API_KEY`, puis relancez Odoo.
2. Déposez quelques photos dans `design/test_photos/` (voir le `LISEZMOI.md` de ce dossier), puis
   lancez le test manuel :

```bash
python odoo-bin shell -c odoo-alya.conf -d alya_skin_dev --no-http < scripts/test_ai_real.py
```

   Le script affiche pour chaque photo le bilan, la durée et les tokens, puis vérifie que deux
   photos différentes donnent deux bilans différents. Il n'enregistre rien en base.
3. Dans **Paramètres → Conseiller IA Alya**, choisissez « Google Gemini » et gardez le palier
   « Gratuit » tant que vous êtes en démo.
4. Vérifiez qu'aucun avertissement ne s'affiche en haut du bloc « Analyse photo ».

## Ce que voit la cliente

- **Mock** : bandeau « Démo : résultat fictif, aucune IA n'analyse votre photo », sur la page
  d'achat, la page photo, le bilan et le PDF.
- **Palier gratuit** : bandeau « Démo : analyse par un service d'IA gratuit, n'envoyez pas de
  vraies photos de clientes ».
- **Palier payant** : pas de bandeau. Le bilan et le PDF indiquent « Analyse réalisée par Google
  (Gemini) le … ».
- **Consentement** : il nomme le prestataire actif, par exemple « envoyée à Google (Gemini),
  prestataire d'intelligence artificielle tiers, uniquement pour réaliser cette analyse ». Il
  rappelle aussi la suppression des données depuis le rapport. La page `/alya/conditions` nomme le
  même prestataire.

## Garde-fous

### Vente

L'analyse est retirée de la vente dans quatre cas :

- la clé est absente ;
- le fournisseur est inconnu ;
- le modèle compatible OpenAI n'accepte pas les images ;
- la base est en production et le fournisseur est `mock` ou au palier gratuit.

Le blocage s'applique à trois endroits : l'ajout au panier, la page d'achat (bouton désactivé,
message à la cliente) et le paiement. L'administrateur voit la raison dans les paramètres.

### Base de production

Une base est considérée en production quand un moyen de paiement en ligne réel est activé. Le
fournisseur « Démo », le paiement à la livraison et le virement ne comptent pas. Le paramètre
`alyaskin_ai.production=1` force ce mode.

### Analyse déjà payée

Une analyse déjà payée n'est jamais bloquée. Une panne, un quota atteint, une clé absente ou une
photo refusée affichent un message poli et l'analyse reste valable 7 jours, sans nouveau
paiement.

### Limites d'appels

- **Par commande** : 3 appels au fournisseur au plus. Les refus locaux ne comptent pas (photo trop
  sombre, floue, trop petite, ou clé absente). Après 3 appels, la cliente est invitée à écrire à
  alyaskin@gmail.com. Le bouton « Rouvrir les essais d'analyse » de la fiche
  **Ventes → Analyses Alya** lui rend ses essais.
- **Par heure** : `alyaskin_ai.hourly_cap` appels par IP et par compte. Ce compteur est gardé en
  mémoire du processus Odoo : il repart à zéro au redémarrage et il est propre à chaque processus.

### Réponses invalides

La réponse est validée en Python, avec les mêmes listes que le reste du module :

- champs exacts ;
- types de peau, zones, préoccupations, signaux d'alerte et questions pris dans les listes du
  module ;
- `confidence` entre 0 et 1 ;
- 8 observations au plus, de 180 caractères au plus ;
- aucun nom de maladie, aucun âge.

Une réponse invalide donne lieu à un seul nouvel essai, puis à une erreur propre. Une erreur 429
n'est pas réessayée.

### Photo

La photo est contrôlée localement avant l'envoi : format, taille, luminosité, netteté. Elle est
ensuite réduite à 1 024 px de côté au plus et réencodée en JPEG, ce qui supprime les métadonnées
EXIF, dont la localisation. Elle n'est jamais écrite sur disque, en base ni dans le journal. Si le
modèle répond « pas de visage », « trop sombre » ou « floue », la cliente peut envoyer une autre
photo et l'analyse n'est pas consommée.

### Journal

Chaque appel écrit une ligne `Analyse Alya S000xx : fournisseur=… modèle=… durée=… tokens_entrée=…
tokens_sortie=… tokens_réflexion=… statut=…`. Elle ne contient jamais la photo, la clé ni le
contenu de la réponse.

## Limites des paliers gratuits

- **Gemini gratuit** : d'après la page de tarifs Google, les contenus envoyés au palier gratuit
  servent à améliorer les produits Google, ce qui n'est pas le cas au palier payant. Les quotas
  sont faibles et peuvent changer sans préavis : une erreur 429 affiche « Le service d'analyse
  est très sollicité ».
- **Groq ou proxy gratuit** : la conservation des données et les quotas dépendent du service.
  Lisez ses conditions avant tout envoi.
- Dans tous les cas, **aucune vraie photo de cliente au palier gratuit**. Le bandeau le rappelle.

## Coût par analyse (Gemini 3.5 Flash-Lite, palier payant)

Mesures du 5 novembre 2026 sur des appels réels : environ 1 465 tokens en entrée (image,
consignes et schéma) et environ 100 tokens en sortie.

| Poste | Tokens | Prix public | Coût |
|---|---|---|---|
| Entrée | environ 1 500 | 0,30 $ par million | environ 0,00045 $ |
| Sortie | environ 100 à 400 | 2,50 $ par million | environ 0,0003 à 0,001 $ |
| **Total par appel** | | | **environ 0,001 $ (environ 0,01 DH)** |

Avec 3 appels au plus par commande, le coût reste bien inférieur à 0,1 DH pour une analyse
vendue 50 DH. Avec `gemini-3.8-flash` (0,75 $ et 3,75 $ par million jusqu'au 31/12/2026, puis le
double), comptez environ 0,005 à 0,01 $ par appel. Le script manuel et le journal affichent les
tokens réels. Les tarifs d'Anthropic et de Groq n'ont pas été relevés ici : consultez leurs pages
de tarifs avant de les utiliser.

## Checklist de mise en production

- [ ] Palier **payant** activé chez le fournisseur, et `alyaskin_ai.tier` réglé sur `paid`.
- [ ] Clé fournie **uniquement** par variable d'environnement, et paramètre `alyaskin_ai.api_key`
      vide.
- [ ] **Plafond de dépense** et alertes de budget configurés dans la console du fournisseur (Google
      Cloud Billing pour Gemini).
- [ ] **Consentement et conditions relus par un juriste**, au regard de la loi marocaine 09-08 et
      des exigences de la CNDP. Points à faire relire :
  - la déclaration du traitement auprès de la CNDP (photo du visage, réponses, bilan) ;
  - l'autorisation du **transfert vers un pays tiers**, car le prestataire traite la photo hors du
    Maroc ;
  - la durée de conservation chez le prestataire, et les conditions de traitement des données
    signées avec lui ;
  - la formulation exacte des cases de consentement de la page photo et de la section « Votre
    photo » de `/alya/conditions` ;
  - la mention que l'image d'un visage peut révéler des données sensibles, même si le service n'en
    tire rien.
- [ ] **Test sur plusieurs carnations** (claire, mate, foncée), avec des photos dont les personnes
      ont donné leur accord :
  - lancer `scripts/test_ai_real.py` ;
  - vérifier qu'une carnation foncée n'est pas décrite comme « rougeurs » ou « teint terne » ;
  - vérifier que les bilans diffèrent d'une photo à l'autre.
- [ ] Le bandeau « Démo » a disparu de la page photo, du bilan et du PDF, et le PDF indique le
      fournisseur et la date.
- [ ] `alyaskin_ai.hourly_cap` est adapté au trafic. Avec plusieurs processus Odoo, le plafond
      horaire s'applique par processus.
- [ ] La suppression des données depuis le rapport a été testée.

## Tests

```bash
python odoo-bin -c odoo-alya.conf -d alya_test_auto -u alyaskin_ai_advisor --test-enable --test-tags=/alyaskin_ai_advisor --stop-after-init --http-port=8076
```

Le fichier `tests/test_ai_providers.py` simule chaque API, sans appel réseau. Il couvre :

- une réponse valide ;
- un JSON invalide, suivi d'un nouvel essai ;
- un dépassement du délai ;
- une erreur 429 ;
- une clé absente ;
- une photo sans visage ;
- un fournisseur inconnu ;
- le garde-fou de production ;
- un modèle Groq qui n'accepte pas les images ;
- la limite de 3 appels par commande ;
- le plafond horaire ;
- la suppression de l'EXIF ;
- le bandeau du PDF.

Les captures de recette sont dans `design/screenshots/ai_real/`.

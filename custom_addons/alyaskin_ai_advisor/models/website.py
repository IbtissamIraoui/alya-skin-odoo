from odoo import models
from odoo.fields import Domain


class Website(models.Model):
    _inherit = "website"

    def sale_product_domain(self):
        """Retire le service d'analyse des listes de la boutique.

        Ce domaine sert à la grille /shop, à la recherche et à ses suggestions, aux filtres
        (attributs, prix, catégories), aux produits accessoires/alternatifs, au plan du site
        et aux flux produits. L'achat n'en dépend pas : l'ajout au panier vérifie
        `_is_add_to_cart_allowed` (publié + `website._product_domain()`), d'où un produit
        qui reste publié et achetable depuis /guide-routine-premium.
        """
        return Domain.AND([super().sale_product_domain(), [("alya_analysis_service", "=", False)]])

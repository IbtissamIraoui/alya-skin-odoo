// Appels Odoo : produits, panier (route standard /shop/cart/add), alerte de retour en stock.

async function jsonRpc(url, params) {
    const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", method: "call", id: Date.now(), params }),
    });
    const data = await response.json();
    if (data.error) {
        throw new Error(data.error.data?.message || "Erreur du serveur");
    }
    return data.result;
}

export async function fetchCatalog() {
    const response = await fetch("/boutique-3d/products", { headers: { Accept: "application/json" } });
    if (!response.ok) {
        throw new Error(`Catalogue indisponible (${response.status})`);
    }
    return response.json();
}

export async function fetchCart() {
    const response = await fetch("/boutique-3d/panier", { headers: { Accept: "application/json" } });
    return response.ok ? response.json() : null;
}

// Met à jour les compteurs du header comme le fait website_sale (updateCartNavBar)
export function updateHeaderCart(quantity) {
    try {
        window.sessionStorage.setItem("website_sale_cart_quantity", quantity);
    } catch {
        // Stockage indisponible : seul l'affichage est mis à jour.
    }
    document.querySelector("li.o_wsale_my_cart")?.classList.remove("d-none");
    for (const element of document.querySelectorAll(".my_cart_quantity")) {
        element.textContent = quantity;
        element.classList.toggle("d-none", !quantity);
    }
}

export async function addToCart(product, quantity) {
    const result = await jsonRpc("/shop/cart/add", {
        product_template_id: product.template_id,
        product_id: product.variant_id,
        quantity,
    });
    if (!result?.quantity) {
        throw new Error(result?.notification_info?.warning || "Ce produit n’a pas pu être ajouté.");
    }
    updateHeaderCart(result.cart_quantity);
    return result;
}

// Réutilise le formulaire d'alerte existant ; le statut est lu dans l'URL de redirection.
export async function requestStockAlert(product, email, csrfToken) {
    const body = new FormData();
    body.append("csrf_token", csrfToken);
    body.append("product_tmpl_id", product.template_id);
    body.append("email", email);
    const response = await fetch("/shop/stock-notify", { method: "POST", body });
    return new URL(response.url).searchParams.get("stock_notify") || "error";
}

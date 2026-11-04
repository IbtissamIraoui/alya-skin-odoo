/** Plateau de soins de la vitrine et ajout groupé au panier (route standard /shop/cart/add). */
/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

const STORAGE_KEY = "alya_ritual_tray";

function readTray() {
    try {
        return JSON.parse(window.sessionStorage.getItem(STORAGE_KEY)) || [];
    } catch {
        return [];
    }
}

function writeTray(items) {
    try {
        window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch {
        // Stockage indisponible (navigation privée) : le plateau reste en mémoire.
    }
}

async function addToCart(lines) {
    for (const [tmpl, variant] of lines) {
        await rpc("/shop/cart/add", {
            product_template_id: tmpl,
            product_id: variant,
            quantity: 1,
        });
    }
    window.location.href = "/shop/cart";
}

publicWidget.registry.AlyaRitualTray = publicWidget.Widget.extend({
    selector: "#wrap:has(.alya-tray)",
    events: {
        "click .alya-ritual-toggle": "_onToggle",
        "click [data-alya-tray-remove]": "_onRemove",
        "click [data-alya-tray-submit]": "_onSubmit",
    },
    start() {
        this.tray = this.el.querySelector(".alya-tray");
        this.items = readTray();
        this._render();
        return this._super(...arguments);
    },
    _format(amount) {
        const symbol = this.tray?.dataset.currency || "DH";
        const value = amount.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        return this.tray?.dataset.currencyPosition === "before" ? `${symbol} ${value}` : `${value} ${symbol}`;
    },
    _render() {
        const selected = new Set(this.items.map((item) => item.variant));
        this.el.querySelectorAll(".alya-ritual-toggle").forEach((button) => {
            const data = JSON.parse(button.dataset.alyaRitual);
            button.setAttribute("aria-pressed", selected.has(data.variant) ? "true" : "false");
        });
        if (!this.tray) {
            return;
        }
        this.tray.hidden = !this.items.length;
        const list = this.tray.querySelector("[data-alya-tray-items]");
        list.replaceChildren(...this.items.map((item) => {
            const li = document.createElement("li");
            const name = document.createElement("span");
            name.textContent = item.name;
            const remove = document.createElement("button");
            remove.type = "button";
            remove.dataset.alyaTrayRemove = item.variant;
            remove.setAttribute("aria-label", `Retirer ${item.name}`);
            remove.textContent = "×";
            li.append(name, remove);
            return li;
        }));
        const count = this.items.length;
        this.tray.querySelector("[data-alya-tray-count]").textContent = `${count} soin${count > 1 ? "s" : ""}`;
        const total = this.items.reduce((sum, item) => sum + (Number(item.price) || 0), 0);
        this.tray.querySelector("[data-alya-tray-total]").textContent = this._format(total);
    },
    _onToggle(ev) {
        const data = JSON.parse(ev.currentTarget.dataset.alyaRitual);
        const index = this.items.findIndex((item) => item.variant === data.variant);
        if (index >= 0) {
            this.items.splice(index, 1);
        } else {
            this.items.push(data);
        }
        writeTray(this.items);
        this._render();
    },
    _onRemove(ev) {
        const variant = Number(ev.currentTarget.dataset.alyaTrayRemove);
        this.items = this.items.filter((item) => item.variant !== variant);
        writeTray(this.items);
        this._render();
    },
    async _onSubmit(ev) {
        const button = ev.currentTarget;
        const status = this.tray.querySelector("[data-alya-tray-status]");
        button.disabled = true;
        try {
            const lines = this.items.map((item) => [item.tmpl, item.variant]);
            writeTray([]);
            await addToCart(lines);
        } catch {
            writeTray(this.items);
            status.textContent = "Impossible d’ajouter la sélection au panier. Réessayez.";
            status.classList.remove("d-none");
            button.disabled = false;
        }
    },
});

// Bouton « Tout ajouter au panier » du guide de routine
publicWidget.registry.AlyaCartAddAll = publicWidget.Widget.extend({
    selector: "[data-alya-cart-add]",
    events: { click: "_onClick" },
    async _onClick() {
        this.el.disabled = true;
        try {
            await addToCart(JSON.parse(this.el.dataset.alyaCartAdd));
        } catch {
            this.el.disabled = false;
            this.el.insertAdjacentHTML("afterend",
                '<p class="alert alert-danger mt-2 mb-0" role="alert">Impossible d’ajouter la sélection au panier. Réessayez.</p>');
        }
    },
});

// Interface HTML autour de la scène : chargement, HUD, étiquette, fiche produit, liste, aide, plan.

const SVG_NS = "http://www.w3.org/2000/svg";

const HELP_KEY = "alya3d_help_seen";

function storageGet(key) {
    try {
        return window.localStorage.getItem(key);
    } catch {
        return null;
    }
}

function storageSet(key, value) {
    try {
        window.localStorage.setItem(key, value);
    } catch {
        // Stockage indisponible : l'aide sera simplement réaffichée.
    }
}

function fillChips(container, values) {
    const list = container.querySelector("ul");
    list.replaceChildren(...values.map((value) => {
        const item = document.createElement("li");
        item.className = "alya-badge alya-badge--rose";
        item.textContent = value;
        return item;
    }));
    container.hidden = !values.length;
}

export function createUI(root, { onAdd, onNotify, onAisle, onSelect, onDialogChange }) {
    const $ = (selector) => root.querySelector(selector);
    const loading = $("[data-alya3d-loading]");
    const progress = $("[data-alya3d-progress]");
    const label = $("[data-alya3d-label]");
    const toasts = $("[data-alya3d-toasts]");
    const sheet = $("[data-alya3d-sheet]");
    const help = $("[data-alya3d-help]");
    const list = $("[data-alya3d-list]");
    const dialogs = [sheet, help, list];
    let current = null;

    for (const dialog of dialogs) {
        dialog.addEventListener("close", () => onDialogChange(dialogs.some((item) => item.open)));
    }
    const open = (dialog) => {
        dialog.showModal();
        onDialogChange(true);
    };

    $("[data-alya3d-help-open]").addEventListener("click", () => open(help));
    $("[data-alya3d-list-open]").addEventListener("click", () => open(list));
    $("[data-alya3d-list-close]").addEventListener("click", () => list.close());
    $("[data-alya3d-sheet-close]").addEventListener("click", () => sheet.close());
    $("[data-alya3d-aisle]").addEventListener("change", (event) => {
        if (event.target.value) {
            onAisle(event.target.value);
            event.target.value = "";
            event.target.blur();
        }
    });

    $("[data-alya3d-sheet-add]").addEventListener("click", async (event) => {
        const button = event.currentTarget;
        const quantity = Math.max(1, parseInt($("[data-alya3d-sheet-qty]").value, 10) || 1);
        button.disabled = true;
        try {
            await onAdd(current, quantity);
            sheet.close();
        } finally {
            button.disabled = false;
        }
    });
    $("[data-alya3d-sheet-notify]").addEventListener("submit", async (event) => {
        event.preventDefault();
        const email = event.currentTarget.elements.email.value.trim();
        await onNotify(current, email);
    });

    return {
        setProgress(ratio, text) {
            const percent = Math.round(Math.min(1, Math.max(0, ratio)) * 100);
            progress.querySelector("span").style.width = `${percent}%`;
            progress.setAttribute("aria-valuenow", percent);
            if (text) $("[data-alya3d-loading-text]").textContent = text;
        },
        hideLoading() {
            loading.classList.add("is-done");
            loading.setAttribute("aria-hidden", "true");
            if (!storageGet(HELP_KEY)) {
                storageSet(HELP_KEY, "1");
                open(help);
            }
        },
        toast(message) {
            const item = document.createElement("p");
            item.textContent = message;
            toasts.append(item);
            setTimeout(() => item.remove(), 3200);
        },
        setCart(cart) {
            if (!cart) return;
            $("[data-alya3d-cart-count]").textContent = cart.quantity;
            $("[data-alya3d-cart-total]").textContent = cart.amount_label;
        },
        showLabel(product, x, y) {
            if (!product) {
                label.hidden = true;
                return;
            }
            label.replaceChildren();
            const name = document.createElement("strong");
            name.textContent = product.name;
            const price = document.createElement("span");
            price.textContent = product.in_stock ? product.price_label : `${product.price_label} · en rupture`;
            label.append(name, price);
            const rect = root.getBoundingClientRect();
            label.style.left = `${x - rect.left}px`;
            label.style.top = `${y - rect.top}px`;
            label.hidden = false;
        },
        openSheet(product) {
            current = product;
            $("[data-alya3d-sheet-name]").textContent = product.name;
            $("[data-alya3d-sheet-category]").textContent = product.category;
            $("[data-alya3d-sheet-price]").textContent = product.price_label;
            const image = $("[data-alya3d-sheet-image]");
            image.src = product.image_url.replace("image_256", "image_512");
            image.alt = product.name;
            $(".alya-shop3d__sheet-body").classList.toggle("is-out", !product.in_stock);
            $("[data-alya3d-sheet-stock]").textContent = product.in_stock
                ? `En stock (${product.quantity_label})`
                : "Rupture de stock";
            // Sections masquées quand la donnée manque, jamais de texte factice
            const description = $("[data-alya3d-sheet-description]");
            description.textContent = product.description;
            description.hidden = !product.description;
            fillChips($("[data-alya3d-sheet-skin]"), product.skin_types);
            fillChips($("[data-alya3d-sheet-concerns]"), product.concerns);
            const canBuy = product.in_stock && product.variant_count === 1;
            $("[data-alya3d-sheet-buy]").hidden = !canBuy;
            $("[data-alya3d-sheet-notify]").hidden = product.in_stock;
            $("[data-alya3d-sheet-qty]").value = 1;
            $("[data-alya3d-sheet-qty]").max = product.quantity || 1;
            $("[data-alya3d-sheet-link]").href = product.url;
            open(sheet);
        },
        closeSheet() {
            if (sheet.open) sheet.close();
        },
        // Mini-carte schématique : zones cliquables et point du visiteur
        buildMap({ zones, toMap, viewBox }, onTeleport) {
            const map = $("[data-alya3d-map]");
            // Repliée par défaut sur mobile
            if (window.matchMedia("(max-width: 767.98px)").matches) map.open = false;
            const svg = document.createElementNS(SVG_NS, "svg");
            svg.setAttribute("viewBox", viewBox);
            svg.setAttribute("role", "group");
            svg.setAttribute("aria-label", "Plan du magasin : choisissez un rayon pour vous y rendre");
            const node = (name, attributes) => {
                const element = document.createElementNS(SVG_NS, name);
                for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
                return element;
            };
            const [, , width, height] = viewBox.split(" ").map(Number);
            svg.append(node("rect", { x: 1, y: 1, width: width - 2, height: height - 2, rx: 6, class: "alya-shop3d__map-floor" }));
            for (const zone of zones) {
                const group = node("g", { class: "alya-shop3d__map-zone", role: "button", tabindex: 0, "aria-label": `Aller : ${zone.label}` });
                for (const rect of zone.rects) {
                    group.append(node("rect", { ...rect, rx: 2, fill: zone.accent }));
                }
                const text = node("text", { x: zone.text[0], y: zone.text[1] });
                text.textContent = zone.short;
                const title = node("title", {});
                title.textContent = zone.label;
                group.append(text, title);
                const go = () => onTeleport(zone.code);
                group.addEventListener("click", go);
                group.addEventListener("keydown", (event) => {
                    if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        go();
                    }
                });
                svg.append(group);
            }
            const marker = node("g", { class: "alya-shop3d__map-me", "aria-hidden": "true" });
            marker.append(node("path", { d: "M0 -7 L4.5 4 L0 1.8 L-4.5 4 Z" }));
            svg.append(marker);
            $("[data-alya3d-map-body]").replaceChildren(svg);
            this.setMapPosition = (x, z, yaw) => {
                const [mx, my] = toMap(x, z);
                marker.setAttribute("transform", `translate(${mx.toFixed(1)} ${my.toFixed(1)}) rotate(${(-yaw * 180 / Math.PI).toFixed(0)})`);
            };
        },
        setMapPosition() {},
        // Liste accessible, groupée par rayon
        buildList(catalog) {
            const body = $("[data-alya3d-list-body]");
            const sections = catalog.aisles.map((aisle) => {
                const products = catalog.products.filter((product) => product.aisle === aisle.code);
                const section = document.createElement("section");
                section.className = "alya-shop3d__list-aisle";
                const title = document.createElement("h3");
                title.textContent = `${aisle.code} · ${aisle.name}`;
                section.append(title);
                if (aisle.url) {
                    const link = document.createElement("a");
                    link.href = aisle.url;
                    link.className = "alya-text-link";
                    link.textContent = `Ouvrir ${aisle.name.toLowerCase()}`;
                    section.append(link);
                }
                for (const product of products) {
                    const button = document.createElement("button");
                    button.type = "button";
                    button.className = "alya-shop3d__list-item";
                    const name = document.createElement("span");
                    name.textContent = product.name;
                    const price = document.createElement("small");
                    price.textContent = product.in_stock ? product.price_label : "Rupture";
                    button.append(name, price);
                    button.addEventListener("click", () => {
                        list.close();
                        onSelect(product);
                    });
                    section.append(button);
                }
                return section;
            });
            body.replaceChildren(...sections);
        },
    };
}

// Stations du magasin : borne du guide routine (05), cabine d'analyse IA (06), caisse.
import * as THREE from "../../lib/three/three.module.min.js";
import { COLORS } from "./scene.js";
import { aisleSign, LAYOUT, textTexture } from "./store-builder.js";

const SANS = '"DM Sans", sans-serif';
const SERIF = '"Playfair Display", Georgia, serif';

// Rend un objet cliquable : la sélection ouvre l'URL indiquée
function makeStation(mesh, station) {
    mesh.userData.station = { in_stock: true, ...station };
    return mesh;
}

function basic(texture) {
    return new THREE.MeshBasicMaterial({ map: texture, toneMapped: false });
}

// Texte centré sur plusieurs lignes : [texte, police, couleur, y]
function drawLines(context, width, lines) {
    context.textAlign = "center";
    context.textBaseline = "middle";
    for (const [text, font, color, y] of lines) {
        context.font = font;
        context.fillStyle = color;
        context.fillText(text, width / 2, y);
    }
}

// 05 · Borne du guide routine : pied plum, écran incliné
function buildKiosk(aisle, meta) {
    const group = new THREE.Group();
    const plum = new THREE.MeshStandardMaterial({ color: COLORS.plum, roughness: 0.5 });
    const base = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.06, 0.5), plum);
    base.position.y = 0.03;
    const stand = new THREE.Mesh(new THREE.BoxGeometry(0.16, 1.05, 0.12), plum);
    stand.position.y = 0.58;
    const frame = new THREE.Mesh(new THREE.BoxGeometry(0.74, 0.98, 0.06), new THREE.MeshStandardMaterial({ color: COLORS.mauve, roughness: 0.4 }));
    frame.position.set(0, 1.42, 0);
    frame.rotation.x = -0.18;
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.66, 0.9), basic(textTexture((context, width, height) => {
        const gradient = context.createLinearGradient(0, 0, 0, height);
        gradient.addColorStop(0, "#6b4560");
        gradient.addColorStop(1, "#2e2229");
        context.fillStyle = gradient;
        context.fillRect(0, 0, width, height);
        context.strokeStyle = "rgba(255,255,255,.35)";
        context.lineWidth = 4;
        context.beginPath();
        context.arc(width / 2, 250, 90, 0, Math.PI * 2);
        context.stroke();
        drawLines(context, width, [
            ["05", `500 96px ${SERIF}`, "#ffffff", 250],
            ["Trouvez votre", `500 64px ${SERIF}`, "#ffffff", 470],
            ["routine, gratuit", `500 64px ${SERIF}`, "#ffffff", 550],
            ["Guide routine en 2 minutes", `400 34px ${SANS}`, "#f3d6df", 650],
        ]);
        context.fillStyle = "#f3d6df";
        context.beginPath();
        context.roundRect(width / 2 - 180, 750, 360, 80, 40);
        context.fill();
        drawLines(context, width, [["Touchez l’écran", `600 38px ${SANS}`, "#2e2229", 790]]);
    }, 512, 700)));
    screen.position.set(0, 1.42, 0.032);
    screen.rotation.x = -0.18;
    group.add(base, stand, frame, screen);
    // Surface de sélection : l'écran et le cadre
    makeStation(screen, { name: meta?.name || "Guide routine", price_label: "Trouvez votre routine, gratuit", url: meta?.url || "/guide-routine" });
    makeStation(frame, screen.userData.station);
    group.position.set(-2.2, 0, aisle.z);
    group.rotation.y = Math.PI / 2 - 0.35;
    return { group, hits: [screen, frame] };
}

// 06 · Cabine d'analyse IA : parois en verre dépoli, rideau mauve, enseigne lumineuse
function buildCabin(aisle, meta, service) {
    const group = new THREE.Group();
    const frameMaterial = new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.5 });
    const frosted = new THREE.MeshStandardMaterial({
        color: 0xf7f1f4, roughness: 1, transparent: true, opacity: 0.62, emissive: 0xffffff, emissiveIntensity: 0.12,
    });
    const width = 1.5;
    const depth = 1.5;
    const height = 2.3;
    // Parois latérales et fond (le fond est contre le mur)
    for (const z of [-depth / 2, depth / 2]) {
        const wall = new THREE.Mesh(new THREE.BoxGeometry(width, height, 0.03), frosted);
        wall.position.set(0, height / 2, z);
        group.add(wall);
    }
    const roof = new THREE.Mesh(new THREE.BoxGeometry(width + 0.06, 0.08, depth + 0.06), frameMaterial);
    roof.position.y = height + 0.04;
    group.add(roof);
    for (const z of [-depth / 2, depth / 2]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.06, height, 0.06), frameMaterial);
        post.position.set(-width / 2, height / 2, z);
        group.add(post);
    }
    // Rideau ondulé côté allée (x local = -width/2)
    const curtainGeometry = new THREE.PlaneGeometry(depth - 0.08, height - 0.25, 36, 1);
    const positions = curtainGeometry.attributes.position;
    for (let i = 0; i < positions.count; i++) {
        positions.setZ(i, Math.sin(positions.getX(i) * 26) * 0.035);
    }
    curtainGeometry.computeVertexNormals();
    const curtain = new THREE.Mesh(curtainGeometry, new THREE.MeshStandardMaterial({ color: COLORS.mauve, roughness: 0.85, side: THREE.DoubleSide }));
    curtain.rotation.y = -Math.PI / 2;
    curtain.position.set(-width / 2 - 0.02, (height - 0.25) / 2 + 0.12, 0);
    group.add(curtain);
    // Tringle
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, depth), new THREE.MeshStandardMaterial({ color: COLORS.metal, metalness: 0.6, roughness: 0.3 }));
    rod.rotation.x = Math.PI / 2;
    rod.position.set(-width / 2 - 0.02, height - 0.08, 0);
    group.add(rod);

    // Enseigne lumineuse au-dessus de l'entrée
    const price = service?.price_label || "50 DH";
    const lightbox = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.42), basic(textTexture((context, w, h) => {
        context.fillStyle = "#7f6a98";
        context.fillRect(0, 0, w, h);
        context.fillStyle = "rgba(255,255,255,.14)";
        context.fillRect(0, 0, w, h / 2);
        drawLines(context, w, [
            ["Analyse de peau IA", `500 82px ${SERIF}`, "#ffffff", 96],
            [`06 · ${price}`, `600 52px ${SANS}`, "#f3d6df", 196],
        ]);
    }, 1024, 290)));
    lightbox.rotation.y = -Math.PI / 2;
    lightbox.position.set(-width / 2 - 0.05, height + 0.3, 0);
    group.add(lightbox);
    // Halo de l'enseigne
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.6), new THREE.MeshBasicMaterial({
        color: 0xd8c8ee, transparent: true, opacity: 0.35, depthWrite: false, toneMapped: false,
    }));
    glow.rotation.y = -Math.PI / 2;
    glow.position.set(-width / 2 - 0.03, height + 0.3, 0);
    group.add(glow);

    // Panneau d'information sur pied, devant la cabine
    const info = new THREE.Mesh(new THREE.PlaneGeometry(0.56, 0.78), basic(textTexture((context, w, h) => {
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, w, h);
        context.fillStyle = "#7f6a98";
        context.fillRect(0, 0, w, 16);
        drawLines(context, w, [
            ["Analyse de peau IA", `500 46px ${SERIF}`, "#2e2229", 90],
            [price, `600 64px ${SANS}`, "#6b4560", 180],
            ["Une photo, un bilan", `400 32px ${SANS}`, "#4a3a42", 270],
            ["et une routine adaptée.", `400 32px ${SANS}`, "#4a3a42", 315],
            ["Accès valable 7 jours.", `400 32px ${SANS}`, "#4a3a42", 360],
            ["Analyse cosmétique,", `600 32px ${SANS}`, "#6b4560", 470],
            ["pas un diagnostic médical.", `600 32px ${SANS}`, "#6b4560", 512],
            ["Touchez pour commencer", `600 30px ${SANS}`, "#7f6a98", 620],
        ]);
    }, 512, 700)));
    const easel = new THREE.Mesh(new THREE.BoxGeometry(0.03, 1.0, 0.03), frameMaterial);
    // Côté entrée de la cabine, tourné vers les visiteurs qui arrivent
    easel.position.set(-width / 2 - 0.3, 0.5, depth / 2 + 0.35);
    info.position.set(-width / 2 - 0.32, 1.2, depth / 2 + 0.36);
    info.rotation.y = -Math.PI / 2 + 0.55;
    group.add(easel, info);

    const station = {
        name: "Analyse de peau IA",
        price_label: `${price} · analyse cosmétique, pas un diagnostic médical`,
        url: meta?.url || "/guide-routine-premium",
    };
    for (const mesh of [curtain, lightbox, info]) makeStation(mesh, station);
    group.position.set(LAYOUT.width / 2 - width / 2 - 0.05, 0, aisle.z);
    return { group, hits: [curtain, lightbox, info] };
}

// Écran de la caisse : redessiné à chaque mise à jour du panier
function cartScreen() {
    const canvas = document.createElement("canvas");
    canvas.width = 768;
    canvas.height = 400;
    const context = canvas.getContext("2d");
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const draw = (cart) => {
        context.fillStyle = "#2e2229";
        context.fillRect(0, 0, canvas.width, canvas.height);
        const quantity = cart?.quantity ?? 0;
        drawLines(context, canvas.width, [
            ["Votre panier", `500 54px ${SERIF}`, "#f3d6df", 70],
            [`${quantity} article${quantity > 1 ? "s" : ""}`, `500 60px ${SANS}`, "#ffffff", 170],
            [cart?.amount_label || "0,00 DH", `700 92px ${SANS}`, "#ffffff", 280],
            [quantity ? "Prêt pour la caisse" : "Votre panier est vide", `400 34px ${SANS}`, "#c9b5c2", 362],
        ]);
        texture.needsUpdate = true;
    };
    draw(null);
    return { texture, draw };
}

// Caisse au fond : comptoir, écran du panier, bouton « Passer à la caisse », panneaux de service
function buildCheckout() {
    const group = new THREE.Group();
    const z = LAYOUT.checkoutZ;
    const white = new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.4 });
    const mauve = new THREE.MeshStandardMaterial({ color: COLORS.mauve, roughness: 0.6 });
    const counter = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.95, 0.7), mauve);
    counter.position.set(0, 0.475, z);
    const top = new THREE.Mesh(new THREE.BoxGeometry(3.3, 0.05, 0.8), white);
    top.position.set(0, 0.975, z);
    group.add(counter, top);
    // Bande décorative claire sur la façade du comptoir
    const band = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.08), new THREE.MeshBasicMaterial({ color: 0xf3d6df, toneMapped: false }));
    band.position.set(0, 0.8, z + 0.352);
    group.add(band);

    // Écran tourné vers le visiteur
    const screenState = cartScreen();
    const monitor = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.5, 0.04), new THREE.MeshStandardMaterial({ color: COLORS.plum, roughness: 0.4 }));
    monitor.position.set(0, 1.42, z + 0.05);
    monitor.rotation.x = -0.12;
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.42), basic(screenState.texture));
    screen.position.set(0, 1.42, z + 0.072);
    screen.rotation.x = -0.12;
    const neck = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.4, 0.06), white);
    neck.position.set(0, 1.18, z + 0.02);
    group.add(monitor, screen, neck);

    // Bouton « Passer à la caisse »
    const button = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.22), basic(textTexture((context, w, h) => {
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, w, h);
        context.fillStyle = "#6b4560";
        context.beginPath();
        context.roundRect(8, 8, w - 16, h - 16, (h - 16) / 2);
        context.fill();
        drawLines(context, w, [["Passer à la caisse  →", `600 72px ${SANS}`, "#ffffff", h / 2 + 2]]);
    }, 1024, 250)));
    button.position.set(0, 1.08, z + 0.42);
    button.rotation.x = -0.9;
    group.add(button);

    // Chevalets posés sur le comptoir
    const tent = (lines, x) => {
        const card = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.24), basic(textTexture((context, w, h) => {
            context.fillStyle = "#fbf4f2";
            context.fillRect(0, 0, w, h);
            context.strokeStyle = "#a5687a";
            context.lineWidth = 8;
            context.strokeRect(4, 4, w - 8, h - 8);
            drawLines(context, w, lines);
        }, 512, 246)));
        card.position.set(x, 1.12, z + 0.2);
        card.rotation.x = -0.25;
        group.add(card);
    };
    tent([["Livraison", `500 58px ${SERIF}`, "#2e2229", 90], ["El Jadida", `600 50px ${SANS}`, "#6b4560", 165]], -1.1);
    tent([["Paiement", `500 58px ${SERIF}`, "#2e2229", 90], ["sécurisé", `600 50px ${SANS}`, "#6b4560", 165]], 1.1);

    // Enseigne « Caisse » au mur du fond
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 0.5), basic(textTexture((context, w, h) => {
        context.fillStyle = "#2e2229";
        context.fillRect(0, 0, w, h);
        drawLines(context, w, [["Caisse", `500 130px ${SERIF}`, "#ffffff", h / 2 + 6]]);
    })));
    sign.position.set(0, 2.45, LAYOUT.backZ + 0.02);
    group.add(sign);

    const station = { name: "Passer à la caisse", price_label: "Voir mon panier", url: "/shop/cart" };
    for (const mesh of [button, screen, counter]) makeStation(mesh, station);
    return { group, hits: [button, screen, counter], setCart: screenState.draw };
}

// Ajoute les trois stations à la scène ; renvoie les objets cliquables et le rafraîchissement du panier
export function buildStations(scene, catalog, interactive) {
    const metaOf = (code) => catalog.aisles.find((item) => item.code === code);
    const kiosk = buildKiosk(LAYOUT.aisles["05"], metaOf("05"));
    const cabin = buildCabin(LAYOUT.aisles["06"], metaOf("06"), catalog.services?.analysis);
    const checkout = buildCheckout();
    scene.add(kiosk.group, cabin.group, checkout.group);
    // Panneaux suspendus 05 et 06, côte à côte au-dessus de l'allée
    for (const [code, x] of [["05", -1.25], ["06", 1.25]]) {
        const aisle = LAYOUT.aisles[code];
        const sign = aisleSign(code, metaOf(code)?.name || code, aisle.accent, aisle.code);
        sign.scale.setScalar(0.95);
        sign.position.set(x, 2.75, aisle.z + 1.7);
        scene.add(sign);
    }
    interactive.push(...kiosk.hits, ...cabin.hits, ...checkout.hits);
    return { setCart: checkout.setCart };
}

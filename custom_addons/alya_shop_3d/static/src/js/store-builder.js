// Génération du magasin par code : façade, allée, rayons, panneaux, plantes, caddie.
import * as THREE from "../../lib/three/three.module.min.js";
import { COLORS } from "./scene.js";
import { buildAtlas, buildShelfUnits, createProductInstances, shelfSlots } from "./shelves.js";

const WIDTH = 6.4;
const FRONT_Z = 3.5;
const BACK_Z = -30.5;
const HEIGHT = 3.3;
const UNIT_LENGTH = 4;
const SHELF_X = WIDTH / 2 - 0.45;
export const EYE_HEIGHT = 1.6;
// Couleurs d'accent des panneaux, dans la palette Alya
const ACCENTS = { mauve: "#6b4560", rose: "#a5687a", violet: "#7f6a98", plum: "#2e2229" };
// Chargement progressif : distance d'approche et nombre de rayons gardés en mémoire
const LOAD_DISTANCE = 9;
const MAX_LOADED = 3;

// Plan : entrée, allée centrale, rayons de chaque côté, caisse au fond
export const LAYOUT = {
    start: { x: 0, z: 6, yaw: 0 },
    bounds: { minX: -2.1, maxX: 2.1, minZ: -27.2, maxZ: 7 },
    stationZ: -19.2,
    checkoutZ: -28.6,
    // Porte de la façade et stations 05/06 : on ne traverse ni piliers ni cabine
    clamp(position) {
        const { minX, maxX, minZ, maxZ } = LAYOUT.bounds;
        position.z = Math.min(maxZ, Math.max(minZ, position.z));
        let left = minX;
        let right = maxX;
        if (Math.abs(position.z - FRONT_Z) < 0.35) {
            left = -1.2;
            right = 1.2;
        } else if (Math.abs(position.z - LAYOUT.stationZ) < 1.2) {
            left = -1.3;
            right = 1.0;
        }
        position.x = Math.min(right, Math.max(left, position.x));
        return position;
    },
    // Rayons produits : une section par rayon, étagères des deux côtés de l'allée
    aisles: {
        "01": { z: 0, accent: ACCENTS.mauve, code: ACCENTS.plum, teleport: { x: 0, z: 3, yaw: 0 } },
        "02": { z: -4.8, accent: ACCENTS.rose, code: ACCENTS.plum, teleport: { x: 0, z: -2, yaw: 0 } },
        "03": { z: -9.6, accent: ACCENTS.violet, code: ACCENTS.plum, teleport: { x: 0, z: -6.8, yaw: 0 } },
        "04": { z: -14.4, accent: ACCENTS.plum, code: ACCENTS.mauve, teleport: { x: 0, z: -11.6, yaw: 0 } },
        "05": { z: -19.2, station: true, accent: ACCENTS.rose, code: ACCENTS.plum, teleport: { x: 0, z: -16.9, yaw: 0.62 } },
        "06": { z: -19.2, station: true, accent: ACCENTS.violet, code: ACCENTS.plum, teleport: { x: 0, z: -16.9, yaw: -0.62 } },
        "07": { z: -24, accent: ACCENTS.mauve, code: ACCENTS.plum, teleport: { x: 0, z: -21.4, yaw: 0 } },
        caisse: { z: -28.6, station: true, teleport: { x: 0, z: -25.4, yaw: 0 } },
    },
    // Rayon le plus proche d'une position (mini-carte, compteur FPS)
    nearest(z) {
        if (z > FRONT_Z - 0.2) return "entree";
        // Le visiteur regarde le rayon qui est devant lui
        const ahead = z - 2.2;
        let best = null;
        for (const [code, aisle] of Object.entries(LAYOUT.aisles)) {
            if (code === "06") continue;
            if (!best || Math.abs(aisle.z - ahead) < Math.abs(LAYOUT.aisles[best].z - ahead)) best = code;
        }
        return best;
    },
    width: WIDTH,
    frontZ: FRONT_Z,
    backZ: BACK_Z,
};

function loadImage(url) {
    return new Promise((resolve, reject) => {
        const image = new Image();
        image.onload = () => resolve(image);
        image.onerror = reject;
        image.src = url;
    });
}

// Texture de texte dessinée en canvas (panneaux, enseigne)
export function textTexture(draw, width = 1024, height = 256) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    draw(canvas.getContext("2d"), width, height);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 4;
    return texture;
}

export function aisleSign(code, name, accent = ACCENTS.mauve, codeColor = ACCENTS.plum) {
    const texture = textTexture((context, width, height) => {
        context.fillStyle = accent;
        context.fillRect(0, 0, width, height);
        context.fillStyle = codeColor;
        context.fillRect(0, 0, 230, height);
        // Liseré plum à la place de la tranche du panneau
        context.strokeStyle = "#2e2229";
        context.lineWidth = 12;
        context.strokeRect(6, 6, width - 12, height - 12);
        context.fillStyle = "#ffffff";
        context.textBaseline = "middle";
        context.font = '500 120px "Playfair Display", Georgia, serif';
        context.fillText(code, 40, height / 2 + 6);
        // Les noms longs sont réduits pour tenir sur le panneau
        let size = 92;
        do {
            context.font = `500 ${size}px "Playfair Display", Georgia, serif`;
            size -= 4;
        } while (context.measureText(name).width > width - 300 && size > 40);
        context.fillText(name, 270, height / 2 + 4);
    });
    // Recto et verso dans une seule géométrie : un draw call, texte lisible des deux côtés
    const front = new THREE.PlaneGeometry(2.4, 0.6).translate(0, 0, 0.011).toNonIndexed();
    const back = new THREE.PlaneGeometry(2.4, 0.6).translate(0, 0, 0.011).rotateY(Math.PI).toNonIndexed();
    const geometry = new THREE.BufferGeometry();
    for (const name of ["position", "normal", "uv"]) {
        const a = front.attributes[name];
        const b = back.attributes[name];
        const merged = new Float32Array(a.array.length + b.array.length);
        merged.set(a.array);
        merged.set(b.array, a.array.length);
        geometry.setAttribute(name, new THREE.BufferAttribute(merged, a.itemSize));
    }
    const sign = new THREE.Group();
    sign.add(new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ map: texture, toneMapped: false })));
    // Deux câbles de suspension en un seul draw call
    const cables = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(-1, 0.32, 0), new THREE.Vector3(-1, 0.76, 0),
        new THREE.Vector3(1, 0.32, 0), new THREE.Vector3(1, 0.76, 0),
    ]);
    sign.add(new THREE.LineSegments(cables, new THREE.LineBasicMaterial({ color: 0x9a9196 })));
    return sign;
}

async function entranceSign() {
    let logo = null;
    try {
        logo = await loadImage("/stock_notify_website/static/img/alyaskin-logo.svg");
    } catch {
        // Sans logo, le nom suffit.
    }
    const texture = textTexture((context, width, height) => {
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, width, height);
        if (logo) {
            const logoHeight = height * 0.78;
            const logoWidth = logoHeight * (logo.width / logo.height || 3.4);
            context.drawImage(logo, (width - logoWidth) / 2, (height - logoHeight) / 2, logoWidth, logoHeight);
        } else {
            context.fillStyle = "#2e2229";
            context.font = '600 130px "Playfair Display", Georgia, serif';
            context.textAlign = "center";
            context.textBaseline = "middle";
            context.fillText("ALYA SKIN", width / 2, height / 2);
        }
    });
    return new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.8), new THREE.MeshBasicMaterial({ map: texture, toneMapped: false }));
}

function floorTexture() {
    const texture = textTexture((context, width, height) => {
        context.fillStyle = "#f6efec";
        context.fillRect(0, 0, width, height);
        context.strokeStyle = "rgba(107, 69, 96, 0.08)";
        context.lineWidth = 3;
        context.strokeRect(1.5, 1.5, width - 3, height - 3);
    }, 256, 256);
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(WIDTH / 1.2, (7 - BACK_Z) / 1.2);
    return texture;
}

// Plantes décoratives : pots et feuillages instanciés (2 draw calls pour toutes)
function plants(positions) {
    const leafShape = [[0, 0.75, 0, 0.3], [0.14, 0.95, 0.06, 0.22], [-0.12, 1.0, -0.05, 0.2], [0.02, 1.18, 0, 0.16]];
    const pots = new THREE.InstancedMesh(
        new THREE.CylinderGeometry(0.22, 0.17, 0.42, 16),
        new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.7 }),
        positions.length,
    );
    const leaves = new THREE.InstancedMesh(
        new THREE.IcosahedronGeometry(1, 0),
        new THREE.MeshStandardMaterial({ color: COLORS.leaf, roughness: 0.8, flatShading: true }),
        positions.length * leafShape.length,
    );
    const matrix = new THREE.Matrix4();
    positions.forEach(([x, z], index) => {
        pots.setMatrixAt(index, matrix.makeTranslation(x, 0.21, z));
        leafShape.forEach(([dx, y, dz, r], leaf) => {
            matrix.makeScale(r, r, r).setPosition(x + dx, y, z + dz);
            leaves.setMatrixAt(index * leafShape.length + leaf, matrix);
        });
    });
    const group = new THREE.Group();
    group.add(pots, leaves);
    return group;
}

// Caddie attaché à la caméra, visible en bas de l'écran
export function buildTrolley(camera) {
    const trolley = new THREE.Group();
    const metal = new THREE.MeshStandardMaterial({ color: 0xe4e1e3, metalness: 0.7, roughness: 0.25 });
    const handleMaterial = new THREE.MeshStandardMaterial({ color: COLORS.mauve, roughness: 0.4 });
    // Toutes les barres du panier partagent un cube unité (un seul draw call)
    const bars = [];
    const bar = (width, height, depth, x, y, z) => bars.push([width, height, depth, x, y, z]);
    const basketWidth = 0.62;
    const basketDepth = 0.5;
    // Cadre du panier
    for (const y of [0, 0.22]) {
        bar(basketWidth, 0.012, 0.012, 0, y, 0);
        bar(basketWidth, 0.012, 0.012, 0, y, -basketDepth);
        bar(0.012, 0.012, basketDepth, -basketWidth / 2, y, -basketDepth / 2);
        bar(0.012, 0.012, basketDepth, basketWidth / 2, y, -basketDepth / 2);
    }
    // Grille latérale et fond
    for (let i = 1; i < 6; i++) {
        const x = -basketWidth / 2 + (basketWidth / 6) * i;
        bar(0.008, 0.22, 0.008, x, 0.11, 0);
        bar(0.008, 0.008, basketDepth, x, 0, -basketDepth / 2);
    }
    for (const x of [-basketWidth / 2, basketWidth / 2]) {
        bar(0.008, 0.22, 0.008, x, 0.11, 0);
        bar(0.008, 0.22, 0.008, x, 0.11, -basketDepth);
    }
    const frame = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), metal, bars.length + 2);
    const barMatrix = new THREE.Matrix4();
    // Supports de la poignée
    bars.push([0.012, 0.012, 0.14, -basketWidth / 2, 0.28, 0.06], [0.012, 0.012, 0.14, basketWidth / 2, 0.28, 0.06]);
    bars.forEach(([width, height, depth, x, y, z], index) => {
        frame.setMatrixAt(index, barMatrix.makeScale(width, height, depth).setPosition(x, y, z));
    });
    trolley.add(frame);
    // Poignée mauve
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, basketWidth + 0.06, 12), handleMaterial);
    handle.rotation.z = Math.PI / 2;
    handle.position.set(0, 0.3, 0.12);
    trolley.add(handle);
    // Articles posés dans le caddie (un par article du panier, 8 maximum)
    const itemColors = [COLORS.rose, COLORS.mauve, COLORS.violet, 0xf0e2e7].map((color) => new THREE.Color(color));
    const items = new THREE.InstancedMesh(
        new THREE.BoxGeometry(0.1, 0.15, 0.06),
        new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.5 }),
        8,
    );
    const itemMatrix = new THREE.Matrix4();
    for (let i = 0; i < 8; i++) {
        itemMatrix.makeRotationY((i % 3 - 1) * 0.25).setPosition(-0.2 + (i % 4) * 0.13, 0.08, -0.15 - Math.floor(i / 4) * 0.18);
        items.setMatrixAt(i, itemMatrix);
        items.setColorAt(i, itemColors[i % itemColors.length]);
    }
    items.count = 0;
    // Créé vide : sa sphère englobante resterait vide et le masquerait pour toujours
    items.frustumCulled = false;
    trolley.add(items);
    trolley.position.set(0, -0.68, -0.9);
    trolley.rotation.x = 0.3;
    trolley.scale.setScalar(0.72);
    camera.add(trolley);
    return {
        group: trolley,
        setCount(count) {
            items.count = Math.min(8, Math.max(0, count));
        },
    };
}

// Emplacements rangés par produit : chaque côté reçoit la moitié du rayon,
// un produit garde ses façades sur une même tablette.
function aisleSlots(units, products) {
    const sides = units.map((unit) => {
        const slots = shelfSlots([unit]);
        const perRow = slots.length / 4;
        return { rows: [0, 1, 2, 3].map((row) => slots.slice(row * perRow, (row + 1) * perRow)), perRow };
    });
    const half = Math.ceil(products.length / 2);
    const groups = [products.slice(0, half), products.slice(half)];
    // Produits par tablette : 2 à 4 tablettes utilisées selon le nombre de produits
    const perLevel = groups.map((group) => Math.max(1, Math.ceil(group.length / Math.min(4, Math.max(2, Math.ceil(group.length / 3))))));
    const facings = Math.max(1, Math.min(4, ...perLevel.map((count, side) => Math.floor(sides[side].perRow / count))));
    const ordered = [];
    groups.forEach((group, side) => {
        const { rows, perRow } = sides[side];
        const count = perLevel[side];
        group.forEach((_, index) => {
            const level = Math.floor(index / count);
            const inRow = Math.min(count, group.length - level * count);
            // Rangée centrée sur la tablette
            const first = Math.floor((perRow - inRow * facings) / 2) + (index % count) * facings;
            for (let facing = 0; facing < facings; facing++) ordered.push(rows[level][first + facing]);
        });
    });
    return ordered;
}

// Petit panneau posé sur les étagères (rayon vide ou en rupture)
function shelfNotice(title, text) {
    const texture = textTexture((context, width, height) => {
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, width, height);
        context.strokeStyle = "#6b4560";
        context.lineWidth = 10;
        context.strokeRect(5, 5, width - 10, height - 10);
        context.fillStyle = "#2e2229";
        context.textAlign = "center";
        context.textBaseline = "middle";
        context.font = '500 58px "Playfair Display", Georgia, serif';
        context.fillText(title, width / 2, height / 2 - 40);
        context.font = '400 38px "DM Sans", sans-serif';
        context.fillText(text, width / 2, height / 2 + 42);
    }, 1024, 300);
    return new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.5), new THREE.MeshBasicMaterial({ map: texture, toneMapped: false }));
}

// Marquage au sol : bande centrale et flèches discrètes vers la caisse
function floorMarks() {
    const group = new THREE.Group();
    const runner = new THREE.Mesh(
        new THREE.PlaneGeometry(1.1, FRONT_Z - LAYOUT.bounds.minZ - 0.4),
        new THREE.MeshStandardMaterial({ color: 0xf1e1e2, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -1 }),
    );
    runner.rotation.x = -Math.PI / 2;
    runner.position.set(0, 0.002, (FRONT_Z + LAYOUT.bounds.minZ) / 2);
    group.add(runner);
    // Chevron dessiné dans le plan XY, pointe vers -y (devient -z une fois couché)
    const arrow = new THREE.Shape();
    arrow.moveTo(-0.16, 0.05);
    arrow.lineTo(0, -0.09);
    arrow.lineTo(0.16, 0.05);
    arrow.lineTo(0.16, 0);
    arrow.lineTo(0, -0.14);
    arrow.lineTo(-0.16, 0);
    arrow.closePath();
    const zs = [];
    for (let z = 1.8; z > LAYOUT.bounds.minZ + 1; z -= 2.4) zs.push(z);
    const arrows = new THREE.InstancedMesh(
        new THREE.ShapeGeometry(arrow),
        new THREE.MeshBasicMaterial({ color: COLORS.rose, transparent: true, opacity: 0.55, depthWrite: false, side: THREE.DoubleSide }),
        zs.length,
    );
    const matrix = new THREE.Matrix4();
    zs.forEach((z, index) => {
        matrix.makeRotationX(Math.PI / 2).setPosition(0, 0.004, z);
        arrows.setMatrixAt(index, matrix);
    });
    group.add(arrows);
    return group;
}

// Plafond : dalles et spots ronds (un draw call par type)
function ceilingLights() {
    const group = new THREE.Group();
    const length = FRONT_Z - BACK_Z;
    const panelCount = Math.floor(length / 2.4);
    const panels = new THREE.InstancedMesh(
        new THREE.PlaneGeometry(1.2, 0.5),
        new THREE.MeshBasicMaterial({ color: 0xfffbf8, toneMapped: false }),
        panelCount,
    );
    const matrix = new THREE.Matrix4();
    for (let i = 0; i < panelCount; i++) {
        matrix.makeRotationX(Math.PI / 2).setPosition(0, HEIGHT - 0.01, FRONT_Z - 1.5 - i * 2.4);
        panels.setMatrixAt(i, matrix);
    }
    const spotZ = [];
    for (let z = FRONT_Z - 0.9; z > BACK_Z + 0.5; z -= 1.2) spotZ.push(z);
    const spots = new THREE.InstancedMesh(
        new THREE.CircleGeometry(0.07, 20),
        new THREE.MeshBasicMaterial({ color: 0xfff4e6, toneMapped: false }),
        spotZ.length * 2,
    );
    const halos = new THREE.InstancedMesh(
        new THREE.CircleGeometry(0.2, 24),
        new THREE.MeshBasicMaterial({ color: 0xffefe4, transparent: true, opacity: 0.35, depthWrite: false, toneMapped: false }),
        spotZ.length * 2,
    );
    spotZ.forEach((z, index) => {
        [-1.75, 1.75].forEach((x, side) => {
            matrix.makeRotationX(Math.PI / 2).setPosition(x, HEIGHT - 0.012, z);
            spots.setMatrixAt(index * 2 + side, matrix);
            matrix.makeRotationX(Math.PI / 2).setPosition(x, HEIGHT - 0.014, z);
            halos.setMatrixAt(index * 2 + side, matrix);
        });
    });
    group.add(panels, halos, spots);
    return group;
}

export async function buildStore(scene, catalog, onProgress = () => {}) {
    await document.fonts.load('500 92px "Playfair Display"').catch(() => {});
    const interactive = [];

    // Sol, murs, plafond
    const floor = new THREE.Mesh(
        new THREE.PlaneGeometry(WIDTH + 8, 7 - BACK_Z + 4),
        new THREE.MeshStandardMaterial({ map: floorTexture(), roughness: 0.85 }),
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.set(0, 0, (7 + BACK_Z) / 2);
    scene.add(floor);
    scene.add(floorMarks());

    // Murs clairs : léger émissif pour éviter un rendu terne
    const wallMaterial = new THREE.MeshStandardMaterial({
        color: COLORS.wall, roughness: 0.9, emissive: COLORS.wall, emissiveIntensity: 0.25,
    });
    const insideLength = FRONT_Z - BACK_Z;
    for (const side of [-1, 1]) {
        const wall = new THREE.Mesh(new THREE.PlaneGeometry(insideLength, HEIGHT), wallMaterial);
        wall.rotation.y = -side * Math.PI / 2;
        wall.position.set(side * WIDTH / 2, HEIGHT / 2, (FRONT_Z + BACK_Z) / 2);
        scene.add(wall);
    }
    const back = new THREE.Mesh(new THREE.PlaneGeometry(WIDTH, HEIGHT), wallMaterial);
    back.position.set(0, HEIGHT / 2, BACK_Z);
    scene.add(back);
    const ceiling = new THREE.Mesh(
        new THREE.PlaneGeometry(WIDTH, insideLength),
        new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 1, emissive: 0xffffff, emissiveIntensity: 0.45 }),
    );
    ceiling.rotation.x = Math.PI / 2;
    ceiling.position.set(0, HEIGHT, (FRONT_Z + BACK_Z) / 2);
    scene.add(ceiling);
    scene.add(ceilingLights());

    // Façade avec entrée et enseigne
    const facadeMaterial = new THREE.MeshStandardMaterial({ color: COLORS.surface, roughness: 0.8 });
    for (const side of [-1, 1]) {
        const pillar = new THREE.Mesh(new THREE.BoxGeometry(1.7, HEIGHT, 0.2), facadeMaterial);
        pillar.position.set(side * (WIDTH / 2 - 0.85), HEIGHT / 2, FRONT_Z);
        scene.add(pillar);
    }
    const lintel = new THREE.Mesh(new THREE.BoxGeometry(WIDTH, 0.9, 0.2), facadeMaterial);
    lintel.position.set(0, HEIGHT - 0.45, FRONT_Z);
    scene.add(lintel);
    const sign = await entranceSign();
    sign.position.set(0, HEIGHT - 0.45, FRONT_Z + 0.11);
    scene.add(sign);
    onProgress(0.1);

    // Plantes à l'entrée, entre les rayons et près de la caisse
    const gaps = [-2.4, -7.2, -12, -16.8, -21.6];
    scene.add(plants([
        [-2.6, FRONT_Z + 0.6], [2.6, FRONT_Z + 0.6], [-2.6, FRONT_Z - 0.8], [2.6, FRONT_Z - 0.8],
        ...gaps.map((z, index) => [(index % 2 ? 1 : -1) * SHELF_X, z]),
        [-2.7, LAYOUT.checkoutZ + 0.6], [2.7, LAYOUT.checkoutZ + 0.6],
    ]));

    // Rayons produits : toutes les étagères en une fois (4 draw calls), produits chargés à l'approche
    const productAisles = Object.entries(LAYOUT.aisles).filter(([, aisle]) => !aisle.station);
    const allUnits = [];
    const sections = productAisles.map(([code, aisle]) => {
        const meta = catalog.aisles.find((item) => item.code === code);
        const units = [
            { x: -SHELF_X, z: aisle.z, length: UNIT_LENGTH, side: 1 },
            { x: SHELF_X, z: aisle.z, length: UNIT_LENGTH, side: -1 },
        ];
        allUnits.push(...units);
        const hanging = aisleSign(code, meta?.name || code, aisle.accent, aisle.code);
        hanging.position.set(0, 2.75, aisle.z + UNIT_LENGTH / 2 - 0.3);
        scene.add(hanging);
        const products = catalog.products.filter((product) => product.aisle === code);
        // Rayon vide ou entièrement en rupture : message propre sur les étagères
        let notice = null;
        if (!products.length) {
            notice = shelfNotice("Rayon en cours de réassort", "Retrouvez bientôt nos produits ici.");
        } else if (products.every((product) => !product.in_stock)) {
            notice = shelfNotice("Rayon momentanément en rupture", "Touchez un produit pour être prévenu(e).");
        }
        if (notice) {
            notice.position.set(-SHELF_X + 0.24, 2.1, aisle.z);
            notice.rotation.y = Math.PI / 2;
            scene.add(notice);
        }
        return { code, aisle, units, products, mesh: null, loading: null };
    });
    scene.add(buildShelfUnits(allUnits));

    const disposeSection = (section) => {
        const mesh = section.mesh;
        if (!mesh) return;
        scene.remove(mesh);
        interactive.splice(interactive.indexOf(mesh), 1);
        mesh.geometry.dispose();
        for (const material of new Set(mesh.material)) {
            material.map?.dispose();
            material.dispose();
        }
        mesh.dispose();
        section.mesh = null;
    };

    const loadSection = (section, onRatio) => {
        if (section.mesh || section.loading || !section.products.length) return section.loading;
        section.loading = (async () => {
            const atlas = await buildAtlas(section.products, onRatio);
            const instances = createProductInstances(section.products, aisleSlots(section.units, section.products), atlas);
            instances.userData.kind = "products";
            instances.userData.aisle = section.code;
            section.mesh = instances;
            scene.add(instances);
            interactive.push(instances);
        })().catch((error) => {
            console.warn(`Visite 3D : rayon ${section.code} non chargé`, error);
        }).finally(() => {
            section.loading = null;
        });
        return section.loading;
    };

    // Mémoire : au-delà de MAX_LOADED rayons (ou si le tas JS approche sa limite), libère le plus lointain
    const memoryHigh = () => {
        const memory = performance.memory;
        return Boolean(memory && memory.usedJSHeapSize > memory.jsHeapSizeLimit * 0.7);
    };
    const update = (position) => {
        for (const section of sections) {
            if (Math.abs(section.aisle.z - position.z) < LOAD_DISTANCE) loadSection(section);
        }
        const loaded = sections.filter((section) => section.mesh)
            .sort((a, b) => Math.abs(b.aisle.z - position.z) - Math.abs(a.aisle.z - position.z));
        if (loaded.length && (loaded.length > MAX_LOADED || memoryHigh())
            && Math.abs(loaded[0].aisle.z - position.z) > LOAD_DISTANCE + 2) {
            disposeSection(loaded[0]);
        }
    };

    // Premier rayon chargé pendant l'écran d'accueil
    await loadSection(sections[0], (ratio) => onProgress(0.1 + ratio * 0.8));
    onProgress(1);

    return {
        interactive,
        sections,
        update,
        productCount: catalog.products.length,
        loadedAisles: () => sections.filter((section) => section.mesh).map((section) => section.code),
    };
}

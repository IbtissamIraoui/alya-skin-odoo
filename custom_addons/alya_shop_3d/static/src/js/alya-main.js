// Point d'entrée de la visite 3D : détection, chargement, boucle, sélection et panier.
import * as THREE from "../../lib/three/three.module.min.js";
import { addToCart, fetchCart, fetchCatalog, requestStockAlert } from "./api.js";
import { createControls } from "./controls.js";
import { createScene } from "./scene.js";
import { PRODUCT_SIZE } from "./shelves.js";
import { buildStations } from "./stations.js";
import { buildStore, buildTrolley, EYE_HEIGHT, LAYOUT } from "./store-builder.js";
import { createUI } from "./ui.js";

const root = document.querySelector(".alya-shop3d");
const NOTIFY_MESSAGES = {
    success: "C’est noté : vous serez prévenu(e) par e-mail.",
    throttled: "Trop de demandes rapprochées. Réessayez dans quelques minutes.",
    invalid: "Adresse e-mail invalide.",
    available: "Ce produit est de nouveau disponible.",
};

function fallback(reason) {
    window.location.replace(`/shop?alya3d=${reason}`);
}

// Appareil sans WebGL ou trop modeste : boutique classique (sauf « Réessayer »)
function checkDevice() {
    const probe = document.createElement("canvas");
    const gl = probe.getContext("webgl2") || probe.getContext("webgl");
    if (!gl) return "webgl";
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    if (root.dataset.force) return null;
    const memory = navigator.deviceMemory;
    const cores = navigator.hardwareConcurrency;
    if ((memory && memory <= 2) || (cores && cores <= 2) || navigator.connection?.saveData) {
        return "appareil";
    }
    return null;
}

// Plan schématique (vue de dessus, entrée en bas) : zones des rayons et de la caisse
function mapPlan(catalog) {
    const toMap = (x, z) => [50 + x * 13, 236 - (LAYOUT.frontZ + 1 - z) * 6.3];
    const box = (x, z, halfX, halfZ) => {
        const [left, near] = toMap(x - halfX, z + halfZ);
        const [right, far] = toMap(x + halfX, z - halfZ);
        return { x: left, y: Math.min(near, far), width: right - left, height: Math.abs(near - far) };
    };
    const nameOf = (code) => catalog.aisles.find((item) => item.code === code)?.name || code;
    const zones = [];
    for (const [code, aisle] of Object.entries(LAYOUT.aisles)) {
        if (code === "caisse") continue;
        const label = `Rayon ${code} · ${nameOf(code)}`;
        const [, y] = toMap(0, aisle.z);
        let rects = [box(-2.75, aisle.z, 0.3, 2), box(2.75, aisle.z, 0.3, 2)];
        let text = [50, y + 3];
        if (code === "05") {
            rects = [box(-2.3, aisle.z, 0.7, 0.8)];
            text = [20, y - 7];
        } else if (code === "06") {
            rects = [box(2.4, aisle.z, 0.75, 0.75)];
            text = [81, y - 7];
        }
        zones.push({ code, short: code, label, accent: aisle.accent, rects, text });
    }
    const counter = box(0, LAYOUT.checkoutZ, 1.6, 0.4);
    zones.push({ code: "caisse", short: "Caisse", label: "Caisse", accent: "#2e2229", rects: [counter], text: [50, counter.y - 3] });
    return { zones, toMap, viewBox: "0 0 100 240" };
}

async function start() {
    const header = document.querySelector("header#top");
    if (header) {
        document.documentElement.style.setProperty("--alya3d-header", `${header.offsetHeight}px`);
    }
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    // ?tactile=1 force l'interface tactile (recette sur ordinateur)
    const isTouch = window.matchMedia("(pointer: coarse)").matches
        || new URLSearchParams(window.location.search).has("tactile");
    root.classList.toggle("is-touch", isTouch);

    let dialogOpen = false;
    let selecting = false;
    const view = createScene(root.querySelector("[data-alya3d-stage]"));
    const { renderer, scene, camera } = view;

    const ui = createUI(root, {
        onAdd: async (product, quantity) => {
            try {
                await addToCart(product, quantity);
                ui.toast(`${product.name} ajouté au panier`);
                refreshCart();
            } catch (error) {
                ui.toast(error.message);
            }
        },
        onNotify: async (product, email) => {
            const status = await requestStockAlert(product, email, root.dataset.csrf).catch(() => "error");
            ui.toast(NOTIFY_MESSAGES[status] || "La demande n’a pas pu être enregistrée.");
            if (status === "success") ui.closeSheet();
        },
        onAisle: (code) => {
            const aisle = LAYOUT.aisles[code];
            if (aisle) controls.animateTo(aisle.teleport, 0.8);
        },
        onSelect: (product) => ui.openSheet(product),
        onDialogChange: (open) => {
            dialogOpen = open;
            if (!open) {
                selecting = false;
                camera.userData.zoomed = false;
                camera.fov = camera.userData.baseFov;
                camera.updateProjectionMatrix();
            }
        },
    });

    ui.setProgress(0.05, "Chargement du catalogue…");
    const catalog = await fetchCatalog();
    ui.buildList(catalog);
    ui.setProgress(0.1, "Construction des rayons…");
    const store = await buildStore(scene, catalog, (ratio) => ui.setProgress(0.1 + ratio * 0.85));
    const stations = buildStations(scene, catalog, store.interactive);
    const trolley = buildTrolley(camera);
    ui.buildMap(mapPlan(catalog), (code) => {
        const aisle = LAYOUT.aisles[code];
        if (aisle && !dialogOpen) controls.animateTo(aisle.teleport, 0.8);
    });

    camera.position.y = EYE_HEIGHT;
    const controls = createControls({
        camera,
        surface: renderer.domElement,
        joystick: root.querySelector("[data-alya3d-joystick]"),
        clamp: LAYOUT.clamp,
        reducedMotion,
        isBlocked: () => dialogOpen || selecting,
        onTap: (point) => select(point),
        onHover: (x, y) => hover(x, y),
    });
    controls.setPose(LAYOUT.start);

    const refreshCart = async () => {
        const cart = await fetchCart().catch(() => null);
        ui.setCart(cart);
        if (cart) {
            trolley.setCount(cart.quantity);
            stations.setCart(cart);
        }
    };
    refreshCart();

    // Sélection par rayon lancé depuis le pointeur ou le centre de l'écran
    const raycaster = new THREE.Raycaster();
    raycaster.far = 6;
    const pointer = new THREE.Vector2();
    const highlight = new THREE.LineSegments(
        new THREE.EdgesGeometry(new THREE.BoxGeometry(PRODUCT_SIZE.width + 0.02, PRODUCT_SIZE.height + 0.02, PRODUCT_SIZE.depth + 0.02)),
        new THREE.LineBasicMaterial({ color: 0x6b4560 }),
    );
    highlight.visible = false;
    scene.add(highlight);
    const instanceMatrix = new THREE.Matrix4();

    // Sans pointeur (clavier, viseur tactile) : produit le plus proche dans un cône autour du viseur
    const AIM_CONE = Math.cos((12 * Math.PI) / 180);
    const AIM_DISTANCE = 4;
    const aimDirection = new THREE.Vector3();
    const toInstance = new THREE.Vector3();
    const pickAimed = () => {
        camera.getWorldDirection(aimDirection);
        let best = null;
        for (const mesh of store.interactive) {
            if (mesh.userData.station) {
                mesh.getWorldPosition(toInstance).sub(camera.position);
                const distance = toInstance.length();
                const alignment = toInstance.divideScalar(distance).dot(aimDirection);
                if (distance < AIM_DISTANCE + 1 && alignment > AIM_CONE && (!best || alignment > best.alignment)) {
                    best = { mesh, alignment, station: mesh.userData.station };
                }
                continue;
            }
            for (let id = 0; id < mesh.count; id++) {
                mesh.getMatrixAt(id, instanceMatrix);
                toInstance.setFromMatrixPosition(instanceMatrix).sub(camera.position);
                const distance = toInstance.length();
                const alignment = toInstance.divideScalar(distance).dot(aimDirection);
                if (distance < AIM_DISTANCE && alignment > AIM_CONE && (!best || alignment > best.alignment)) {
                    best = { mesh, instanceId: id, alignment, product: mesh.userData.instanceProducts[id] };
                }
            }
        }
        return best;
    };
    const pick = (point) => {
        if (!point) return pickAimed();
        const rect = renderer.domElement.getBoundingClientRect();
        pointer.set(((point.x - rect.left) / rect.width) * 2 - 1, -((point.y - rect.top) / rect.height) * 2 + 1);
        raycaster.setFromCamera(pointer, camera);
        const hit = raycaster.intersectObjects(store.interactive, false)[0];
        if (hit?.object.userData.station) return { mesh: hit.object, station: hit.object.userData.station, point: hit.point };
        if (!hit || hit.instanceId === undefined) return null;
        return { mesh: hit.object, instanceId: hit.instanceId, product: hit.object.userData.instanceProducts[hit.instanceId] };
    };

    const showHighlight = (target) => {
        highlight.visible = Boolean(target && !target.station);
        if (highlight.visible) {
            target.mesh.getMatrixAt(target.instanceId, instanceMatrix);
            highlight.matrix.copy(instanceMatrix);
            highlight.matrixAutoUpdate = false;
            highlight.matrixWorldNeedsUpdate = true;
        }
    };

    let hoverPoint = null;
    const hover = (x, y) => { hoverPoint = { x, y }; };
    const updateHover = () => {
        if (dialogOpen || selecting) {
            ui.showLabel(null);
            return;
        }
        // Souris : sous le pointeur ; tactile et clavier : sous le viseur
        const target = pick(hoverPoint);
        showHighlight(target);
        if (target) {
            const rect = root.getBoundingClientRect();
            const screen = target.station
                ? (target.point?.clone() || target.mesh.getWorldPosition(new THREE.Vector3())).project(camera)
                : new THREE.Vector3().setFromMatrixPosition(highlight.matrix).project(camera);
            renderer.domElement.style.cursor = "pointer";
            ui.showLabel(
                target.station || target.product,
                rect.left + (screen.x + 1) / 2 * rect.width,
                rect.top + (1 - screen.y) / 2 * rect.height,
            );
        } else {
            renderer.domElement.style.cursor = "";
            ui.showLabel(null);
        }
    };

    // Clic ou tap : la caméra se tourne vers le produit et zoome, puis la fiche s'ouvre
    const select = (point) => {
        const target = pick(point);
        if (!target) return;
        selecting = true;
        const position = new THREE.Vector3();
        if (target.station) {
            target.mesh.getWorldPosition(position);
        } else {
            target.mesh.getMatrixAt(target.instanceId, instanceMatrix);
            position.setFromMatrixPosition(instanceMatrix);
        }
        const dx = position.x - camera.position.x;
        const dz = position.z - camera.position.z;
        const yaw = Math.atan2(-dx, -dz);
        const pitch = Math.atan2(position.y - camera.position.y, Math.hypot(dx, dz));
        controls.animateTo({ yaw, pitch }, 0.35);
        if (!reducedMotion) {
            camera.userData.zoomed = true;
            camera.fov = camera.userData.baseFov - 15;
            camera.updateProjectionMatrix();
        }
        // Station : borne, cabine ou caisse ouvrent leur page ; produit : la fiche
        setTimeout(() => {
            if (target.station) {
                window.location.href = target.station.url;
            } else {
                ui.openSheet(target.product);
            }
        }, reducedMotion ? 0 : 380);
    };

    // Boucle de rendu ; balancement léger du caddie en marchant
    const clock = new THREE.Clock();
    let walkTime = 0;
    let tick = 0;
    renderer.setAnimationLoop(() => {
        const delta = Math.min(clock.getDelta(), 0.1);
        controls.update(delta);
        // Chargement des rayons et plan : 4 fois par seconde suffit
        tick += delta;
        if (tick > 0.25) {
            tick = 0;
            store.update(camera.position);
            ui.setMapPosition(camera.position.x, camera.position.z, controls.state.yaw);
        }
        if (controls.state.moving && !reducedMotion) {
            walkTime += delta;
            trolley.group.position.y = -0.68 + Math.sin(walkTime * 9) * 0.006;
        }
        updateHover();
        renderer.render(scene, camera);
        view.measure(delta);
    });

    // Mesures exposées pour la recette (FPS, draw calls)
    window.alya3d = {
        stats: view.stats, renderer, scene, camera, controls, store, layout: LAYOUT,
        productCount: store.productCount, aisle: () => LAYOUT.nearest(camera.position.z),
    };
    const fpsBox = new URLSearchParams(window.location.search).has("fps") && document.createElement("output");
    if (fpsBox) {
        fpsBox.className = "alya-badge alya-badge--solid";
        fpsBox.style.cssText = "position:absolute;left:.75rem;bottom:.75rem;z-index:30";
        root.append(fpsBox);
        setInterval(() => {
            const aisle = LAYOUT.nearest(camera.position.z);
            const name = aisle === "entree" ? "Entrée" : aisle === "caisse" ? "Caisse" : `Rayon ${aisle}`;
            fpsBox.textContent = `${name} · ${view.stats.fps} fps · ${view.stats.drawCalls} draw calls`;
        }, 500);
    }

    ui.setProgress(1, "Bienvenue chez Alya Skin");
    ui.hideLoading();

    // Libère la mémoire GPU en quittant la page
    window.addEventListener("pagehide", () => {
        controls.dispose();
        view.dispose();
    }, { once: true });
}

const reason = checkDevice();
if (reason) {
    fallback(reason);
} else {
    start().catch((error) => {
        console.error("Visite 3D :", error);
        fallback("erreur");
    });
}

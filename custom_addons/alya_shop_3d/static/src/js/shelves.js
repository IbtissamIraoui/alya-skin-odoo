// Étagères blanc et verre, produits en InstancedMesh texturés par un atlas d'images.
import * as THREE from "../../lib/three/three.module.min.js";
import { COLORS } from "./scene.js";

const MAX_ATLAS = 2048;
const BOARD_LEVELS = [0.3, 0.8, 1.3, 1.8];
const SLOTS_PER_ROW = 11;
// Ordre de remplissage : hauteur des yeux d'abord
const LEVEL_PRIORITY = [2, 1, 3, 0];
export const PRODUCT_SIZE = { width: 0.2, height: 0.26, depth: 0.1 };

function loadImage(url) {
    return new Promise((resolve, reject) => {
        const image = new Image();
        image.decoding = "async";
        image.onload = () => resolve(image);
        image.onerror = reject;
        image.src = url;
    });
}

function grayscale(context, x, y, size) {
    const data = context.getImageData(x, y, size, size);
    const pixels = data.data;
    for (let i = 0; i < pixels.length; i += 4) {
        const value = 0.3 * pixels[i] + 0.59 * pixels[i + 1] + 0.11 * pixels[i + 2];
        pixels[i] = pixels[i + 1] = pixels[i + 2] = value * 0.85 + 30;
    }
    context.putImageData(data, x, y);
}

// Un atlas par rayon : une seule texture, donc un seul draw call pour tous les produits.
export async function buildAtlas(products, onProgress = () => {}) {
    const grid = Math.max(1, Math.ceil(Math.sqrt(products.length)));
    const cell = Math.min(256, Math.floor(MAX_ATLAS / grid));
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = grid * cell;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    context.fillStyle = "#f8eeeb";
    context.fillRect(0, 0, canvas.width, canvas.height);
    let done = 0;
    await Promise.all(products.map(async (product, index) => {
        const x = (index % grid) * cell;
        const y = Math.floor(index / grid) * cell;
        try {
            const image = await loadImage(product.image_url);
            const ratio = Math.min(cell / image.width, cell / image.height);
            const width = image.width * ratio;
            const height = image.height * ratio;
            context.drawImage(image, x + (cell - width) / 2, y + (cell - height) / 2, width, height);
        } catch {
            context.fillStyle = "#6b4560";
            context.font = `600 ${Math.round(cell / 9)}px "DM Sans", sans-serif`;
            context.fillText(product.name.slice(0, 14), x + 8, y + cell / 2);
        }
        if (!product.in_stock) {
            grayscale(context, x, y, cell);
        }
        done += 1;
        onProgress(done / products.length);
    }));
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 4;
    return {
        texture,
        uvFor(index) {
            const column = index % grid;
            const row = Math.floor(index / grid);
            return [column / grid, 1 - (row + 1) / grid, 1 / grid];
        },
    };
}

// Une unité d'étagère : fond blanc, montants, tablettes en verre avec bord blanc.
// side = 1 (mur gauche, regarde +x) ou -1 (mur droit, regarde -x)
export function buildShelfUnits(units) {
    const group = new THREE.Group();
    const white = new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.6 });
    const glass = new THREE.MeshStandardMaterial({
        color: 0xe8f1f2, roughness: 0.1, metalness: 0.1, transparent: true, opacity: 0.45,
    });
    const boardCount = units.length * BOARD_LEVELS.length;
    const boards = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 0.02, 0.42), glass, boardCount);
    const lips = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 0.04, 0.02), white, boardCount);
    const backs = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 2.2, 0.04), white, units.length);
    const posts = new THREE.InstancedMesh(new THREE.BoxGeometry(0.05, 2.2, 0.45), white, units.length * 2);
    const matrix = new THREE.Matrix4();
    const quaternion = new THREE.Quaternion();
    const scale = new THREE.Vector3();
    const position = new THREE.Vector3();
    let board = 0;
    units.forEach((unit, unitIndex) => {
        quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), unit.side * Math.PI / 2);
        // Le fond est contre le mur, la façade vers l'allée
        const toFront = new THREE.Vector3(0, 0, 1).applyQuaternion(quaternion);
        const along = new THREE.Vector3(1, 0, 0).applyQuaternion(quaternion);
        position.set(unit.x, 1.1, unit.z).addScaledVector(toFront, -0.22);
        matrix.compose(position, quaternion, scale.set(unit.length, 1, 1));
        backs.setMatrixAt(unitIndex, matrix);
        for (const end of [-1, 1]) {
            position.set(unit.x, 1.1, unit.z).addScaledVector(along, end * unit.length / 2);
            matrix.compose(position, quaternion, scale.set(1, 1, 1));
            posts.setMatrixAt(unitIndex * 2 + (end > 0 ? 1 : 0), matrix);
        }
        for (const level of BOARD_LEVELS) {
            position.set(unit.x, level, unit.z);
            matrix.compose(position, quaternion, scale.set(unit.length, 1, 1));
            boards.setMatrixAt(board, matrix);
            position.addScaledVector(toFront, 0.2).y -= 0.02;
            matrix.compose(position, quaternion, scale.set(unit.length, 1, 1));
            lips.setMatrixAt(board, matrix);
            board += 1;
        }
    });
    group.add(backs, posts, boards, lips);
    return group;
}

// Emplacements des produits sur les tablettes, rangée par rangée.
export function shelfSlots(units) {
    const slots = [];
    for (const levelIndex of LEVEL_PRIORITY) {
        for (const unit of units) {
            const angle = unit.side * Math.PI / 2;
            const along = new THREE.Vector3(1, 0, 0).applyAxisAngle(new THREE.Vector3(0, 1, 0), angle);
            const step = unit.length / SLOTS_PER_ROW;
            for (let i = 0; i < SLOTS_PER_ROW; i++) {
                const offset = -unit.length / 2 + step * (i + 0.5);
                slots.push({
                    x: unit.x + along.x * offset,
                    y: BOARD_LEVELS[levelIndex] + 0.01 + PRODUCT_SIZE.height / 2,
                    z: unit.z + along.z * offset,
                    angle,
                });
            }
        }
    }
    return slots;
}

// Produits d'un rayon : plusieurs façades par produit pour remplir les tablettes.
export function createProductInstances(products, slots, atlas) {
    const facings = Math.max(1, Math.min(4, Math.floor(slots.length / Math.max(products.length, 1))));
    const count = Math.min(slots.length, products.length * facings);
    const geometry = new THREE.BoxGeometry(PRODUCT_SIZE.width, PRODUCT_SIZE.height, PRODUCT_SIZE.depth);
    const uvs = new THREE.InstancedBufferAttribute(new Float32Array(count * 3), 3);
    geometry.setAttribute("alyaUv", uvs);
    const sides = new THREE.MeshStandardMaterial({ color: COLORS.white, roughness: 0.5 });
    const front = new THREE.MeshStandardMaterial({ map: atlas.texture, roughness: 0.45 });
    // Décale les UV de la face avant vers la case du produit dans l'atlas
    front.onBeforeCompile = (shader) => {
        shader.vertexShader = shader.vertexShader
            .replace("#include <common>", "#include <common>\nattribute vec3 alyaUv;")
            .replace("#include <uv_vertex>", "#include <uv_vertex>\n#ifdef USE_MAP\nvMapUv = vMapUv * alyaUv.z + alyaUv.xy;\n#endif");
    };
    // Faces d'une BoxGeometry : +x, -x, +y, -y, +z (avant), -z. On place la face avant en dernier
    // pour n'avoir que deux groupes (côtés, avant) : deux draw calls par rayon au lieu de six.
    const index = geometry.index.array;
    const frontFace = Array.from(index.slice(24, 30));
    index.copyWithin(24, 30, 36);
    index.set(frontFace, 30);
    geometry.clearGroups();
    geometry.addGroup(0, 30, 0);
    geometry.addGroup(30, 6, 1);
    const mesh = new THREE.InstancedMesh(geometry, [sides, front], count);
    const matrix = new THREE.Matrix4();
    const quaternion = new THREE.Quaternion();
    const position = new THREE.Vector3();
    const unitScale = new THREE.Vector3(1, 1, 1);
    const grey = new THREE.Color(0.78, 0.78, 0.78);
    const white = new THREE.Color(1, 1, 1);
    const instanceProducts = [];
    for (let i = 0; i < count; i++) {
        const productIndex = Math.floor(i / facings);
        const product = products[productIndex];
        const slot = slots[i];
        quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), slot.angle);
        matrix.compose(position.set(slot.x, slot.y, slot.z), quaternion, unitScale);
        mesh.setMatrixAt(i, matrix);
        mesh.setColorAt(i, product.in_stock ? white : grey);
        uvs.setXYZ(i, ...atlas.uvFor(productIndex));
        instanceProducts.push(product);
    }
    mesh.instanceMatrix.needsUpdate = true;
    mesh.userData.instanceProducts = instanceProducts;
    mesh.computeBoundingSphere();
    return mesh;
}

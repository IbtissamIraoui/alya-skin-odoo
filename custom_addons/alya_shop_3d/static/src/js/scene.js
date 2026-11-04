// Rendu Three.js : moteur, caméra, lumières douces, boucle et mesure des FPS.
import * as THREE from "../../lib/three/three.module.min.js";

export const COLORS = {
    plum: 0x2e2229,
    mauve: 0x6b4560,
    rose: 0xa5687a,
    violet: 0x7f6a98,
    cream: 0xfbf4f2,
    surface: 0xf8eeeb,
    wall: 0xf3e4e1,
    floor: 0xf6efec,
    white: 0xffffff,
    metal: 0xd9d6d8,
    leaf: 0x7d9a7f,
};

export function createScene(container) {
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    // Tone mapping neutre : garde le blanc et la crème fidèles à la charte
    renderer.toneMapping = THREE.NeutralToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.domElement.setAttribute("aria-hidden", "true");
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(COLORS.cream);
    scene.fog = new THREE.Fog(COLORS.cream, 14, 30);

    const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 60);
    camera.rotation.order = "YXZ";
    scene.add(camera);

    // Éclairage doux : ciel rosé, rebond chaud, une lumière directionnelle sans ombre
    scene.add(new THREE.HemisphereLight(0xfff6f4, 0xeedcd8, 1.2));
    // Ambiance claire uniforme : évite les surfaces verticales grisées
    scene.add(new THREE.AmbientLight(0xfffaf8, 0.9));
    const sun = new THREE.DirectionalLight(0xffffff, 1.0);
    sun.position.set(2, 6, 4);
    const fill = new THREE.DirectionalLight(0xfff4f0, 0.6);
    fill.position.set(-3, 5, -2);
    scene.add(sun, fill);

    const resize = () => {
        const { clientWidth: width, clientHeight: height } = container;
        renderer.setSize(width, height, false);
        camera.aspect = width / Math.max(height, 1);
        // Écran en portrait : champ plus large pour voir les deux rayons
        camera.userData.baseFov = camera.aspect < 1 ? 82 : 70;
        if (!camera.userData.zoomed) camera.fov = camera.userData.baseFov;
        camera.updateProjectionMatrix();
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(container);

    // FPS moyen sur une seconde ; baisse la résolution si la scène rame
    const stats = { fps: 0, frames: 0, elapsed: 0, slowSeconds: 0, drawCalls: 0, triangles: 0 };
    const measure = (delta) => {
        stats.frames += 1;
        stats.elapsed += delta;
        if (stats.elapsed >= 1) {
            stats.fps = Math.round(stats.frames / stats.elapsed);
            stats.frames = 0;
            stats.elapsed = 0;
            stats.slowSeconds = stats.fps < 40 ? stats.slowSeconds + 1 : 0;
            if (stats.slowSeconds >= 3 && renderer.getPixelRatio() > 1) {
                renderer.setPixelRatio(1);
                resize();
            }
        }
        stats.drawCalls = renderer.info.render.calls;
        stats.triangles = renderer.info.render.triangles;
    };

    const dispose = () => {
        observer.disconnect();
        renderer.setAnimationLoop(null);
        scene.traverse((object) => {
            object.geometry?.dispose();
            const materials = Array.isArray(object.material) ? object.material : [object.material];
            for (const material of materials) {
                if (!material) continue;
                for (const value of Object.values(material)) {
                    if (value?.isTexture) value.dispose();
                }
                material.dispose();
            }
        });
        renderer.dispose();
        renderer.forceContextLoss();
        renderer.domElement.remove();
    };

    return { THREE, renderer, scene, camera, stats, measure, dispose };
}

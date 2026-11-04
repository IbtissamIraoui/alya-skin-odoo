// Déplacement à la première personne : clavier (ZQSD, WASD, flèches), glisser pour regarder,
// joystick virtuel sur mobile, clic ou tap pour choisir.

const MOVE_SPEED = 2.4;
const TURN_SPEED = 1.8;
const LOOK_SENSITIVITY = 0.0032;
const TAP_TOLERANCE = 6;
const MAX_PITCH = 1.1;

// e.code désigne la touche physique : Z/Q en AZERTY = W/A en QWERTY
const FORWARD = new Set(["KeyW", "ArrowUp"]);
const BACKWARD = new Set(["KeyS", "ArrowDown"]);
const STRAFE_LEFT = new Set(["KeyA"]);
const STRAFE_RIGHT = new Set(["KeyD"]);
const TURN_LEFT = new Set(["ArrowLeft"]);
const TURN_RIGHT = new Set(["ArrowRight"]);

function isTyping(target) {
    return target instanceof HTMLElement && target.closest("input, select, textarea, button, a, dialog[open]");
}

export function createControls({ camera, surface, joystick, clamp, isBlocked, onTap, onHover, reducedMotion }) {
    const keys = new Set();
    const state = { yaw: 0, pitch: 0, stick: { x: 0, y: 0 }, tween: null, moving: false };
    let drag = null;
    let stickPointer = null;

    const applyRotation = () => {
        camera.rotation.y = state.yaw;
        camera.rotation.x = state.pitch;
    };

    const onKeyDown = (event) => {
        if (isBlocked() || isTyping(event.target)) return;
        if (event.code === "Enter" || event.code === "Space") {
            event.preventDefault();
            onTap(null);
            return;
        }
        if ([FORWARD, BACKWARD, STRAFE_LEFT, STRAFE_RIGHT, TURN_LEFT, TURN_RIGHT].some((set) => set.has(event.code))) {
            event.preventDefault();
            keys.add(event.code);
        }
    };
    const onKeyUp = (event) => keys.delete(event.code);
    const onBlur = () => keys.clear();

    // Glisser sur la scène pour regarder ; un appui sans mouvement = sélection
    const onPointerDown = (event) => {
        if (isBlocked() || event.button > 0) return;
        drag = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: 0 };
        surface.setPointerCapture(event.pointerId);
    };
    const onPointerMove = (event) => {
        if (drag && drag.id === event.pointerId) {
            const dx = event.clientX - drag.x;
            const dy = event.clientY - drag.y;
            drag.x = event.clientX;
            drag.y = event.clientY;
            drag.moved += Math.abs(dx) + Math.abs(dy);
            if (drag.moved > TAP_TOLERANCE) {
                state.tween = null;
                state.yaw -= dx * LOOK_SENSITIVITY;
                state.pitch = Math.max(-MAX_PITCH, Math.min(MAX_PITCH, state.pitch - dy * LOOK_SENSITIVITY));
                applyRotation();
            }
        } else if (event.pointerType === "mouse" && !isBlocked()) {
            onHover(event.clientX, event.clientY);
        }
    };
    const onPointerUp = (event) => {
        if (!drag || drag.id !== event.pointerId) return;
        if (drag.moved <= TAP_TOLERANCE) {
            onTap({ x: event.clientX, y: event.clientY });
        }
        drag = null;
    };

    // Joystick : vecteur normalisé, le haut fait avancer
    const knob = joystick?.querySelector("span");
    const resetStick = () => {
        stickPointer = null;
        state.stick.x = state.stick.y = 0;
        if (knob) knob.style.transform = "translate(-50%, -50%)";
    };
    const moveStick = (event) => {
        const rect = joystick.getBoundingClientRect();
        const radius = rect.width / 2;
        let x = event.clientX - (rect.left + radius);
        let y = event.clientY - (rect.top + radius);
        const length = Math.hypot(x, y);
        if (length > radius) {
            x = (x / length) * radius;
            y = (y / length) * radius;
        }
        state.stick.x = x / radius;
        state.stick.y = y / radius;
        knob.style.transform = `translate(calc(-50% + ${x}px), calc(-50% + ${y}px))`;
    };
    const onStickDown = (event) => {
        event.stopPropagation();
        stickPointer = event.pointerId;
        joystick.setPointerCapture(event.pointerId);
        moveStick(event);
    };
    const onStickMove = (event) => {
        if (event.pointerId === stickPointer) moveStick(event);
    };

    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);
    surface.addEventListener("pointerdown", onPointerDown);
    surface.addEventListener("pointermove", onPointerMove);
    surface.addEventListener("pointerup", onPointerUp);
    surface.addEventListener("pointercancel", () => { drag = null; });
    if (joystick) {
        joystick.addEventListener("pointerdown", onStickDown);
        joystick.addEventListener("pointermove", onStickMove);
        joystick.addEventListener("pointerup", resetStick);
        joystick.addEventListener("pointercancel", resetStick);
    }

    // Transition douce de la position et du regard (instantanée si mouvement réduit)
    const animateTo = ({ x = camera.position.x, z = camera.position.z, yaw = state.yaw, pitch = 0 }, duration = 0.6) => {
        let targetYaw = yaw;
        // Plus court chemin angulaire
        while (targetYaw - state.yaw > Math.PI) targetYaw -= 2 * Math.PI;
        while (targetYaw - state.yaw < -Math.PI) targetYaw += 2 * Math.PI;
        if (reducedMotion || duration <= 0) {
            camera.position.x = x;
            camera.position.z = z;
            state.yaw = targetYaw;
            state.pitch = pitch;
            applyRotation();
            state.tween = null;
            return;
        }
        state.tween = {
            from: { x: camera.position.x, z: camera.position.z, yaw: state.yaw, pitch: state.pitch },
            to: { x, z, yaw: targetYaw, pitch },
            time: 0,
            duration,
        };
    };

    const update = (delta) => {
        if (state.tween) {
            const tween = state.tween;
            tween.time = Math.min(tween.duration, tween.time + delta);
            const t = tween.time / tween.duration;
            const ease = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
            camera.position.x = tween.from.x + (tween.to.x - tween.from.x) * ease;
            camera.position.z = tween.from.z + (tween.to.z - tween.from.z) * ease;
            state.yaw = tween.from.yaw + (tween.to.yaw - tween.from.yaw) * ease;
            state.pitch = tween.from.pitch + (tween.to.pitch - tween.from.pitch) * ease;
            applyRotation();
            if (t >= 1) state.tween = null;
            state.moving = true;
            return;
        }
        if (isBlocked()) {
            state.moving = false;
            return;
        }
        let forward = state.stick.y ? -state.stick.y : 0;
        let strafe = state.stick.x || 0;
        let turn = 0;
        for (const code of keys) {
            if (FORWARD.has(code)) forward += 1;
            if (BACKWARD.has(code)) forward -= 1;
            if (STRAFE_LEFT.has(code)) strafe -= 1;
            if (STRAFE_RIGHT.has(code)) strafe += 1;
            if (TURN_LEFT.has(code)) turn += 1;
            if (TURN_RIGHT.has(code)) turn -= 1;
        }
        if (turn) {
            state.yaw += turn * TURN_SPEED * delta;
            applyRotation();
        }
        forward = Math.max(-1, Math.min(1, forward));
        strafe = Math.max(-1, Math.min(1, strafe));
        state.moving = Boolean(forward || strafe || turn);
        if (!forward && !strafe) return;
        const sin = Math.sin(state.yaw);
        const cos = Math.cos(state.yaw);
        // Caméra orientée vers -z quand yaw = 0
        camera.position.x += (-sin * forward + cos * strafe) * MOVE_SPEED * delta;
        camera.position.z += (-cos * forward - sin * strafe) * MOVE_SPEED * delta;
        clamp(camera.position);
    };

    const dispose = () => {
        window.removeEventListener("keydown", onKeyDown);
        window.removeEventListener("keyup", onKeyUp);
        window.removeEventListener("blur", onBlur);
    };

    return {
        state,
        update,
        animateTo,
        dispose,
        setPose({ x, z, yaw }) {
            camera.position.x = x;
            camera.position.z = z;
            state.yaw = yaw;
            state.pitch = 0;
            applyRotation();
        },
    };
}

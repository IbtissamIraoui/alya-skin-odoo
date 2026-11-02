/** Camera quality checks run in-browser; routine and product rules run locally in Odoo. */
/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.AlyaRoutineGuide = publicWidget.Widget.extend({
    selector: ".alyaskin-guide",
    start() {
        const cameraBox = this.el.querySelector("[data-alya-camera-box]");
        if (cameraBox) {
            const startButton = cameraBox.querySelector("[data-alya-camera-start]");
            const closeButton = cameraBox.querySelector("[data-alya-camera-close]");
            const captureButton = cameraBox.querySelector("[data-alya-camera-capture]");
            const preview = cameraBox.querySelector("[data-alya-camera-preview]");
            const video = cameraBox.querySelector("[data-alya-camera-video]");
            const canvas = cameraBox.querySelector("[data-alya-camera-canvas]");
            const status = cameraBox.querySelector("[data-alya-camera-status]");
            const photoInput = cameraBox.querySelector("[data-alya-photo-input]");
            const photoPreview = cameraBox.querySelector("[data-alya-photo-preview]");
            let cameraStream = null;
            let photoUrl = null;
            const reviewPhoto = (file) => {
                if (!file) return;
                if (!/^image\/(jpeg|png)$/.test(file.type) || file.size > 10 * 1024 * 1024) {
                    status.textContent = "Choisissez une image JPG ou PNG de moins de 10 Mo.";
                    photoInput.value = "";
                    return;
                }
                if (photoUrl) URL.revokeObjectURL(photoUrl);
                photoUrl = URL.createObjectURL(file);
                const image = new Image();
                image.onload = () => {
                    const width = 128;
                    const height = Math.max(1, Math.round((image.height / image.width) * width));
                    canvas.width = width;
                    canvas.height = height;
                    const context = canvas.getContext("2d", { willReadFrequently: true });
                    context.drawImage(image, 0, 0, width, height);
                    const pixels = context.getImageData(0, 0, width, height).data;
                    let luminance = 0;
                    for (let i = 0; i < pixels.length; i += 4) {
                        luminance += 0.2126 * pixels[i] + 0.7152 * pixels[i + 1] + 0.0722 * pixels[i + 2];
                    }
                    luminance /= width * height;
                    const light = luminance < 65 ? "photo sombre; essayez un éclairage plus doux" :
                        luminance > 205 ? "photo très claire; réduisez la lumière directe" : "luminosité correcte";
                    photoPreview.src = photoUrl;
                    photoPreview.classList.remove("d-none");
                    status.textContent = `Contrôle local de la photo (${image.naturalWidth} × ${image.naturalHeight}) : ${light}. Ce contrôle ne détecte pas de problème cutané; l’image reste sur votre appareil.`;
                };
                image.onerror = () => { status.textContent = "Impossible de lire cette image. Essayez un autre fichier."; };
                image.src = photoUrl;
            };
            const closeCamera = () => {
                if (cameraStream) {
                    cameraStream.getTracks().forEach((track) => track.stop());
                    cameraStream = null;
                }
                video.srcObject = null;
                preview.classList.add("d-none");
                startButton.classList.remove("d-none");
            };
            startButton.addEventListener("click", async () => {
                if (!navigator.mediaDevices?.getUserMedia) {
                    status.textContent = "La caméra n’est pas disponible dans ce navigateur. Importez une photo ci-dessous.";
                    return;
                }
                try {
                    cameraStream = await navigator.mediaDevices.getUserMedia({
                        video: { facingMode: "user" },
                        audio: false,
                    });
                    video.srcObject = cameraStream;
                    await video.play();
                    preview.classList.remove("d-none");
                    startButton.classList.add("d-none");
                    status.textContent = "Caméra active. Cadrez votre visage puis prenez la photo.";
                } catch (error) {
                    status.textContent = "Accès à la caméra refusé ou indisponible. Autorisez-la dans le navigateur ou importez une photo.";
                }
            });
            captureButton.addEventListener("click", () => {
                if (!video.videoWidth || !video.videoHeight) {
                    status.textContent = "Attendez que l’aperçu de la caméra soit prêt.";
                    return;
                }
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
                canvas.toBlob((blob) => {
                    if (!blob) {
                        status.textContent = "La photo n’a pas pu être capturée. Importez une image à la place.";
                        return;
                    }
                    const file = new File([blob], "alya-camera.jpg", { type: "image/jpeg" });
                    const transfer = new DataTransfer();
                    transfer.items.add(file);
                    photoInput.files = transfer.files;
                    reviewPhoto(file);
                    closeCamera();
                }, "image/jpeg", 0.92);
            });
            photoInput.addEventListener("change", () => reviewPhoto(photoInput.files[0]));
            closeButton.addEventListener("click", closeCamera);
            window.addEventListener("pagehide", closeCamera, { once: true });
        }
        const mapSearch = this.el.querySelector("[data-alya-map-search]");
        const mapLocation = this.el.querySelector("[data-alya-map-location]");
        const mapCity = this.el.querySelector("[data-alya-map-city]");
        const mapStatus = this.el.querySelector("[data-alya-map-status]");
        const mapLink = this.el.querySelector("[data-alya-map-link]");
        const openMapSearch = (query, openImmediately = true) => {
            const url = new URL("https://www.google.com/maps/search/");
            url.searchParams.set("api", "1");
            url.searchParams.set("query", `dermatologue ${query}`);
            mapLink.href = url.toString();
            mapLink.classList.remove("d-none");
            if (openImmediately) window.open(url.toString(), "_blank", "noopener,noreferrer");
        };
        if (mapSearch && mapCity) {
            mapSearch.addEventListener("click", () => {
                const city = mapCity.value.trim();
                if (!city) {
                    mapStatus.textContent = "Saisissez une ville ou province, par exemple El Jadida.";
                    mapCity.focus();
                    return;
                }
                mapStatus.textContent = "Ouverture des fiches dermatologues, avis et notes disponibles dans Maps.";
                openMapSearch(city);
            });
            mapLocation.addEventListener("click", () => {
                if (!navigator.geolocation) {
                    mapStatus.textContent = "La géolocalisation n’est pas disponible; recherchez par ville ou province.";
                    return;
                }
                mapStatus.textContent = "Autorisez la géolocalisation dans le navigateur pour chercher autour de vous.";
                navigator.geolocation.getCurrentPosition((position) => {
                    const { latitude, longitude } = position.coords;
                    const url = `dermatologue près de ${latitude.toFixed(4)},${longitude.toFixed(4)}`;
                    mapCity.value = "Position actuelle";
                    mapStatus.textContent = "Votre recherche est prête; cliquez sur le lien pour consulter Maps autour de votre position.";
                    openMapSearch(url, false);
                }, () => {
                    mapStatus.textContent = "Position indisponible ou accès refusé. Recherchez par ville ou province.";
                }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 });
            });
        }
        const concerns = [...this.el.querySelectorAll('input[name="concerns"], input[name="skin_concerns"]')];
        const count = this.el.querySelector("[data-alya-selection-count]");
        const updateSelection = () => {
            const selected = concerns.filter((input) => input.checked).length;
            if (count) {
                count.textContent = `${selected} priorité${selected > 1 ? "s" : ""} sélectionnée${selected > 1 ? "s" : ""} (1 à 3).`;
            }
            concerns.forEach((input) => {
                input.disabled = selected >= 3 && !input.checked;
            });
        };
        concerns.forEach((input) => input.addEventListener("change", updateSelection));
        updateSelection();
        const results = this.el.querySelector(".alya-guide-results");
        if (results) {
            window.requestAnimationFrame(() => results.scrollIntoView({ behavior: "smooth", block: "start" }));
        }
        return this._super(...arguments);
    },
});

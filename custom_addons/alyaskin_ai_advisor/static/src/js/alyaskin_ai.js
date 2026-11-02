/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.AlyaPaidSkinAdvisor = publicWidget.Widget.extend({
    selector: ".alya-ai-page",
    start() {
        const camera = this.el.querySelector("[data-alya-paid-camera]");
        if (camera) {
            const openButton = camera.querySelector("[data-alya-camera-open]");
            const live = camera.querySelector("[data-alya-camera-live]");
            const video = camera.querySelector("[data-alya-video]");
            const capture = camera.querySelector("[data-alya-capture]");
            const retake = camera.querySelector("[data-alya-retake]");
            const canvas = camera.querySelector("[data-alya-canvas]");
            const file = this.el.querySelector("[data-alya-photo-file]");
            const imagePreview = camera.querySelector("[data-alya-photo-preview]");
            let stream = null;
            let objectUrl = null;
            const stop = () => {
                if (stream) {
                    stream.getTracks().forEach((track) => track.stop());
                    stream = null;
                }
                video.srcObject = null;
                live.classList.add("d-none");
                openButton.classList.remove("d-none");
            };
            const showFile = (selectedFile) => {
                if (!selectedFile) return;
                if (objectUrl) URL.revokeObjectURL(objectUrl);
                objectUrl = URL.createObjectURL(selectedFile);
                imagePreview.src = objectUrl;
                imagePreview.classList.remove("d-none");
                retake.classList.remove("d-none");
            };
            const startCamera = async () => {
                if (!navigator.mediaDevices?.getUserMedia) {
                    window.alert("Caméra indisponible dans ce navigateur. Importez un fichier photo.");
                    return;
                }
                try {
                    stream = await navigator.mediaDevices.getUserMedia({
                        video: { facingMode: "user" }, audio: false,
                    });
                    video.srcObject = stream;
                    await video.play();
                    live.classList.remove("d-none");
                    openButton.classList.add("d-none");
                } catch (error) {
                    window.alert("L’accès caméra a été refusé ou est indisponible. Vous pouvez importer une photo.");
                }
            };
            openButton.addEventListener("click", startCamera);
            retake.addEventListener("click", () => {
                stop();
                file.value = "";
                imagePreview.src = "";
                imagePreview.classList.add("d-none");
                retake.classList.add("d-none");
                startCamera();
            });
            capture.addEventListener("click", () => {
                if (!video.videoWidth || !video.videoHeight) return;
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
                canvas.toBlob((blob) => {
                    if (!blob) return;
                    const transfer = new DataTransfer();
                    transfer.items.add(new File([blob], "alya-photo.jpg", { type: "image/jpeg" }));
                    file.files = transfer.files;
                    showFile(file.files[0]);
                    stop();
                }, "image/jpeg", 0.9);
            });
            file.addEventListener("change", () => showFile(file.files[0]));
            window.addEventListener("pagehide", () => {
                stop();
                if (objectUrl) URL.revokeObjectURL(objectUrl);
            }, { once: true });
        }

        const doctorSearch = this.el.querySelector("[data-alya-doctors]");
        if (doctorSearch) {
            const button = doctorSearch.querySelector("[data-alya-doctors-search]");
            const citySelect = doctorSearch.querySelector("[data-alya-doctors-city]");
            const cityButton = doctorSearch.querySelector("[data-alya-doctors-city-search]");
            const status = doctorSearch.querySelector("[data-alya-doctors-status]");
            const fallback = doctorSearch.querySelector("[data-alya-maps-fallback]");
            const token = doctorSearch.dataset.token;
            const search = async (params) => {
                status.textContent = "Recherche en cours…";
                const csrf = this.el.querySelector('input[name="csrf_token"]')?.value || "";
                try {
                    const response = await fetch(`/guide-routine-premium/analyse/${encodeURIComponent(token)}/medecins`, {
                        method: "POST",
                        credentials: "same-origin",
                        headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
                        body: new URLSearchParams({ csrf_token: csrf, ...params }),
                    });
                    const data = await response.json();
                    if (!response.ok) throw new Error(data.error || "Recherche indisponible");
                    if (data.maps_url) {
                        fallback.href = data.maps_url;
                        fallback.classList.remove("d-none");
                    }
                    if (data.places?.length) {
                        window.location.reload();
                    } else if (data.configured) {
                        status.textContent = "Aucun dermatologue trouvé dans cette zone. Essayez Google Maps.";
                    } else {
                        status.textContent = "La recherche intégrée est indisponible. Utilisez le lien Google Maps pour voir les fiches et avis.";
                    }
                } catch (error) {
                    status.textContent = error.message;
                }
            };
            cityButton.addEventListener("click", () => {
                if (!citySelect.value) {
                    status.textContent = "Choisissez d’abord une ville.";
                    return;
                }
                search({ city: citySelect.value });
            });
            button.addEventListener("click", () => {
                if (!navigator.geolocation) {
                    status.textContent = "La géolocalisation est indisponible. Choisissez une ville.";
                    return;
                }
                status.textContent = "Autorisez la position pour chercher autour de vous.";
                navigator.geolocation.getCurrentPosition(
                    ({ coords }) => search({ latitude: coords.latitude, longitude: coords.longitude }),
                    () => { status.textContent = "Position refusée ou indisponible. Choisissez une ville."; },
                    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 },
                );
            });
        }
        return this._super(...arguments);
    },
});

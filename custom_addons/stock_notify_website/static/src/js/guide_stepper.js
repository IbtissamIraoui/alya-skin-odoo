/** Guide gratuit : une question par écran. Sans JS, toutes les questions restent visibles. */
/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.AlyaGuideStepper = publicWidget.Widget.extend({
    selector: "form[data-alya-stepper]",
    events: {
        "click [data-alya-step-next]": "_onNext",
        "click [data-alya-step-prev]": "_onPrev",
        "change input": "_onChange",
    },
    start() {
        this.steps = [...this.el.querySelectorAll("[data-alya-step]")];
        this.error = this.el.querySelector("[data-alya-step-error]");
        this.index = 0;
        this.el.classList.add("is-stepper");
        this._show();
        return this._super(...arguments);
    },
    _isAnswered(step) {
        return !!step.querySelector("input:checked");
    },
    _show() {
        const last = this.steps.length - 1;
        this.steps.forEach((step, i) => step.classList.toggle("is-current", i === this.index));
        this.el.querySelector("[data-alya-step-current]").textContent = this.index + 1;
        this.el.querySelector("[data-alya-step-bar]").style.width = `${((this.index + 1) / this.steps.length) * 100}%`;
        this.el.querySelector("[data-alya-step-prev]").classList.toggle("d-none", this.index === 0);
        this.el.querySelector("[data-alya-step-next]").classList.toggle("d-none", this.index === last);
        this.el.querySelector("[data-alya-step-submit]").classList.toggle("d-none", this.index !== last);
        this.error.classList.add("d-none");
    },
    _focusStep() {
        this.steps[this.index].querySelector("legend")?.setAttribute("tabindex", "-1");
        this.steps[this.index].querySelector("legend")?.focus();
    },
    _onNext() {
        if (!this._isAnswered(this.steps[this.index])) {
            this.error.classList.remove("d-none");
            return;
        }
        this.index += 1;
        this._show();
        this._focusStep();
    },
    _onPrev() {
        this.index = Math.max(0, this.index - 1);
        this._show();
        this._focusStep();
    },
    _onChange() {
        // Pas de passage automatique (WCAG 3.2.2) : on efface seulement l'erreur
        this.error.classList.add("d-none");
    },
});

/*
 * Visual editor shared by the "HA Liga Tracker" cards. Unlike a plain config form it knows
 * the entity registry, so the entity picker only offers the sensors the card can show.
 */
(() => {
  class LigaTrackerCardEditor extends HTMLElement {
    // translationKey: kind of sensor the card needs; fields: further form fields
    setup(translationKey, fields, labels) {
      this._key = translationKey;
      this._fields = fields;
      this._labels = labels;
    }

    setConfig(config) {
      this._config = config;
      this._render();
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    _render() {
      if (!this._hass || !this._config) return;
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.computeLabel = (schema) => this._labels[schema.name];
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          this.dispatchEvent(
            new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true })
          );
        });
        this.appendChild(this._form);
      }
      const ids = Object.values(this._hass.entities || {})
        .filter((e) => e.platform === "ligatracker" && e.translation_key === this._key)
        .map((e) => e.entity_id);
      // a new schema object re-renders the whole form, so only replace it when the list changes
      if (this._ids !== ids.join()) {
        this._ids = ids.join();
        this._form.schema = [
          { name: "entity", required: true, selector: { entity: { include_entities: ids } } },
          ...this._fields,
        ];
      }
      this._form.hass = this._hass;
      this._form.data = this._config;
    }
  }

  if (!customElements.get("ligatracker-card-editor")) {
    customElements.define("ligatracker-card-editor", LigaTrackerCardEditor);
  }
})();

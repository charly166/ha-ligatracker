/*
 * Table card for Home Assistant (shipped with the "HA Liga Tracker" integration).
 *
 *   type: custom:ligatracker-table-card
 *   entity: sensor.bundesliga_tabelle     # the league's "Tabelle"/"Table" sensor (required)
 *   details: true                         # optional: wins, draws, losses and goals
 *   name: Bundesliga                      # optional, defaults to the competition name
 *
 * The full table with team logos. Your teams are highlighted; while matches run the table
 * includes the current scores.
 */
(() => {
  const VERSION = "1";

  const TEXT = {
    de: {
      title: "Tabelle",
      live: "Live-Tabelle",
      cols: { team: "Verein", played: "Sp", won: "S", draw: "U", lost: "N", goals: "Tore", diff: "Diff", points: "Pkt" },
      none: "Keine Tabelle verfügbar",
      missing: "Entität nicht gefunden",
    },
    en: {
      title: "Table",
      live: "Live table",
      cols: { team: "Team", played: "P", won: "W", draw: "D", lost: "L", goals: "Goals", diff: "GD", points: "Pts" },
      none: "No table available",
      missing: "Entity not found",
    },
  };

  const CSS = `
    :host { display: block; }
    ha-card { padding: 12px 16px; }
    .head { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
    .logo { flex: none; width: 64px; height: 44px; border-radius: 8px; background: #fff;
      display: flex; align-items: center; justify-content: center; padding: 4px; box-sizing: border-box; }
    .logo img { max-width: 100%; max-height: 100%; object-fit: contain; }
    .titles { min-width: 0; }
    .title { font-size: 1.3em; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .sub { color: var(--secondary-text-color); font-size: 0.9em; }
    .sub.live, .score { color: var(--error-color, #c62828); font-weight: 700; }
    table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
    th { color: var(--secondary-text-color); font-size: 0.8em; font-weight: 400; }
    th, td { padding: 3px 4px; text-align: right; white-space: nowrap; }
    th.team, td.team { text-align: left; width: 100%; max-width: 0; overflow: hidden; text-overflow: ellipsis; }
    td.team img { width: 20px; height: 20px; object-fit: contain; vertical-align: middle; margin-right: 6px; }
    .score { margin-left: 6px; font-size: 0.85em; }
    .points { font-weight: 700; }
    tr + tr td { border-top: 1px solid var(--divider-color); }
    tr.tracked td { font-weight: 700; background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15); }
    .empty, .warn { color: var(--secondary-text-color); padding: 8px 0; }
  `;

  const esc = (v) =>
    String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  class LigaTrackerTableCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
    }

    setConfig(config) {
      if (!config || !config.entity) {
        throw new Error("Bitte 'entity' (den Tabellen-Sensor der Liga) angeben.");
      }
      this._config = config;
    }

    set hass(hass) {
      this._hass = hass;
      this._render();
    }

    getCardSize() {
      return 2 + Math.ceil(((((this._state() || {}).attributes || {}).table || []).length * 2) / 3);
    }

    static getConfigForm() {
      return {
        schema: [
          { name: "entity", required: true, selector: { entity: { domain: "sensor", integration: "ligatracker" } } },
          { name: "details", selector: { boolean: {} } },
          { name: "name", selector: { text: {} } },
        ],
        computeLabel: (schema) =>
          ({ entity: "Entität (Tabellen-Sensor)", details: "Siege, Unentschieden, Niederlagen und Tore anzeigen", name: "Name" }[schema.name]),
      };
    }

    static getStubConfig(hass) {
      const ent = Object.values(hass.entities || {}).find(
        (e) => e.platform === "ligatracker" && e.translation_key === "league_table"
      );
      return { entity: ent ? ent.entity_id : "sensor.example_table" };
    }

    _state() {
      return this._hass && this._config ? this._hass.states[this._config.entity] : undefined;
    }

    _t() {
      const lang = ((this._hass && this._hass.language) || "en").toLowerCase();
      return lang.startsWith("de") ? TEXT.de : TEXT.en;
    }

    // The league's image entity (same device as the sensor) is served by Home Assistant itself,
    // which is more reliable than hot-linking; fall back to the plain URL otherwise.
    _leagueLogo(comp) {
      const hass = this._hass;
      const ents = hass.entities || {};
      const me = ents[this._config.entity];
      if (me && me.device_id) {
        const img = Object.values(ents).find((e) => e.device_id === me.device_id && e.translation_key === "league_logo");
        const st = img && hass.states[img.entity_id];
        if (st && st.attributes && st.attributes.entity_picture) return st.attributes.entity_picture;
      }
      return comp.logo;
    }

    _logo(url) {
      return url
        ? `<img src="${esc(url)}" alt="" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">`
        : `<img alt="" style="visibility:hidden">`;
    }

    _row(r) {
      const details = this._config.details
        ? `<td>${r.won}</td><td>${r.draw}</td><td>${r.lost}</td><td>${r.goals_for}:${r.goals_against}</td>`
        : "";
      const score = r.live_score ? `<span class="score">${r.live_score[0]}:${r.live_score[1]}</span>` : "";
      return `
        <tr class="${r.tracked ? "tracked" : ""}">
          <td>${r.position}</td>
          <td class="team" title="${esc(r.name)}">${this._logo(r.logo)}${esc(r.short || r.name)}${score}</td>
          <td>${r.played}</td>${details}
          <td>${r.goal_difference > 0 ? "+" : ""}${r.goal_difference}</td>
          <td class="points">${r.points}</td>
        </tr>`;
    }

    _render() {
      if (!this._hass || !this._config) return;
      const t = this._t();
      const st = this._state();
      let body;
      if (!st) {
        body = `<div class="warn">${esc(t.missing)}: ${esc(this._config.entity)}</div>`;
      } else {
        const a = st.attributes || {};
        const comp = a.competition || {};
        const rows = a.table || [];
        const name = this._config.name || comp.name || "";
        const logoUrl = this._leagueLogo(comp);
        const logo = logoUrl
          ? `<div class="logo"><img src="${esc(logoUrl)}" alt="" referrerpolicy="no-referrer" onerror="this.parentNode.style.display='none'"></div>`
          : "";
        const sub = a.live ? `<div class="sub live">${esc(t.live)}</div>` : `<div class="sub">${esc(t.title)}</div>`;
        const head = `<div class="head">${logo}<div class="titles"><div class="title">${esc(name)}</div>${sub}</div></div>`;
        const c = t.cols;
        const details = this._config.details ? `<th>${c.won}</th><th>${c.draw}</th><th>${c.lost}</th><th>${c.goals}</th>` : "";
        const list = rows.length
          ? `<table><tr><th>#</th><th class="team">${c.team}</th><th>${c.played}</th>${details}<th>${c.diff}</th><th>${c.points}</th></tr>${rows
              .map((r) => this._row(r))
              .join("")}</table>`
          : `<div class="empty">${esc(t.none)}</div>`;
        body = head + list;
      }
      this.shadowRoot.innerHTML = `<style>${CSS}</style><ha-card>${body}</ha-card>`;
    }
  }

  if (!customElements.get("ligatracker-table-card")) {
    customElements.define("ligatracker-table-card", LigaTrackerTableCard);
  }

  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "ligatracker-table-card",
    name: "HA Liga Tracker Tabellenkarte",
    description: "Komplette Tabelle einer Liga, live während der Spiele, mit hervorgehobenen Mannschaften",
    preview: true,
  });
  console.info(`%c LIGATRACKER-TABLE-CARD %c v${VERSION}`, "color:white;background:#1b5e20", "");
})();

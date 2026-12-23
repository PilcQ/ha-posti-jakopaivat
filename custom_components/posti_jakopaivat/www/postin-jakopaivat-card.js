/* Postin jakopäivät card, bundled with the Postin jakopäivät integration. */
const DOMAIN = "posti_jakopaivat";
const CARD = "postin-jakopaivat-card";
const VIEWS = ["calendar", "list", "both"];
const DAY_MS = 86400000;

const TEXTS = {
  fi: {
    title: "Postin jakopäivät", next: "Seuraava jakopäivä", today: "Tänään", tomorrow: "Huomenna", inDays: (n) => `${n} päivän päästä`,
    unknown: "Jakopäiviä ei ole tiedossa", unavailable: "Tietoja ei saatavilla", missing: "Lisää ensin Postin jakopäivät -integraatio tai valitse sensori.", delivery: "posti jaetaan", noDelivery: "ei jakoa",
    form: { entity: "Jakopäiväsensori", title: "Otsikko", view: "Näkymä", max_days: "Listan päivien enimmäismäärä" },
    helper: { entity: "Tyhjänä kortti löytää sensorin itse. Valitse sensori, jos käytössä on useita postinumeroita." },
    views: { calendar: "Kalenteri", list: "Lista", both: "Kalenteri ja lista" },
  },
  sv: {
    title: "Postens utdelningsdagar", next: "Nästa utdelningsdag", today: "I dag", tomorrow: "I morgon", inDays: (n) => `Om ${n} dagar`,
    unknown: "Inga kända utdelningsdagar", unavailable: "Data är inte tillgängliga", missing: "Lägg först till integrationen Postin jakopäivät eller välj en sensor.", delivery: "post delas ut", noDelivery: "ingen utdelning",
    form: { entity: "Sensor för utdelningsdagar", title: "Rubrik", view: "Vy", max_days: "Högsta antal dagar i listan" },
    helper: { entity: "Lämna tomt för att hitta sensorn automatiskt. Välj en sensor om du har flera postnummer." },
    views: { calendar: "Kalender", list: "Lista", both: "Kalender och lista" },
  },
  en: {
    title: "Mail delivery days", next: "Next delivery day", today: "Today", tomorrow: "Tomorrow", inDays: (n) => `In ${n} days`,
    unknown: "No known delivery days", unavailable: "Data unavailable", missing: "Add the Postin jakopäivät integration first, or choose a sensor.", delivery: "mail is delivered", noDelivery: "no delivery",
    form: { entity: "Delivery day sensor", title: "Title", view: "View", max_days: "Maximum number of days in the list" },
    helper: { entity: "Leave empty to find the sensor automatically. Choose one if you have several postal codes." },
    views: { calendar: "Calendar", list: "List", both: "Calendar and list" },
  },
};

const language = (hass) => hass?.locale?.language || hass?.language || "fi";
const textsFor = (hass) => TEXTS[language(hass).slice(0, 2)] || TEXTS.en;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

// Days are handled as UTC midnights, so daylight saving time cannot shift them.
function parseDay(iso) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
  return match ? Date.UTC(+match[1], +match[2] - 1, +match[3]) : null;
}

// "Today" is the day at home, the same as in the integration's sensors, wherever the browser is.
function todayAtHome(hass) {
  const parts = new Intl.DateTimeFormat("en", {
    timeZone: hass.config?.time_zone, year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(new Date());
  const value = (type) => parts.find((part) => part.type === type).value;
  return parseDay(`${value("year")}-${value("month")}-${value("day")}`);
}

// Date in the format chosen in the user's Home Assistant profile, like the frontend does.
function formatDate(day, locale, withYear = true) {
  const format = locale?.date_format || "language";
  const lang = format === "system" ? undefined : locale?.language || "fi";
  const options = { month: "numeric", day: "numeric", timeZone: "UTC" };
  if (withYear) options.year = "numeric";
  const formatter = new Intl.DateTimeFormat(lang, options);
  if (!["DMY", "MDY", "YMD"].includes(format)) return formatter.format(day);
  const parts = formatter.formatToParts(day);
  const value = (type) => parts.find((part) => part.type === type)?.value;
  const separator = parts.find((part) => part.type === "literal")?.value ?? ".";
  const order = { DMY: ["day", "month", "year"], MDY: ["month", "day", "year"], YMD: ["year", "month", "day"] }[format];
  const text = order.map(value).filter(Boolean).join(separator);
  // Finnish writes a day and month without a year as 28.12. with a full stop at the end.
  return !withYear && separator === "." ? `${text}.` : text;
}

function weekday(day, locale, style) {
  const text = new Intl.DateTimeFormat(locale?.language || "fi", { weekday: style, timeZone: "UTC" }).format(day);
  return text.charAt(0).toLocaleUpperCase(locale?.language || "fi") + text.slice(1);
}

// 0 = Sunday, from the user's profile.
function firstWeekday(locale) {
  const days = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
  const chosen = days.indexOf(locale?.first_weekday);
  if (chosen >= 0) return chosen;
  try {
    const info = new Intl.Locale(locale?.language || "fi");
    return ((info.getWeekInfo?.() ?? info.weekInfo)?.firstDay ?? 1) % 7;
  } catch {
    return 1;
  }
}

class PostinJakopaivatCard extends HTMLElement {
  setConfig(config) {
    const view = config?.view ?? "calendar";
    if (!VIEWS.includes(view)) throw new Error(`view must be one of: ${VIEWS.join(", ")}`);
    this._config = { ...config, view };
    this._lastKey = undefined;
    if (this._hass) this.hass = this._hass;
  }

  static getStubConfig() {
    return {};
  }

  static getConfigForm() {
    const t = textsFor(document.querySelector("home-assistant")?.hass);
    return {
      schema: [
        { name: "entity", selector: { entity: { filter: { integration: DOMAIN, device_class: "date" } } } },
        { name: "title", selector: { text: {} } },
        { name: "view", default: "calendar", selector: { select: { mode: "dropdown", options: VIEWS.map((value) => ({ value, label: t.views[value] })) } } },
        { name: "max_days", selector: { number: { min: 1, max: 14, mode: "box" } } },
      ],
      computeLabel: (schema) => t.form[schema.name],
      computeHelper: (schema) => t.helper[schema.name],
    };
  }

  getCardSize() {
    return { calendar: 4, list: 4, both: 7 }[this._config?.view] ?? 4;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4 };
  }

  _entityId(hass) {
    if (this._config.entity) return this._config.entity;
    return Object.values(hass.entities || {})
      .filter((e) => e.platform === DOMAIN && hass.states[e.entity_id]?.attributes.device_class === "date")
      .map((e) => e.entity_id)
      .sort()[0];
  }

  _relative(day, today, t) {
    const days = Math.round((day - today) / DAY_MS);
    return days === 0 ? t.today : days === 1 ? t.tomorrow : t.inDays(days);
  }

  _hero(dates, today, hass, t) {
    const day = dates[0];
    const days = Math.round((day - today) / DAY_MS);
    const main = days < 2 ? this._relative(day, today, t) : weekday(day, hass.locale, "long");
    const detail = days < 2 ? `${weekday(day, hass.locale, "long")} ${formatDate(day, hass.locale)}` : `${formatDate(day, hass.locale)} · ${this._relative(day, today, t)}`;
    return `<div class="hero" role="button" tabindex="0">
      <div class="badge${days === 0 ? " now" : ""}"><ha-icon icon="${days === 0 ? "mdi:mailbox-up" : "mdi:mailbox"}"></ha-icon></div>
      <div><div class="label">${escapeHtml(t.next)}</div><div class="main">${escapeHtml(main)}</div><div class="label">${escapeHtml(detail)}</div></div>
    </div>`;
  }

  _calendar(dates, today, hass, t) {
    const delivery = new Set(dates);
    const offset = (new Date(today).getUTCDay() - firstWeekday(hass.locale) + 7) % 7;
    const start = today - offset * DAY_MS;
    const last = dates[dates.length - 1];
    const weeks = Math.floor((last - start) / DAY_MS / 7) + 1;
    let cells = "";
    for (let i = 0; i < 7; i += 1) cells += `<div class="wd" aria-hidden="true">${escapeHtml(weekday(start + i * DAY_MS, hass.locale, "short"))}</div>`;
    for (let i = 0; i < weeks * 7; i += 1) {
      const day = start + i * DAY_MS;
      const known = day >= today && day <= last;
      const classes = ["day", delivery.has(day) && "mail", day === today && "today", !known && "dim"].filter(Boolean).join(" ");
      const label = `${weekday(day, hass.locale, "long")} ${formatDate(day, hass.locale)}${known ? `: ${delivery.has(day) ? t.delivery : t.noDelivery}` : ""}`;
      cells += `<div class="${classes}" role="img" title="${escapeHtml(label)}" aria-label="${escapeHtml(label)}">${new Date(day).getUTCDate()}</div>`;
    }
    return `<div class="grid">${cells}</div>`;
  }

  _list(dates, today, hass, t) {
    const max = Number(this._config.max_days) || dates.length;
    return `<div class="list">${dates.slice(0, max).map((day) => {
      const soon = day - today <= DAY_MS;
      return `<div class="item${soon ? " soon" : ""}"><span>${escapeHtml(formatDate(day, hass.locale))} - ${escapeHtml(weekday(day, hass.locale, "long"))}</span><span class="label">${escapeHtml(this._relative(day, today, t))}</span></div>`;
    }).join("")}</div>`;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._config) return;
    const t = textsFor(hass);
    const id = this._entityId(hass);
    const state = id && hass.states[id];
    const today = todayAtHome(hass);
    const key = JSON.stringify([id, state?.state, state?.attributes?.delivery_dates, hass.locale, today]);
    if (key === this._lastKey) return;
    this._lastKey = key;

    const dates = (state?.attributes?.delivery_dates || []).map(parseDay).filter((day) => day !== null && day >= today);
    const view = this._config.view;
    let body;
    if (!state) body = `<div class="empty">${escapeHtml(t.missing)}</div>`;
    else if (state.state === "unavailable") body = `<div class="empty">${escapeHtml(t.unavailable)}</div>`;
    else if (!dates.length) body = `<div class="empty">${escapeHtml(t.unknown)}</div>`;
    else {
      body = view === "list" ? "" : this._hero(dates, today, hass, t) + this._calendar(dates, today, hass, t);
      if (view !== "calendar") body += this._list(dates, today, hass, t);
    }
    const title = this._config.title ?? t.title;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; height: 100%; }
        ha-card { padding: 16px; box-sizing: border-box; height: 100%; }
        h2 { display: flex; align-items: center; gap: 8px; margin: 0 0 12px; font-size: 1.3em; font-weight: 500; line-height: 1.3; }
        h2 ha-icon { color: var(--primary-color); }
        .label { color: var(--secondary-text-color); font-size: 0.9em; }
        .empty { color: var(--secondary-text-color); }
        .hero { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; cursor: pointer; border-radius: 8px; }
        .hero:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 4px; }
        .badge { display: grid; place-items: center; flex: none; width: 48px; height: 48px; border-radius: 50%; color: var(--primary-color); background: var(--secondary-background-color); }
        .badge.now { color: var(--text-primary-color, #fff); background: var(--primary-color); }
        .main { font-size: 1.5em; font-weight: 500; line-height: 1.25; }
        .grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; text-align: center; }
        .wd { color: var(--secondary-text-color); font-size: 0.8em; padding-bottom: 2px; }
        .day { display: grid; place-items: center; height: 34px; border-radius: 8px; box-sizing: border-box; border: 2px solid transparent; }
        .day.mail { color: var(--text-primary-color, #fff); background: var(--primary-color); font-weight: 600; }
        .day.today { border-color: var(--primary-text-color); }
        .day.dim { opacity: 0.35; }
        .hero ~ .list { margin-top: 14px; }
        .item { display: flex; justify-content: space-between; gap: 12px; padding: 5px 0; }
        .item + .item { border-top: 1px solid var(--divider-color); }
        .item.soon { font-weight: 600; }
      </style>
      <ha-card>
        ${title ? `<h2>${body.includes("hero") ? "" : '<ha-icon icon="mdi:mailbox"></ha-icon>'}<span>${escapeHtml(title)}</span></h2>` : ""}
        ${body}
      </ha-card>`;
    const hero = this.shadowRoot.querySelector(".hero");
    const moreInfo = () => this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: id } }));
    hero?.addEventListener("click", moreInfo);
    hero?.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      moreInfo();
    });
  }
}

if (!customElements.get(CARD)) {
  customElements.define(CARD, PostinJakopaivatCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD,
    name: "Postin jakopäivät",
    description: "Postin seuraavat jakopäivät / Posti mail delivery days",
    preview: true,
    documentationURL: "https://github.com/PilcQ/ha-posti-jakopaivat",
    getEntitySuggestion: (hass, entityId) =>
      hass.entities?.[entityId]?.platform === DOMAIN && hass.states[entityId]?.attributes.device_class === "date"
        ? { config: { type: `custom:${CARD}`, entity: entityId } }
        : null,
  });
}

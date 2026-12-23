/* Postin jakopäivät card, bundled with the Postin jakopäivät integration. */
const DOMAIN = "posti_jakopaivat";
const CARD = "postin-jakopaivat-card";
const VIEWS = ["calendar", "list", "both"];
// Without the option the format comes from the user's Home Assistant profile.
const DATE_FORMATS = ["D.M.YYYY", "DD.MM.YYYY", "DD/MM/YYYY", "YYYY-MM-DD"];
const DAY_MS = 86400000;

// In display order: what needs action comes first.
const PARCEL_ICONS = {
  ready_for_pickup: "mdi:package-down",
  out_for_delivery: "mdi:truck-delivery",
  in_transit: "mdi:truck-fast",
  registered: "mdi:package-variant-closed",
  unknown: "mdi:package-variant-closed",
  returned: "mdi:keyboard-return",
  delivered: "mdi:package-check",
};
const PARCEL_ORDER = Object.keys(PARCEL_ICONS);

const TEXTS = {
  fi: {
    title: "Postin jakopäivät", next: "Seuraava jakopäivä", today: "Tänään", tomorrow: "Huomenna", inDays: (n) => `${n} päivän päästä`,
    unknown: "Jakopäiviä ei ole tiedossa", unavailable: "Tietoja ei saatavilla", missing: "Lisää ensin Postin jakopäivät -integraatio tai valitse sensori.", delivery: "posti jaetaan", noDelivery: "ei jakoa",
    form: { entity: "Jakopäiväsensori", title: "Otsikko", view: "Näkymä", max_days: "Listan päivien enimmäismäärä", date_format: "Päivämäärän muoto", show_weekday: "Näytä viikonpäivä", parcels: "Näytä paketit", show_delivered: "Näytä toimitetut paketit" },
    helper: { entity: "Tyhjänä kortti löytää sensorin itse. Valitse sensori, jos käytössä on useita postinumeroita.", parcels: "Ota pakettien seuranta ensin käyttöön integraation asetuksista." },
    add: "Lisää paketti", code: "Seurantakoodi", contents: "Mitä paketissa on (valinnainen)", save: "Seuraa", cancel: "Peruuta", remove: "Lopeta seuranta", confirmRemove: "Lopeta?",
    addFailed: "Lisääminen ei onnistunut. Tarkista seurantakoodi.", removeFailed: "Poistaminen ei onnistunut.", open: "Avaa Postin seurannassa",
    pickupBy: "Noudettava viimeistään", tooMany: "Seurattavia paketteja on jo enimmäismäärä.", stale: "Tietoja ei saatu päivitettyä",
    statuses: { ready_for_pickup: "Noudettavissa", out_for_delivery: "Jakelussa", in_transit: "Kuljetuksessa", registered: "Lähettäjä ilmoittanut", unknown: "Ei vielä seurantatietoja", returned: "Palautettu lähettäjälle", delivered: "Toimitettu" },
    views: { calendar: "Kalenteri", list: "Lista", both: "Kalenteri ja lista" },
    profileFormat: "Home Assistant -profiilin mukaan",
  },
  sv: {
    title: "Postens utdelningsdagar", next: "Nästa utdelningsdag", today: "I dag", tomorrow: "I morgon", inDays: (n) => `Om ${n} dagar`,
    unknown: "Inga kända utdelningsdagar", unavailable: "Data är inte tillgängliga", missing: "Lägg först till integrationen Postin jakopäivät eller välj en sensor.", delivery: "post delas ut", noDelivery: "ingen utdelning",
    form: { entity: "Sensor för utdelningsdagar", title: "Rubrik", view: "Vy", max_days: "Högsta antal dagar i listan", date_format: "Datumformat", show_weekday: "Visa veckodag", parcels: "Visa paket", show_delivered: "Visa levererade paket" },
    helper: { entity: "Lämna tomt för att hitta sensorn automatiskt. Välj en sensor om du har flera postnummer.", parcels: "Aktivera först paketspårning i integrationens inställningar." },
    add: "Lägg till paket", code: "Spårningskod", contents: "Vad paketet innehåller (valfritt)", save: "Följ", cancel: "Avbryt", remove: "Sluta följa", confirmRemove: "Sluta?",
    addFailed: "Det gick inte att lägga till. Kontrollera spårningskoden.", removeFailed: "Det gick inte att ta bort.", open: "Öppna i Postis spårning",
    pickupBy: "Hämtas senast", tooMany: "Du följer redan det högsta antalet paket.", stale: "Uppgifterna kunde inte uppdateras",
    statuses: { ready_for_pickup: "Kan hämtas", out_for_delivery: "Under utdelning", in_transit: "Under transport", registered: "Anmält av avsändaren", unknown: "Inga spårningsuppgifter ännu", returned: "Returnerat till avsändaren", delivered: "Levererat" },
    views: { calendar: "Kalender", list: "Lista", both: "Kalender och lista" },
    profileFormat: "Enligt Home Assistant-profilen",
  },
  en: {
    title: "Mail delivery days", next: "Next delivery day", today: "Today", tomorrow: "Tomorrow", inDays: (n) => `In ${n} days`,
    unknown: "No known delivery days", unavailable: "Data unavailable", missing: "Add the Postin jakopäivät integration first, or choose a sensor.", delivery: "mail is delivered", noDelivery: "no delivery",
    form: { entity: "Delivery day sensor", title: "Title", view: "View", max_days: "Maximum number of days in the list", date_format: "Date format", show_weekday: "Show the weekday", parcels: "Show parcels", show_delivered: "Show delivered parcels" },
    helper: { entity: "Leave empty to find the sensor automatically. Choose one if you have several postal codes.", parcels: "Turn on parcel tracking first in the options of the integration." },
    add: "Add a parcel", code: "Tracking code", contents: "What is in it (optional)", save: "Track", cancel: "Cancel", remove: "Stop tracking", confirmRemove: "Stop?",
    addFailed: "Could not add the parcel. Check the tracking code.", removeFailed: "Could not remove the parcel.", open: "Open in Posti tracking",
    pickupBy: "Pick up by", tooMany: "You already track the maximum number of parcels.", stale: "Could not update the data",
    statuses: { ready_for_pickup: "Ready for pickup", out_for_delivery: "Out for delivery", in_transit: "In transit", registered: "Announced by the sender", unknown: "No tracking data yet", returned: "Returned to the sender", delivered: "Delivered" },
    views: { calendar: "Calendar", list: "List", both: "Calendar and list" },
    profileFormat: "From the Home Assistant profile",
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

function formatFixed(day, format) {
  const [year, month, date] = new Date(day).toISOString().slice(0, 10).split("-");
  const values = { YYYY: year, MM: month, M: +month, DD: date, D: +date };
  return format.replace(/YYYY|MM?|DD?/g, (token) => values[token]);
}

// Date in the format chosen in the card, or else in the user's Home Assistant profile, like the frontend does.
function formatDate(day, locale, withYear = true) {
  if (locale?.card_date_format) return formatFixed(day, locale.card_date_format);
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

// A moment in the user's own date, time and time zone settings.
function formatMoment(iso, hass) {
  const moment = new Date(iso || NaN);
  if (Number.isNaN(moment.getTime())) return "";
  const timeZone = hass.locale?.time_zone === "server" ? hass.config?.time_zone : undefined;
  const parts = new Intl.DateTimeFormat("en", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(moment);
  const value = (type) => parts.find((part) => part.type === type).value;
  const day = parseDay(`${value("year")}-${value("month")}-${value("day")}`);
  const options = { timeZone, hour: "numeric", minute: "2-digit" };
  const format = hass.locale?.time_format;
  if (format === "12") options.hour12 = true;
  if (format === "24") options.hourCycle = "h23";
  const time = new Intl.DateTimeFormat(format === "system" ? undefined : language(hass), options).format(moment);
  return `${formatDate(day, hass.locale)} ${time}`;
}

class PostinJakopaivatCard extends HTMLElement {
  setConfig(config) {
    const view = config?.view ?? "calendar";
    if (!VIEWS.includes(view)) throw new Error(`view must be one of: ${VIEWS.join(", ")}`);
    const format = config?.date_format ?? "profile";
    if (format !== "profile" && !DATE_FORMATS.includes(format)) throw new Error(`date_format must be one of: profile, ${DATE_FORMATS.join(", ")}`);
    this._config = { ...config, view };
    this._form ??= { open: false, code: "", contents: "", busy: false, error: "" };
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
        { name: "date_format", default: "profile", selector: { select: { mode: "dropdown", options: [
          { value: "profile", label: t.profileFormat },
          ...DATE_FORMATS.map((value) => ({ value, label: `${formatFixed(Date.UTC(2027, 0, 4), value)} (${value})` })),
        ] } } },
        { name: "show_weekday", default: true, selector: { boolean: {} } },
        { name: "parcels", default: true, selector: { boolean: {} } },
        { name: "show_delivered", default: true, selector: { boolean: {} } },
      ],
      computeLabel: (schema) => t.form[schema.name],
      computeHelper: (schema) => t.helper[schema.name],
    };
  }

  disconnectedCallback() {
    clearTimeout(this._removeTimer);
    this._removing = undefined;
  }

  getCardSize() {
    return ({ calendar: 4, list: 4, both: 7 }[this._config?.view] ?? 4) + (this._parcelCount || 0);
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
    const date = formatDate(day, hass.locale);
    const relative = this._relative(day, today, t);
    const name = this._config.show_weekday === false ? "" : weekday(day, hass.locale, "long");
    const main = days < 2 ? relative : name || date;
    const detail = days < 2 ? `${name} ${date}`.trim() : name ? `${date} · ${relative}` : relative;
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
      const name = this._config.show_weekday === false ? "" : ` - ${weekday(day, hass.locale, "long")}`;
      return `<div class="item${soon ? " soon" : ""}"><span>${escapeHtml(formatDate(day, hass.locale) + name)}</span><span class="label">${escapeHtml(this._relative(day, today, t))}</span></div>`;
    }).join("")}</div>`;
  }

  // The parcel sensor exists only when parcel tracking is on in the integration's options.
  _parcels(hass) {
    if (this._config.parcels === false) return null;
    const device = hass.entities?.[this._entityId(hass)]?.device_id;
    const sensors = Object.values(hass.entities || {})
      .filter((e) => e.platform === DOMAIN && Array.isArray(hass.states[e.entity_id]?.attributes.parcels))
      .sort((a, b) => (b.device_id === device) - (a.device_id === device) || a.entity_id.localeCompare(b.entity_id));
    if (!sensors.length) return null;
    const id = sensors[0].entity_id;
    const { parcels, update_ok: updateOk } = hass.states[id].attributes;
    const order = (parcel) => PARCEL_ORDER.indexOf(PARCEL_ICONS[parcel.status] ? parcel.status : "unknown");
    return {
      id,
      stale: updateOk === false,
      parcels: parcels
        .filter((parcel) => parcel.status !== "delivered" || this._config.show_delivered !== false)
        .sort((a, b) => order(a) - order(b) || String(b.updated || "").localeCompare(String(a.updated || ""))),
    };
  }

  _parcelHtml(parcel, hass, t) {
    const status = PARCEL_ICONS[parcel.status] ? parcel.status : "unknown";
    const code = parcel.tracking_code;
    const name = parcel.name || code;
    // Posti's own text tells where a parcel is also when its phase is not known.
    const label = status === "unknown" && parcel.description ? parcel.description : t.statuses[status];
    const until = parseDay(String(parcel.pickup_until || "").slice(0, 10));
    const lines = status === "ready_for_pickup"
      ? [[parcel.pickup_point, parcel.pickup_address].filter(Boolean).join(", "), until !== null && `${t.pickupBy} ${formatDate(until, hass.locale)}`]
      : [[parcel.description !== label && parcel.description, parcel.city].filter(Boolean).join(", ")];
    lines.push([formatMoment(parcel.updated, hass), parcel.name && code].filter(Boolean).join(" · "));
    const asking = this._removing === code;
    const url = /^https:\/\//.test(parcel.url || "") ? parcel.url : "";
    return `<div class="parcel ${status}">
      <ha-icon icon="${PARCEL_ICONS[status]}"></ha-icon>
      <a class="p-main" ${url ? `href="${escapeHtml(url)}"` : ""} target="_blank" rel="noreferrer" title="${escapeHtml(t.open)}">
        <span class="p-name">${escapeHtml(name)}</span><span class="p-status">${escapeHtml(label)}</span>
        ${lines.filter(Boolean).map((line) => `<span class="label">${escapeHtml(line)}</span>`).join("")}
      </a>
      <button class="${asking ? "text danger" : "icon"} remove" data-code="${escapeHtml(code)}" title="${escapeHtml(t.remove)}" aria-label="${escapeHtml(`${t.remove}: ${name}`)}">${asking ? escapeHtml(t.confirmRemove) : '<ha-icon icon="mdi:close"></ha-icon>'}</button>
    </div>`;
  }

  _parcelsHtml(data, hass, t) {
    if (!data) return "";
    const form = this._form;
    const formHtml = form.open ? `<form class="add">
        <input name="code" aria-label="${escapeHtml(t.code)}" placeholder="${escapeHtml(t.code)}" value="${escapeHtml(form.code)}" maxlength="60" autocomplete="off" autocapitalize="characters" spellcheck="false" required>
        <input name="contents" aria-label="${escapeHtml(t.contents)}" placeholder="${escapeHtml(t.contents)}" value="${escapeHtml(form.contents)}" maxlength="100" autocomplete="off">
        <div class="actions"><button type="button" class="text cancel">${escapeHtml(t.cancel)}</button><button type="submit" class="text primary"${form.busy ? " disabled" : ""}>${escapeHtml(t.save)}</button></div>
      </form>` : "";
    const error = form.error ? `<div class="error" role="alert">${escapeHtml(form.error)}</div>` : "";
    const stale = data.stale && data.parcels.length ? `<div class="label">${escapeHtml(t.stale)}</div>` : "";
    const rows = data.parcels.map((parcel) => this._parcelHtml(parcel, hass, t)).join("");
    const content = formHtml + error + stale + rows;
    // Without parcels only the button in the corner shows.
    return content && `<div class="parcels">${content}</div>`;
  }

  _render() {
    this._lastKey = undefined;
    if (this._hass) this.hass = this._hass;
  }

  async _callParcelService(service, data, errorText) {
    const form = this._form;
    if (form.busy) return false;
    form.busy = true;
    form.error = "";
    this._render();
    try {
      await this._hass.callService(DOMAIN, service, { entity_id: this._parcels(this._hass)?.id, ...data });
      return true;
    } catch (err) {
      form.error = err?.translation_key === "too_many_parcels" ? textsFor(this._hass).tooMany : errorText;
      return false;
    } finally {
      form.busy = false;
      this._render();
    }
  }

  _bindParcels(t) {
    const root = this.shadowRoot;
    const form = this._form;
    root.querySelector(".toggle-add")?.addEventListener("click", () => {
      Object.assign(form, { open: !form.open, error: "" });
      this._render();
      root.querySelector('input[name="code"]')?.focus();
    });
    root.querySelector(".cancel")?.addEventListener("click", () => {
      Object.assign(form, { open: false, code: "", contents: "", error: "" });
      this._render();
    });
    for (const input of root.querySelectorAll(".add input")) {
      input.addEventListener("input", () => { form[input.name] = input.value; });
      // Home Assistant has single-letter keyboard shortcuts.
      input.addEventListener("keydown", (event) => event.stopPropagation());
    }
    root.querySelector(".add")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const code = form.code.replace(/\s+/g, "").toUpperCase();
      if (!code) return;
      const contents = form.contents.trim();
      const data = { tracking_code: code, ...(contents && { name: contents }) };
      if (await this._callParcelService("track_parcel", data, t.addFailed)) {
        Object.assign(form, { open: false, code: "", contents: "" });
        this._render();
      }
    });
    for (const button of root.querySelectorAll(".remove")) {
      button.addEventListener("click", async () => {
        const { code } = button.dataset;
        clearTimeout(this._removeTimer);
        if (this._removing === code) {
          this._removing = undefined;
          await this._callParcelService("untrack_parcel", { tracking_code: code }, t.removeFailed);
          return;
        }
        // The first press asks, the second one within five seconds removes.
        this._removing = code;
        this._removeTimer = setTimeout(() => { this._removing = undefined; this._render(); }, 5000);
        this._render();
      });
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._config) return;
    const format = this._config.date_format;
    if (format && format !== "profile") hass = { ...hass, locale: { ...hass.locale, card_date_format: format } };
    const t = textsFor(hass);
    const id = this._entityId(hass);
    const state = id && hass.states[id];
    const today = todayAtHome(hass);
    const parcelData = this._parcels(hass);
    this._parcelCount = parcelData?.parcels.length ?? 0;
    const key = JSON.stringify([id, state?.state, state?.attributes?.delivery_dates, hass.locale, today, parcelData]);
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
    const focused = this.shadowRoot.activeElement;
    const focus = focused?.name && { name: focused.name, start: focused.selectionStart, end: focused.selectionEnd };
    const addButton = parcelData ? `<button class="icon toggle-add" title="${escapeHtml(t.add)}" aria-label="${escapeHtml(t.add)}" aria-expanded="${this._form.open}"><ha-icon icon="mdi:package-variant-plus"></ha-icon></button>` : "";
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
        .title { flex: 1; min-width: 0; }
        button { font: inherit; border: 0; background: none; color: var(--secondary-text-color); cursor: pointer; border-radius: 8px; }
        button:focus-visible, a:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        button.icon { display: grid; place-items: center; flex: none; width: 40px; height: 40px; margin: -8px -8px -8px 0; border-radius: 50%; }
        button.toggle-add { color: var(--primary-color); }
        button.text { flex: none; min-height: 40px; padding: 0 14px; font-size: 14px; font-weight: 500; color: var(--primary-color); }
        button.primary { color: var(--text-primary-color, #fff); background: var(--primary-color); }
        button.danger { color: var(--error-color, #db4437); }
        button:disabled { opacity: 0.5; cursor: default; }
        .parcels { margin-bottom: 14px; padding-bottom: 10px; border-bottom: 1px solid var(--divider-color); }
        .parcel { display: flex; align-items: center; gap: 12px; min-height: 48px; }
        .parcel > ha-icon { flex: none; color: var(--primary-color); }
        .parcel.delivered > ha-icon, .parcel.returned > ha-icon, .parcel.unknown > ha-icon { color: var(--secondary-text-color); }
        .parcel button.icon { margin: 0 -8px 0 0; }
        .parcels a.p-main { display: flex; flex-direction: column; flex: 1; min-width: 0; padding: 4px 0; color: inherit; text-decoration: none; }
        .p-main span { overflow-wrap: anywhere; }
        .p-name { font-weight: 500; }
        .parcel.ready_for_pickup .p-status { color: var(--primary-color); font-weight: 600; }
        .add { display: flex; flex-direction: column; gap: 8px; margin-bottom: 8px; }
        .add input { font: inherit; font-size: 16px; min-height: 44px; padding: 0 12px; box-sizing: border-box; width: 100%; color: var(--primary-text-color); background: var(--secondary-background-color); border: 1px solid var(--divider-color); border-radius: 8px; }
        .actions { display: flex; justify-content: flex-end; gap: 8px; }
        .error { color: var(--error-color, #db4437); margin-bottom: 8px; }
      </style>
      <ha-card>
        ${title || addButton ? `<h2>${body.includes('class="hero"') || !title ? "" : '<ha-icon icon="mdi:mailbox"></ha-icon>'}<span class="title">${escapeHtml(title)}</span>${addButton}</h2>` : ""}
        ${this._parcelsHtml(parcelData, hass, t)}
        ${body}
      </ha-card>`;
    if (focus) {
      const input = this.shadowRoot.querySelector(`input[name="${focus.name}"]`);
      input?.focus();
      input?.setSelectionRange(focus.start, focus.end);
    }
    this._bindParcels(t);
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

const registerCard = () => {
  if (customElements.get(CARD)) return;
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
};

// Home Assistant swaps window.customElements for its own registry while it starts, and a
// card defined before that is lost ("Custom element doesn't exist"). So wait for the app.
if (document.querySelector("home-assistant") && !customElements.get("home-assistant")) {
  customElements.whenDefined("home-assistant").then(registerCard);
} else {
  registerCard();
}

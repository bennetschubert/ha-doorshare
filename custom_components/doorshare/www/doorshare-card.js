/**
 * DoorShare Lovelace Dashboard Card (zero-build, native HA theme & visual editor).
 */
const ALLOWED_DOMAINS = new Set(["lock", "button", "cover", "script", "switch"]);

const CARD_STRINGS = {
  en: {
    doors: "Doors",
    no_doors: "No door entities available.",
    duration: "Duration",
    dur_15m: "15 minutes",
    dur_1h: "1 hour",
    dur_today: "Today",
    dur_weekend: "Weekend",
    dur_permanent: "Permanent",
    dur_custom: "Custom date / time…",
    valid_from: "Valid from (optional)",
    valid_until: "Valid until",
    label: "Guest label (optional)",
    label_ph: "e.g. DHL, Sarah",
    note: "Guest note (optional)",
    note_ph: "e.g. Push firmly — 3rd floor left",
    require_pin: "Require PIN",
    pin: "Initial PIN (optional, 4–6 digits)",
    pin_ph: "Leave empty for guest to choose",
    create_btn: "Create Link",
    creating_btn: "Creating…",
    err_select_door: "Select at least one door.",
    err_select_expiry: "Select an expiration date and time.",
    share_btn: "Share…",
    share_short: "Share",
    copy_btn: "Copy Link",
    copied: "Copied!",
    close_btn: "Close",
    active_links: "Active links ({count})",
    no_active_links: "No active links.",
    uses: "{count} uses",
    status_active: "Active",
    status_scheduled: "Scheduled",
    status_disabled: "Disabled",
    no_pin: "No PIN",
    pin_pending: "PIN pending",
    pin_set: "PIN",
    pause_btn: "Pause",
    enable_btn: "Enable",
    delete_btn: "Delete",
    confirm_revoke: "Revoke link \"{label}\"?",
    ed_title: "Card title (optional)",
    ed_doors: "Doors to show (optional filter)",
    ed_display: "Visible sections",
    ed_disp_both: "New link form & active links",
    ed_disp_create: "New link form only",
    ed_disp_links: "Active links only",
    ed_sec_create: "New Link Form",
    ed_sec_links: "Active Links",
    ed_default_dur: "Default duration",
    ed_show_note: "Show guest note input",
    ed_show_pin: "Show PIN options",
    ed_default_pin: "Require PIN by default",
    ed_show_all: "Show all active links (ignore door filter)",
    ed_allow_toggle: "Allow pausing/enabling links",
    ed_allow_revoke: "Allow deleting links",
  },
  de: {
    doors: "Türen",
    no_doors: "Keine Tür-Entitäten verfügbar.",
    duration: "Gültigkeit",
    dur_15m: "15 Minuten",
    dur_1h: "1 Stunde",
    dur_today: "Heute",
    dur_weekend: "Wochenende",
    dur_permanent: "Dauerhaft",
    dur_custom: "Benutzerdefinierter Zeitraum…",
    valid_from: "Gültig ab (optional)",
    valid_until: "Gültig bis",
    label: "Gast-Bezeichnung (optional)",
    label_ph: "z. B. DHL, Sarah",
    note: "Hinweis für den Gast (optional)",
    note_ph: "z. B. Kräftig drücken — 3. OG links",
    require_pin: "PIN erforderlich",
    pin: "Start-PIN (optional, 4–6 Ziffern)",
    pin_ph: "Leer lassen, Gast wählt selbst",
    create_btn: "Link erstellen",
    creating_btn: "Wird erstellt…",
    err_select_door: "Bitte mindestens eine Tür auswählen.",
    err_select_expiry: "Bitte ein Ablaufdatum angeben.",
    share_btn: "Teilen…",
    share_short: "Teilen",
    copy_btn: "Link kopieren",
    copied: "Kopiert!",
    close_btn: "Schließen",
    active_links: "Aktive Links ({count})",
    no_active_links: "Keine aktiven Links.",
    uses: "{count}× genutzt",
    status_active: "Aktiv",
    status_scheduled: "Geplant",
    status_disabled: "Deaktiviert",
    no_pin: "Ohne PIN",
    pin_pending: "PIN offen",
    pin_set: "PIN",
    pause_btn: "Pausieren",
    enable_btn: "Aktivieren",
    delete_btn: "Löschen",
    confirm_revoke: "Link \"{label}\" wirklich widerrufen?",
    ed_title: "Kartentitel (optional)",
    ed_doors: "Türen anzeigen (optionaler Filter)",
    ed_display: "Sichtbare Bereiche",
    ed_disp_both: "Neuer Link & aktive Links",
    ed_disp_create: "Nur neuer Link",
    ed_disp_links: "Nur aktive Links",
    ed_sec_create: "Neuer-Link-Formular",
    ed_sec_links: "Aktive Links",
    ed_default_dur: "Standard-Gültigkeit",
    ed_show_note: "Hinweisfeld anzeigen",
    ed_show_pin: "PIN-Optionen anzeigen",
    ed_default_pin: "PIN standardmäßig erforderlich",
    ed_show_all: "Alle aktiven Links anzeigen (Türfilter ignorieren)",
    ed_allow_toggle: "Pausieren/Aktivieren erlauben",
    ed_allow_revoke: "Löschen erlauben",
  },
  fr: {
    doors: "Portes",
    no_doors: "Aucune entité de porte disponible.",
    duration: "Durée",
    dur_15m: "15 minutes",
    dur_1h: "1 heure",
    dur_today: "Aujourd'hui",
    dur_weekend: "Week-end",
    dur_permanent: "Permanent",
    dur_custom: "Date / heure personnalisée…",
    valid_from: "Valide à partir du (facultatif)",
    valid_until: "Valide jusqu'au",
    label: "Nom de l'invité (facultatif)",
    label_ph: "ex. DHL, Sarah",
    note: "Note pour l'invité (facultatif)",
    note_ph: "ex. Poussez fort — 3e étage à gauche",
    require_pin: "Exiger un code PIN",
    pin: "Code PIN initial (facultatif, 4–6 chiffres)",
    pin_ph: "Laisser vide pour le libre choix",
    create_btn: "Créer le lien",
    creating_btn: "Création…",
    err_select_door: "Sélectionnez au moins une porte.",
    err_select_expiry: "Sélectionnez une date et heure d'expiration.",
    share_btn: "Partager…",
    share_short: "Partager",
    copy_btn: "Copier le lien",
    copied: "Copié !",
    close_btn: "Fermer",
    active_links: "Liens actifs ({count})",
    no_active_links: "Aucun lien actif.",
    uses: "{count} util.",
    status_active: "Actif",
    status_scheduled: "Planifié",
    status_disabled: "Désactivé",
    no_pin: "Sans PIN",
    pin_pending: "PIN en attente",
    pin_set: "PIN",
    pause_btn: "Pause",
    enable_btn: "Activer",
    delete_btn: "Supprimer",
    confirm_revoke: "Révoquer le lien \"{label}\" ?",
    ed_title: "Titre de la carte (facultatif)",
    ed_doors: "Portes à afficher (filtre facultatif)",
    ed_display: "Sections visibles",
    ed_disp_both: "Nouveau lien et liens actifs",
    ed_disp_create: "Nouveau lien uniquement",
    ed_disp_links: "Liens actifs uniquement",
    ed_sec_create: "Formulaire de création",
    ed_sec_links: "Liens actifs",
    ed_default_dur: "Durée par défaut",
    ed_show_note: "Afficher la note pour l'invité",
    ed_show_pin: "Afficher les options PIN",
    ed_default_pin: "Exiger un PIN par défaut",
    ed_show_all: "Afficher tous les liens actifs (ignorer le filtre)",
    ed_allow_toggle: "Autoriser la mise en pause/activation",
    ed_allow_revoke: "Autoriser la suppression",
  },
  es: {
    doors: "Puertas",
    no_doors: "No hay entidades de puerta disponibles.",
    duration: "Duración",
    dur_15m: "15 minutos",
    dur_1h: "1 hora",
    dur_today: "Hoy",
    dur_weekend: "Fin de semana",
    dur_permanent: "Permanente",
    dur_custom: "Fecha / hora personalizada…",
    valid_from: "Válido desde (opcional)",
    valid_until: "Válido hasta",
    label: "Etiqueta del invitado (opcional)",
    label_ph: "p. ej. DHL, Sarah",
    note: "Nota para el invitado (opcional)",
    note_ph: "p. ej. Empuja fuerte — 3.º izquierda",
    require_pin: "Requerir PIN",
    pin: "PIN inicial (opcional, 4–6 dígitos)",
    pin_ph: "Dejar vacío para que lo elija",
    create_btn: "Crear enlace",
    creating_btn: "Creando…",
    err_select_door: "Selecciona al menos una puerta.",
    err_select_expiry: "Selecciona una fecha y hora de vencimiento.",
    share_btn: "Compartir…",
    share_short: "Compartir",
    copy_btn: "Copiar enlace",
    copied: "¡Copiado!",
    close_btn: "Cerrar",
    active_links: "Enlaces activos ({count})",
    no_active_links: "No hay enlaces activos.",
    uses: "{count} usos",
    status_active: "Activo",
    status_scheduled: "Programado",
    status_disabled: "Desactivado",
    no_pin: "Sin PIN",
    pin_pending: "PIN pendiente",
    pin_set: "PIN",
    pause_btn: "Pausar",
    enable_btn: "Activar",
    delete_btn: "Eliminar",
    confirm_revoke: "¿Revocar el enlace \"{label}\"?",
    ed_title: "Título de la tarjeta (opcional)",
    ed_doors: "Puertas a mostrar (filtro opcional)",
    ed_display: "Secciones visibles",
    ed_disp_both: "Nuevo enlace y enlaces activos",
    ed_disp_create: "Solo nuevo enlace",
    ed_disp_links: "Solo enlaces activos",
    ed_sec_create: "Formulario de nuevo enlace",
    ed_sec_links: "Enlaces activos",
    ed_default_dur: "Duración predeterminada",
    ed_show_note: "Mostrar nota del invitado",
    ed_show_pin: "Mostrar opciones de PIN",
    ed_default_pin: "Requerir PIN por defecto",
    ed_show_all: "Mostrar todos los enlaces activos (ignorar filtro)",
    ed_allow_toggle: "Permitir pausar/activar enlaces",
    ed_allow_revoke: "Permitir eliminar enlaces",
  },
  nl: {
    doors: "Deuren",
    no_doors: "Geen deurentiteiten beschikbaar.",
    duration: "Duur",
    dur_15m: "15 minuten",
    dur_1h: "1 uur",
    dur_today: "Vandaag",
    dur_weekend: "Weekend",
    dur_permanent: "Permanent",
    dur_custom: "Aangepaste datum / tijd…",
    valid_from: "Geldig vanaf (optioneel)",
    valid_until: "Geldig tot",
    label: "Naam gast (optioneel)",
    label_ph: "bijv. DHL, Sarah",
    note: "Notitie voor gast (optioneel)",
    note_ph: "bijv. Stevig duwen — 3e verdieping links",
    require_pin: "Pincode vereisen",
    pin: "Initiële pincode (optioneel, 4–6 cijfers)",
    pin_ph: "Laat leeg zodat gast zelf kiest",
    create_btn: "Link maken",
    creating_btn: "Bezig met maken…",
    err_select_door: "Selecteer minimaal één deur.",
    err_select_expiry: "Selecteer een vervaldatum en -tijd.",
    share_btn: "Delen…",
    share_short: "Delen",
    copy_btn: "Link kopiëren",
    copied: "Gekopieerd!",
    close_btn: "Sluiten",
    active_links: "Actieve links ({count})",
    no_active_links: "Geen actieve links.",
    uses: "{count}× gebruikt",
    status_active: "Actief",
    status_scheduled: "Gepland",
    status_disabled: "Uitgeschakeld",
    no_pin: "Geen PIN",
    pin_pending: "PIN open",
    pin_set: "PIN",
    pause_btn: "Pauzeren",
    enable_btn: "Inschakelen",
    delete_btn: "Verwijderen",
    confirm_revoke: "Link \"{label}\" intrekken?",
    ed_title: "Kaarttitel (optioneel)",
    ed_doors: "Deuren tonen (optioneel filter)",
    ed_display: "Zichtbare secties",
    ed_disp_both: "Nieuwe link & actieve links",
    ed_disp_create: "Alleen nieuwe link",
    ed_disp_links: "Alleen actieve links",
    ed_sec_create: "Formulier nieuwe link",
    ed_sec_links: "Actieve links",
    ed_default_dur: "Standaardduur",
    ed_show_note: "Gastnotitie tonen",
    ed_show_pin: "Pincode-opties tonen",
    ed_default_pin: "Standaard pincode vereisen",
    ed_show_all: "Alle actieve links tonen (deurfilter negeren)",
    ed_allow_toggle: "Pauzeren/inschakelen toestaan",
    ed_allow_revoke: "Verwijderen toestaan",
  },
  it: {
    doors: "Porte",
    no_doors: "Nessuna entità porta disponibile.",
    duration: "Durata",
    dur_15m: "15 minuti",
    dur_1h: "1 ora",
    dur_today: "Oggi",
    dur_weekend: "Fine settimana",
    dur_permanent: "Permanente",
    dur_custom: "Data / ora personalizzata…",
    valid_from: "Valido da (opzionale)",
    valid_until: "Valido fino a",
    label: "Nome ospite (opzionale)",
    label_ph: "es. DHL, Sarah",
    note: "Nota per l'ospite (opzionale)",
    note_ph: "es. Spingi forte — 3° piano a sinistra",
    require_pin: "Richiedi PIN",
    pin: "PIN iniziale (opzionale, 4–6 cifre)",
    pin_ph: "Lascia vuoto per scelta autonoma",
    create_btn: "Crea link",
    creating_btn: "Creazione…",
    err_select_door: "Seleziona almeno una porta.",
    err_select_expiry: "Seleziona data e ora di scadenza.",
    share_btn: "Condividi…",
    share_short: "Condividi",
    copy_btn: "Copia link",
    copied: "Copiato!",
    close_btn: "Chiudi",
    active_links: "Link attivi ({count})",
    no_active_links: "Nessun link attivo.",
    uses: "{count} utilizzi",
    status_active: "Attivo",
    status_scheduled: "Programmato",
    status_disabled: "Disattivato",
    no_pin: "Senza PIN",
    pin_pending: "PIN in attesa",
    pin_set: "PIN",
    pause_btn: "Pausa",
    enable_btn: "Attiva",
    delete_btn: "Elimina",
    confirm_revoke: "Revocare il link \"{label}\"?",
    ed_title: "Titolo scheda (opzionale)",
    ed_doors: "Porte da mostrare (filtro opzionale)",
    ed_display: "Sezioni visibili",
    ed_disp_both: "Nuovo link e link attivi",
    ed_disp_create: "Solo nuovo link",
    ed_disp_links: "Solo link attivi",
    ed_sec_create: "Modulo nuovo link",
    ed_sec_links: "Link attivi",
    ed_default_dur: "Durata predefinita",
    ed_show_note: "Mostra nota ospite",
    ed_show_pin: "Mostra opzioni PIN",
    ed_default_pin: "Richiedi PIN per impostazione predefinita",
    ed_show_all: "Mostra tutti i link attivi (ignora filtro porte)",
    ed_allow_toggle: "Consenti pausa/attivazione link",
    ed_allow_revoke: "Consenti eliminazione link",
  },
};

function resolveLang(hass) {
  const raw =
    (hass && hass.language) ||
    document.documentElement.lang ||
    navigator.language ||
    "en";
  const code = String(raw).toLowerCase().split("-")[0];
  return Object.prototype.hasOwnProperty.call(CARD_STRINGS, code) ? code : "en";
}

function tr(lang, key, vars = {}) {
  const dict = CARD_STRINGS[lang] || CARD_STRINGS.en;
  const tpl = dict[key] || CARD_STRINGS.en[key] || key;
  return tpl.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
}

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

class DoorShareCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._links = [];
    this._allowedDoors = null;
    this._selectedDoors = new Set();
    this._shareBox = null;
    this._error = "";
    this._loading = false;
    this._loadedOnce = false;
    this._form = {
      duration: "15m",
      validFrom: "",
      validUntil: "",
      label: "",
      note: "",
      pinRequired: false,
      pin: "",
    };
  }

  _t(key, vars = {}) {
    return tr(resolveLang(this._hass), key, vars);
  }

  static getConfigForm() {
    const edLang = resolveLang(null);
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        {
          name: "doors",
          selector: {
            entity: {
              domain: ["lock", "button", "cover", "script", "switch"],
              multiple: true,
            },
          },
        },
        {
          name: "display",
          default: "both",
          selector: {
            select: {
              mode: "dropdown",
              options: [
                { value: "both", label: tr(edLang, "ed_disp_both") },
                { value: "create_only", label: tr(edLang, "ed_disp_create") },
                { value: "links_only", label: tr(edLang, "ed_disp_links") },
              ],
            },
          },
        },
        {
          type: "expandable",
          name: "",
          title: tr(edLang, "ed_sec_create"),
          flatten: true,
          schema: [
            {
              name: "default_duration",
              default: "15m",
              selector: {
                select: {
                  mode: "dropdown",
                  options: [
                    { value: "15m", label: tr(edLang, "dur_15m") },
                    { value: "1h", label: tr(edLang, "dur_1h") },
                    { value: "today", label: tr(edLang, "dur_today") },
                    { value: "weekend", label: tr(edLang, "dur_weekend") },
                    { value: "permanent", label: tr(edLang, "dur_permanent") },
                    { value: "custom", label: tr(edLang, "dur_custom") },
                  ],
                },
              },
            },
            { name: "show_note", default: true, selector: { boolean: {} } },
            { name: "show_pin", default: true, selector: { boolean: {} } },
            { name: "default_pin_required", default: false, selector: { boolean: {} } },
          ],
        },
        {
          type: "expandable",
          name: "",
          title: tr(edLang, "ed_sec_links"),
          flatten: true,
          schema: [
            { name: "show_all_links", default: false, selector: { boolean: {} } },
            { name: "allow_toggle", default: true, selector: { boolean: {} } },
            { name: "allow_revoke", default: true, selector: { boolean: {} } },
          ],
        },
      ],
      computeLabel: (schema) => {
        if (schema.title) return schema.title;
        const lang = resolveLang(null);
        const keyMap = {
          title: "ed_title",
          doors: "ed_doors",
          display: "ed_display",
          show_note: "ed_show_note",
          show_pin: "ed_show_pin",
          default_duration: "ed_default_dur",
          default_pin_required: "ed_default_pin",
          show_all_links: "ed_show_all",
          allow_toggle: "ed_allow_toggle",
          allow_revoke: "ed_allow_revoke",
        };
        return keyMap[schema.name] ? tr(lang, keyMap[schema.name]) : schema.name;
      },
    };
  }

  static getStubConfig() {
    return {
      title: "DoorShare",
      doors: [],
      display: "both",
    };
  }

  setConfig(config) {
    const validDurations = new Set([
      "15m",
      "1h",
      "today",
      "weekend",
      "permanent",
      "custom",
    ]);
    const defaultDuration = validDurations.has(config.default_duration)
      ? config.default_duration
      : "15m";

    let showCreate = config.show_create_form !== false;
    let showLinks = config.show_active_links !== false;
    if (config.display === "create_only") {
      showCreate = true;
      showLinks = false;
    } else if (config.display === "links_only") {
      showCreate = false;
      showLinks = true;
    } else if (config.display === "both") {
      showCreate = true;
      showLinks = true;
    } else if (!showCreate && !showLinks) {
      showCreate = true;
    }

    this._config = {
      title: config.title ?? "DoorShare",
      doors: Array.isArray(config.doors) ? config.doors : [],
      display: config.display || "both",
      show_create_form: showCreate,
      show_active_links: showLinks,
      show_note: config.show_note !== false,
      show_pin: config.show_pin !== false,
      default_duration: defaultDuration,
      default_pin_required: Boolean(config.default_pin_required),
      show_all_links: Boolean(config.show_all_links),
      allow_toggle: config.allow_toggle !== false,
      allow_revoke: config.allow_revoke !== false,
    };
    this._form.duration = this._config.default_duration;
    this._form.pinRequired = this._config.default_pin_required;
    if (!this._form.pinRequired || !this._config.show_pin) this._form.pin = "";
    this._selectedDoors.clear();
    this._render();
  }

  set hass(hass) {
    const firstHass = this._hass === null;
    const langChanged = this._hass && hass && this._hass.language !== hass.language;
    this._hass = hass;
    if (firstHass || !this._loadedOnce) {
      this._loadedOnce = true;
      this._render();
      this._refresh();
    } else if (langChanged) {
      this._render();
    }
  }

  getCardSize() {
    let size = 1;
    if (this._config.show_create_form) size += 3;
    if (this._config.show_active_links) size += 2;
    return size;
  }

  getGridOptions() {
    const minRows = this._config.show_create_form && this._config.show_active_links ? 6 : 4;
    return {
      columns: 12,
      min_columns: 6,
      rows: "auto",
      min_rows: minRows,
    };
  }

  _visibleLinks() {
    if (this._config.show_all_links || this._config.doors.length === 0) {
      return this._links;
    }
    const doorSet = new Set(this._config.doors);
    return this._links.filter(
      (item) => Array.isArray(item.doors) && item.doors.some((d) => doorSet.has(d))
    );
  }

  _availableDoors() {
    if (!this._hass) return [];
    let ids =
      this._config.doors.length > 0
        ? this._config.doors
        : Object.keys(this._hass.states).filter((id) => {
            const [domain, obj] = id.split(".", 2);
            return (
              ALLOWED_DOMAINS.has(domain) &&
              !(domain === "switch" && obj && obj.startsWith("doorshare_"))
            );
          });

    if (Array.isArray(this._allowedDoors)) {
      const allowSet = new Set(this._allowedDoors);
      ids = ids.filter((id) => allowSet.has(id));
    }

    return ids.map((id) => {
      const st = this._hass.states[id];
      return {
        id,
        name: (st && st.attributes && st.attributes.friendly_name) || id,
      };
    });
  }

  async _refresh() {
    if (!this._hass) return;
    try {
      const res = await this._hass.callWS({ type: "doorshare/list" });
      this._links = res.links || [];
      this._allowedDoors = res.allowed_doors ?? null;
      this._error = "";
      const doors = this._availableDoors();
      if (this._selectedDoors.size === 0 && doors.length > 0) {
        this._selectedDoors.add(doors[0].id);
      }
    } catch (err) {
      this._error = (err && err.message) || "Could not load DoorShare links.";
    }
    this._render();
  }

  async _handleCreate(ev) {
    ev.preventDefault();
    if (!this._hass || this._loading) return;
    const doors = Array.from(this._selectedDoors);
    if (doors.length === 0) {
      this._error = this._t("err_select_door");
      this._render();
      return;
    }
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const payload = {
        type: "doorshare/create",
        doors,
        duration: this._form.duration,
        label: this._form.label,
        note: this._config.show_note ? this._form.note : "",
        pin_required: this._config.show_pin
          ? this._form.pinRequired
          : this._config.default_pin_required,
        pin: this._config.show_pin ? this._form.pin : "",
      };
      if (this._form.duration === "custom") {
        if (!this._form.validUntil) {
          this._loading = false;
          this._error = this._t("err_select_expiry");
          this._render();
          return;
        }
        payload.valid_from = this._form.validFrom;
        payload.valid_until = this._form.validUntil;
      }
      const res = await this._hass.callWS(payload);
      this._shareBox = {
        label: res.link.label,
        url: res.url,
        qr: res.qr_data_uri,
      };
      this._form.duration = this._config.default_duration;
      this._form.validFrom = "";
      this._form.validUntil = "";
      this._form.label = "";
      this._form.note = "";
      this._form.pin = "";
      this._form.pinRequired = this._config.default_pin_required;
      await this._refresh();
    } catch (err) {
      this._error = (err && err.message) || "Failed to create link.";
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _handleShareExisting(linkId) {
    if (!this._hass) return;
    try {
      const res = await this._hass.callWS({
        type: "doorshare/get_share",
        link_id: linkId,
      });
      this._shareBox = {
        label: res.label,
        url: res.url,
        qr: res.qr_data_uri,
      };
      this._error = "";
      this._render();
    } catch (err) {
      this._error = (err && err.message) || "Failed to load share link.";
      this._render();
    }
  }

  async _handleToggle(linkId, enabled) {
    if (!this._hass) return;
    try {
      await this._hass.callWS({
        type: "doorshare/toggle",
        link_id: linkId,
        enabled,
      });
      await this._refresh();
    } catch (err) {
      this._error = (err && err.message) || "Failed to update link.";
      this._render();
    }
  }

  async _handleRevoke(linkId, label) {
    if (!this._hass) return;
    if (!window.confirm(this._t("confirm_revoke", { label }))) return;
    try {
      await this._hass.callWS({
        type: "doorshare/revoke",
        link_id: linkId,
      });
      if (this._shareBox && this._shareBox.label === label) {
        this._shareBox = null;
      }
      await this._refresh();
    } catch (err) {
      this._error = (err && err.message) || "Failed to revoke link.";
      this._render();
    }
  }

  async _copyUrl(url, btn) {
    let ok = false;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(url);
        ok = true;
      } catch (_) {}
    }
    if (!ok) {
      const ta = document.createElement("textarea");
      ta.value = url;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        ok = document.execCommand("copy");
      } catch (_) {}
      ta.remove();
    }
    if (ok && btn) {
      const prev = btn.textContent;
      btn.textContent = this._t("copied");
      setTimeout(() => {
        btn.textContent = prev;
      }, 2000);
    }
  }

  async _nativeShare(url, label) {
    if (!navigator.share) return;
    try {
      await navigator.share({ title: `DoorShare: ${label}`, url });
    } catch (_) {}
  }

  _render() {
    const doors = this._availableDoors();
    const visibleLinks = this._visibleLinks();
    const canNativeShare = typeof navigator.share === "function";

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          height: 100%;
        }
        ha-card {
          padding: 16px;
          height: 100%;
          display: flex;
          flex-direction: column;
          box-sizing: border-box;
        }
        .header {
          font-size: 1.15rem;
          font-weight: 500;
          margin: 0 0 12px;
          color: var(--primary-text-color);
        }
        .section-label {
          font-size: 0.8rem;
          font-weight: 500;
          color: var(--secondary-text-color);
          margin: 12px 0 6px;
        }
        .chips {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-bottom: 10px;
        }
        .chip {
          border: 1px solid var(--divider-color);
          background: transparent;
          color: var(--primary-text-color);
          border-radius: 16px;
          padding: 6px 12px;
          font: inherit;
          font-size: 0.85rem;
          cursor: pointer;
        }
        .chip.selected {
          background: var(--primary-color);
          border-color: var(--primary-color);
          color: var(--text-primary-color, #fff);
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
          gap: 8px;
          margin-bottom: 10px;
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 4px;
          margin-bottom: 10px;
        }
        .grid .field {
          margin-bottom: 0;
        }
        .field label {
          font-size: 0.78rem;
          font-weight: 500;
          color: var(--secondary-text-color);
        }
        input[type="text"], input[type="password"], input[type="datetime-local"], select {
          width: 100%;
          box-sizing: border-box;
          padding: 8px 10px;
          border-radius: 8px;
          border: 1px solid var(--divider-color);
          background: var(--secondary-background-color);
          color: var(--primary-text-color);
          font: inherit;
          font-size: 0.9rem;
        }
        .pin-row {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 12px;
          font-size: 0.85rem;
          color: var(--primary-text-color);
        }
        .pin-row label {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          white-space: nowrap;
          cursor: pointer;
        }
        .btn {
          border: none;
          border-radius: 8px;
          padding: 9px 14px;
          font: inherit;
          font-size: 0.9rem;
          font-weight: 500;
          cursor: pointer;
          background: var(--primary-color);
          color: var(--text-primary-color, #fff);
        }
        .btn.full { width: 100%; }
        .btn.secondary {
          background: var(--secondary-background-color);
          color: var(--primary-text-color);
          border: 1px solid var(--divider-color);
        }
        .btn.danger {
          background: transparent;
          color: var(--error-color, #db4437);
          border: 1px solid var(--divider-color);
        }
        .btn.small {
          padding: 4px 9px;
          font-size: 0.8rem;
        }
        .btn:disabled { opacity: 0.6; cursor: default; }
        .error {
          color: var(--error-color, #db4437);
          font-size: 0.85rem;
          margin: 8px 0;
        }
        .share-box {
          margin-top: 14px;
          padding: 12px;
          border-radius: 10px;
          border: 1px solid var(--divider-color);
          background: var(--secondary-background-color);
          text-align: center;
        }
        .share-title {
          font-weight: 500;
          margin-bottom: 8px;
          color: var(--primary-text-color);
        }
        .share-box img {
          display: block;
          margin: 0 auto 10px;
          max-width: 170px;
        }
        .share-actions {
          display: flex;
          justify-content: center;
          gap: 8px;
          flex-wrap: wrap;
        }
        .divider {
          height: 1px;
          background: var(--divider-color);
          margin: 14px 0 8px;
        }
        .links-scroll {
          flex: 1;
          min-height: 0;
          overflow-y: auto;
        }
        .link-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          flex-wrap: wrap;
          gap: 8px;
          padding: 8px 0;
          border-bottom: 1px solid var(--divider-color);
        }
        .link-row:last-child { border-bottom: none; }
        .link-meta {
          min-width: 0;
        }
        .link-name {
          font-weight: 500;
          color: var(--primary-text-color);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .link-sub {
          font-size: 0.78rem;
          color: var(--secondary-text-color);
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 6px;
        }
        .badge {
          display: inline-block;
          padding: 1px 6px;
          border-radius: 6px;
          font-size: 0.7rem;
          font-weight: 600;
          line-height: 1.4;
        }
        .badge.warn {
          color: var(--warning-color, #d97706);
          border: 1px solid var(--warning-color, #d97706);
        }
        .badge.ok {
          color: var(--secondary-text-color);
          border: 1px solid var(--divider-color);
        }
        .link-actions {
          display: flex;
          gap: 6px;
          flex-shrink: 0;
        }
        .empty {
          font-size: 0.85rem;
          color: var(--secondary-text-color);
          padding: 6px 0;
        }
      </style>

      <ha-card>
        ${this._config.title ? `<div class="header">${esc(this._config.title)}</div>` : ""}

        ${
          this._config.show_create_form
            ? `<form id="createForm">
          <div class="section-label">${esc(this._t("doors"))}</div>
          <div class="chips">
            ${
              doors.length
                ? doors
                    .map(
                      (d) =>
                        `<button type="button" class="chip ${
                          this._selectedDoors.has(d.id) ? "selected" : ""
                        }" data-door="${esc(d.id)}">${esc(d.name)}</button>`
                    )
                    .join("")
                : `<span class="empty">${esc(this._t("no_doors"))}</span>`
            }
          </div>

          <div class="grid">
            <div class="field">
              <label for="duration">${esc(this._t("duration"))}</label>
              <select id="duration">
                ${[
                  ["15m", this._t("dur_15m")],
                  ["1h", this._t("dur_1h")],
                  ["today", this._t("dur_today")],
                  ["weekend", this._t("dur_weekend")],
                  ["permanent", this._t("dur_permanent")],
                  ["custom", this._t("dur_custom")],
                ]
                  .map(
                    ([val, text]) =>
                      `<option value="${val}" ${
                        this._form.duration === val ? "selected" : ""
                      }>${esc(text)}</option>`
                  )
                  .join("")}
              </select>
            </div>
            <div class="field">
              <label for="label">${esc(this._t("label"))}</label>
              <input id="label" type="text" placeholder="${esc(
                this._t("label_ph")
              )}" value="${esc(this._form.label)}">
            </div>
          </div>

          ${
            this._form.duration === "custom"
              ? `<div class="grid">
                  <div class="field">
                    <label for="validFrom">${esc(this._t("valid_from"))}</label>
                    <input id="validFrom" type="datetime-local" value="${esc(
                      this._form.validFrom
                    )}">
                  </div>
                  <div class="field">
                    <label for="validUntil">${esc(this._t("valid_until"))}</label>
                    <input id="validUntil" type="datetime-local" value="${esc(
                      this._form.validUntil
                    )}" required>
                  </div>
                </div>`
              : ""
          }

          ${
            this._config.show_note
              ? `<div class="field">
            <label for="note">${esc(this._t("note"))}</label>
            <input id="note" type="text" maxlength="200" placeholder="${esc(
              this._t("note_ph")
            )}" value="${esc(this._form.note)}">
          </div>`
              : ""
          }

          ${
            this._config.show_pin
              ? `<div class="pin-row">
            <label>
              <input id="pinRequired" type="checkbox" ${
                this._form.pinRequired ? "checked" : ""
              }>
              ${esc(this._t("require_pin"))}
            </label>
          </div>
          ${
            this._form.pinRequired
              ? `<div class="field">
                  <label for="pin">${esc(this._t("pin"))}</label>
                  <input id="pin" type="password" inputmode="numeric" maxlength="6" autocomplete="new-password" placeholder="${esc(
                    this._t("pin_ph")
                  )}" value="${esc(this._form.pin)}">
                </div>`
              : ""
          }`
              : ""
          }

          <button class="btn full" type="submit" ${this._loading ? "disabled" : ""}>
            ${esc(this._loading ? this._t("creating_btn") : this._t("create_btn"))}
          </button>
        </form>`
            : ""
        }

        ${this._error ? `<div class="error">${esc(this._error)}</div>` : ""}

        ${
          this._shareBox
            ? `
          <div class="share-box">
            <div class="share-title">${esc(this._shareBox.label)}</div>
            ${
              this._shareBox.qr
                ? `<img src="${this._shareBox.qr}" alt="QR Code">`
                : ""
            }
            <div class="share-actions">
              ${
                canNativeShare
                  ? `<button type="button" class="btn" id="nativeShareBtn">${esc(
                      this._t("share_btn")
                    )}</button>`
                  : ""
              }
              <button type="button" class="btn ${
                canNativeShare ? "secondary" : ""
              }" id="copyLinkBtn">${esc(this._t("copy_btn"))}</button>
              <button type="button" class="btn secondary" id="closeShareBtn">${esc(
                this._t("close_btn")
              )}</button>
            </div>
          </div>
        `
            : ""
        }

        ${
          this._config.show_active_links
            ? `
          ${this._config.show_create_form ? `<div class="divider"></div>` : ""}
          <div class="section-label">${esc(
            this._t("active_links", { count: visibleLinks.length })
          )}</div>
          <div class="links-scroll">
          ${
            visibleLinks.length
              ? visibleLinks
                  .map(
                    (item) => `
              <div class="link-row">
                <div class="link-meta">
                  <div class="link-name">${esc(item.label)}</div>
                  <div class="link-sub">
                    <span>${esc(
                      this._t(`status_${item.status}`)
                    )} · ${esc(this._t("uses", { count: item.use_count }))}</span>
                    ${
                      !item.pin_required
                        ? `<span class="badge warn">${esc(this._t("no_pin"))}</span>`
                        : item.pin_state === "pending"
                          ? `<span class="badge ok">${esc(this._t("pin_pending"))}</span>`
                          : `<span class="badge ok">${esc(this._t("pin_set"))}</span>`
                    }
                  </div>
                </div>
                <div class="link-actions">
                  <button type="button" class="btn secondary small" data-share="${esc(
                    item.id
                  )}">${esc(this._t("share_short"))}</button>
                  ${
                    this._config.allow_toggle
                      ? `<button type="button" class="btn secondary small" data-toggle="${esc(
                          item.id
                        )}" data-enabled="${item.enabled ? "0" : "1"}">${esc(
                          item.enabled ? this._t("pause_btn") : this._t("enable_btn")
                        )}</button>`
                      : ""
                  }
                  ${
                    this._config.allow_revoke
                      ? `<button type="button" class="btn danger small" data-revoke="${esc(
                          item.id
                        )}" data-label="${esc(item.label)}">${esc(
                          this._t("delete_btn")
                        )}</button>`
                      : ""
                  }
                </div>
              </div>
            `
                  )
                  .join("")
              : `<div class="empty">${esc(this._t("no_active_links"))}</div>`
          }
          </div>
        `
            : ""
        }
      </ha-card>
    `;

    this._bindEvents();
  }

  _bindEvents() {
    const root = this.shadowRoot;
    root.querySelectorAll("[data-door]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-door");
        if (this._selectedDoors.has(id)) {
          this._selectedDoors.delete(id);
        } else {
          this._selectedDoors.add(id);
        }
        this._render();
      });
    });

    const dur = root.getElementById("duration");
    if (dur) {
      dur.addEventListener("change", (e) => {
        this._form.duration = e.target.value;
        this._render();
      });
    }
    const vf = root.getElementById("validFrom");
    if (vf) vf.addEventListener("input", (e) => (this._form.validFrom = e.target.value));
    const vu = root.getElementById("validUntil");
    if (vu) vu.addEventListener("input", (e) => (this._form.validUntil = e.target.value));
    const lbl = root.getElementById("label");
    if (lbl) lbl.addEventListener("input", (e) => (this._form.label = e.target.value));
    const note = root.getElementById("note");
    if (note) note.addEventListener("input", (e) => (this._form.note = e.target.value));
    const pinReq = root.getElementById("pinRequired");
    if (pinReq) {
      pinReq.addEventListener("change", (e) => {
        this._form.pinRequired = e.target.checked;
        if (!this._form.pinRequired) this._form.pin = "";
        this._render();
      });
    }
    const pin = root.getElementById("pin");
    if (pin) pin.addEventListener("input", (e) => (this._form.pin = e.target.value));

    const form = root.getElementById("createForm");
    if (form) form.addEventListener("submit", (e) => this._handleCreate(e));

    const copyBtn = root.getElementById("copyLinkBtn");
    if (copyBtn && this._shareBox) {
      copyBtn.addEventListener("click", () => this._copyUrl(this._shareBox.url, copyBtn));
    }
    const shareBtn = root.getElementById("nativeShareBtn");
    if (shareBtn && this._shareBox) {
      shareBtn.addEventListener("click", () =>
        this._nativeShare(this._shareBox.url, this._shareBox.label)
      );
    }
    const closeBtn = root.getElementById("closeShareBtn");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        this._shareBox = null;
        this._render();
      });
    }

    root.querySelectorAll("[data-share]").forEach((btn) => {
      btn.addEventListener("click", () =>
        this._handleShareExisting(btn.getAttribute("data-share"))
      );
    });
    root.querySelectorAll("[data-toggle]").forEach((btn) => {
      btn.addEventListener("click", () =>
        this._handleToggle(
          btn.getAttribute("data-toggle"),
          btn.getAttribute("data-enabled") === "1"
        )
      );
    });
    root.querySelectorAll("[data-revoke]").forEach((btn) => {
      btn.addEventListener("click", () =>
        this._handleRevoke(
          btn.getAttribute("data-revoke"),
          btn.getAttribute("data-label")
        )
      );
    });
  }
}

if (!customElements.get("doorshare-card")) {
  customElements.define("doorshare-card", DoorShareCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "doorshare-card")) {
  window.customCards.push({
    type: "doorshare-card",
    name: "DoorShare",
    description: "Create, share (QR / Copy / Share Sheet), and manage DoorShare links.",
    preview: true,
  });
}

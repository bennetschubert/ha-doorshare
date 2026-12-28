/**
 * DoorShare Lovelace Dashboard Card (zero-build, native HA theme & visual editor).
 */
const DOOR_COVER_CLASSES = new Set(["door", "garage", "gate"]);

function isDefaultDoorEntity(entityId, stateObj) {
  const domain = entityId.split(".", 1)[0];
  if (domain === "lock") return true;
  if (domain === "cover") {
    const dc = stateObj && stateObj.attributes && stateObj.attributes.device_class;
    return DOOR_COVER_CLASSES.has(dc);
  }
  return false;
}

const BACKEND_ERROR_MAP = {
  "DoorShare is not configured": "err_not_configured",
  "Admin access required": "err_admin_required",
  "Select at least one door": "err_select_door",
  "At least one door entity must be selected": "err_select_door",
  "Unsupported door entity": "err_unsupported_door",
  "Door not allowed for non-admin users": "err_not_authorized",
  "Not authorized for all doors on this link": "err_not_authorized",
  "Select a valid expiration date/time": "err_select_expiry",
  "valid_until must be after valid_from": "err_expiry_order",
  "PIN must be 4 to 6 digits": "err_pin_format",
  "A link with this label already exists": "err_duplicate_label",
  "Link not found": "err_not_found",
};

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
    create_btn: "Create Key",
    creating_btn: "Creating…",
    hand_out_key: "Hand out key",
    tap_to_hand_out: "Tap to hand out a virtual key",
    key_details: "Key details",
    validity: "Validity",
    last_used: "Last used",
    never_used: "Never used",
    qr_btn: "QR code",
    open_entity: "Entity",
    err_select_door: "Select at least one door.",
    err_select_expiry: "Select an expiration date and time.",
    err_expiry_order: "Expiration must be after start time.",
    err_pin_format: "PIN must be 4 to 6 digits.",
    err_duplicate_label: "A link with this label already exists.",
    err_not_configured: "DoorShare is not configured.",
    err_admin_required: "Admin access required.",
    err_not_authorized: "You are not authorized for all selected doors.",
    err_unsupported_door: "Unsupported door entity.",
    err_not_found: "Link not found.",
    err_load_links: "Could not load DoorShare links.",
    err_create_failed: "Failed to create key.",
    err_share_failed: "Failed to load share link.",
    err_update_failed: "Failed to update key.",
    err_revoke_failed: "Failed to delete key.",
    share_btn: "Share…",
    share_short: "Share",
    copy_btn: "Copy Link",
    copied: "Copied!",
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
    create_btn: "Schlüssel erstellen",
    creating_btn: "Wird erstellt…",
    hand_out_key: "Schlüssel ausgeben",
    tap_to_hand_out: "Tippen, um virtuellen Schlüssel auszugeben",
    key_details: "Schlüssel-Details",
    validity: "Gültigkeit",
    last_used: "Zuletzt genutzt",
    never_used: "Noch nie genutzt",
    qr_btn: "QR-Code",
    open_entity: "Entität",
    err_select_door: "Bitte mindestens eine Tür auswählen.",
    err_select_expiry: "Bitte ein Ablaufdatum angeben.",
    err_expiry_order: "Das Ablaufdatum muss nach dem Startzeitpunkt liegen.",
    err_pin_format: "Die PIN muss aus 4 bis 6 Ziffern bestehen.",
    err_duplicate_label: "Ein Schlüssel mit dieser Bezeichnung existiert bereits.",
    err_not_configured: "DoorShare ist nicht konfiguriert.",
    err_admin_required: "Administratorrechte erforderlich.",
    err_not_authorized: "Keine Berechtigung für alle ausgewählten Türen.",
    err_unsupported_door: "Nicht unterstützte Tür-Entität.",
    err_not_found: "Schlüssel nicht gefunden.",
    err_load_links: "DoorShare-Schlüssel konnten nicht geladen werden.",
    err_create_failed: "Schlüssel konnte nicht erstellt werden.",
    err_share_failed: "Freigabe-Link konnte nicht geladen werden.",
    err_update_failed: "Schlüssel konnte nicht aktualisiert werden.",
    err_revoke_failed: "Schlüssel konnte nicht gelöscht werden.",
    share_btn: "Teilen…",
    share_short: "Teilen",
    copy_btn: "Link kopieren",
    copied: "Kopiert!",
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
    create_btn: "Créer la clé",
    creating_btn: "Création…",
    hand_out_key: "Remettre une clé",
    tap_to_hand_out: "Appuyez pour remettre une clé virtuelle",
    key_details: "Détails de la clé",
    validity: "Validité",
    last_used: "Dernière utilisation",
    never_used: "Jamais utilisée",
    qr_btn: "Code QR",
    open_entity: "Entité",
    err_select_door: "Sélectionnez au moins une porte.",
    err_select_expiry: "Sélectionnez une date et heure d'expiration.",
    err_expiry_order: "La date d'expiration doit être postérieure au début.",
    err_pin_format: "Le code PIN doit contenir 4 à 6 chiffres.",
    err_duplicate_label: "Une clé avec ce nom existe déjà.",
    err_not_configured: "DoorShare n'est pas configuré.",
    err_admin_required: "Accès administrateur requis.",
    err_not_authorized: "Vous n'êtes pas autorisé pour toutes les portes sélectionnées.",
    err_unsupported_door: "Entité de porte non prise en charge.",
    err_not_found: "Clé introuvable.",
    err_load_links: "Impossible de charger les clés DoorShare.",
    err_create_failed: "Échec de la création de la clé.",
    err_share_failed: "Impossible de charger le lien de partage.",
    err_update_failed: "Échec de la mise à jour de la clé.",
    err_revoke_failed: "Échec de la suppression de la clé.",
    share_btn: "Partager…",
    share_short: "Partager",
    copy_btn: "Copier le lien",
    copied: "Copié !",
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
    create_btn: "Crear llave",
    creating_btn: "Creando…",
    hand_out_key: "Entregar llave",
    tap_to_hand_out: "Toca para entregar una llave virtual",
    key_details: "Detalles de la llave",
    validity: "Validez",
    last_used: "Último uso",
    never_used: "Nunca usada",
    qr_btn: "Código QR",
    open_entity: "Entidad",
    err_select_door: "Selecciona al menos una puerta.",
    err_select_expiry: "Selecciona una fecha y hora de vencimiento.",
    err_expiry_order: "La fecha de vencimiento debe ser posterior al inicio.",
    err_pin_format: "El PIN debe tener entre 4 y 6 dígitos.",
    err_duplicate_label: "Ya existe una llave con esta etiqueta.",
    err_not_configured: "DoorShare no está configurado.",
    err_admin_required: "Se requiere acceso de administrador.",
    err_not_authorized: "No tienes autorización para todas las puertas seleccionadas.",
    err_unsupported_door: "Entidad de puerta no compatible.",
    err_not_found: "Llave no encontrada.",
    err_load_links: "No se pudieron cargar las llaves de DoorShare.",
    err_create_failed: "No se pudo crear la llave.",
    err_share_failed: "No se pudo cargar el enlace compartido.",
    err_update_failed: "No se pudo actualizar la llave.",
    err_revoke_failed: "No se pudo eliminar la llave.",
    share_btn: "Compartir…",
    share_short: "Compartir",
    copy_btn: "Copiar enlace",
    copied: "¡Copiado!",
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
    create_btn: "Sleutel maken",
    creating_btn: "Bezig met maken…",
    hand_out_key: "Sleutel uitgeven",
    tap_to_hand_out: "Tik om een virtuele sleutel uit te geven",
    key_details: "Sleuteldetails",
    validity: "Geldigheid",
    last_used: "Laatst gebruikt",
    never_used: "Nooit gebruikt",
    qr_btn: "QR-code",
    open_entity: "Entiteit",
    err_select_door: "Selecteer minimaal één deur.",
    err_select_expiry: "Selecteer een vervaldatum en -tijd.",
    err_expiry_order: "Vervaldatum moet na de starttijd liggen.",
    err_pin_format: "Pincode moet 4 tot 6 cijfers bevatten.",
    err_duplicate_label: "Er bestaat al een sleutel met deze naam.",
    err_not_configured: "DoorShare is niet geconfigureerd.",
    err_admin_required: "Beheerderstoegang vereist.",
    err_not_authorized: "Geen toegang tot alle geselecteerde deuren.",
    err_unsupported_door: "Niet-ondersteunde deurentiteit.",
    err_not_found: "Sleutel niet gevonden.",
    err_load_links: "Kon DoorShare-sleutels niet laden.",
    err_create_failed: "Sleutel maken mislukt.",
    err_share_failed: "Kon deellink niet laden.",
    err_update_failed: "Sleutel bijwerken mislukt.",
    err_revoke_failed: "Sleutel verwijderen mislukt.",
    share_btn: "Delen…",
    share_short: "Delen",
    copy_btn: "Link kopiëren",
    copied: "Gekopieerd!",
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
    create_btn: "Crea chiave",
    creating_btn: "Creazione…",
    hand_out_key: "Consegna chiave",
    tap_to_hand_out: "Tocca per consegnare una chiave virtuale",
    key_details: "Dettagli chiave",
    validity: "Validità",
    last_used: "Ultimo utilizzo",
    never_used: "Mai utilizzata",
    qr_btn: "Codice QR",
    open_entity: "Entità",
    err_select_door: "Seleziona almeno una porta.",
    err_select_expiry: "Seleziona data e ora di scadenza.",
    err_expiry_order: "La scadenza deve essere successiva all'inizio.",
    err_pin_format: "Il PIN deve avere da 4 a 6 cifre.",
    err_duplicate_label: "Esiste già una chiave con questo nome.",
    err_not_configured: "DoorShare non è configurato.",
    err_admin_required: "Accesso amministratore richiesto.",
    err_not_authorized: "Non sei autorizzato per tutte le porte selezionate.",
    err_unsupported_door: "Entità porta non supportata.",
    err_not_found: "Chiave non trovata.",
    err_load_links: "Impossibile caricare le chiavi DoorShare.",
    err_create_failed: "Creazione della chiave non riuscita.",
    err_share_failed: "Impossibile caricare il link di condivisione.",
    err_update_failed: "Aggiornamento della chiave non riuscito.",
    err_revoke_failed: "Eliminazione della chiave non riuscita.",
    share_btn: "Condividi…",
    share_short: "Condividi",
    copy_btn: "Copia link",
    copied: "Copiato!",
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
    this._modal = null;
    this._error = "";
    this._loading = false;
    this._loadedOnce = false;
    this._shellRendered = false;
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

  _formatError(err, fallbackKey) {
    const msg = err && typeof err.message === "string" ? err.message.trim() : "";
    if (msg && Object.prototype.hasOwnProperty.call(BACKEND_ERROR_MAP, msg)) {
      return this._t(BACKEND_ERROR_MAP[msg]);
    }
    return msg || this._t(fallbackKey);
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

  static getStubConfig(hass) {
    const defaultDoors =
      hass && hass.states
        ? Object.keys(hass.states)
            .filter((id) => isDefaultDoorEntity(id, hass.states[id]))
            .sort()
        : [];
    return {
      title: "DoorShare",
      doors: defaultDoors,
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
    if (!this._config.show_active_links) return 2;
    return Math.min(6, Math.max(2, 1 + Math.ceil((this._visibleLinks().length || 1) * 0.8)));
  }

  getGridOptions() {
    const minRows = this._config.show_active_links ? 2 : 1;
    return {
      columns: 12,
      min_columns: 4,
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
    const hasFilter = this._config.doors.length > 0;
    let ids;
    if (hasFilter) {
      ids = this._config.doors;
    } else if (Array.isArray(this._allowedDoors)) {
      ids = this._allowedDoors;
    } else {
      ids = Object.keys(this._hass.states).filter((id) =>
        isDefaultDoorEntity(id, this._hass.states[id])
      );
    }

    if (Array.isArray(this._allowedDoors)) {
      const allowSet = new Set(this._allowedDoors);
      ids = ids.filter((id) => allowSet.has(id));
    }

    const items = ids.map((id) => {
      const st = this._hass.states[id];
      return {
        id,
        name: (st && st.attributes && st.attributes.friendly_name) || id,
      };
    });

    if (!hasFilter) {
      const rank = (id) => {
        const d = id.split(".", 1)[0];
        if (d === "lock") return 0;
        if (d === "cover") return 1;
        return 2;
      };
      items.sort((a, b) => rank(a.id) - rank(b.id) || a.name.localeCompare(b.name));
    }
    return items;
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
      this._error = this._formatError(err, "err_load_links");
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
      this._form.duration = this._config.default_duration;
      this._form.validFrom = "";
      this._form.validUntil = "";
      this._form.label = "";
      this._form.note = "";
      this._form.pin = "";
      this._form.pinRequired = this._config.default_pin_required;
      this._modal = {
        mode: "detail",
        linkId: res.link.id,
        share: {
          label: res.link.label,
          url: res.url,
          qr: res.qr_data_uri,
        },
        loadingShare: false,
        showQr: false,
      };
      await this._refresh();
    } catch (err) {
      this._error = this._formatError(err, "err_create_failed");
    } finally {
      this._loading = false;
      this._render();
    }
  }

  _openCreateModal() {
    this._error = "";
    this._modal = { mode: "create" };
    this._render();
  }

  async _openDetailModal(linkId) {
    const link = this._links.find((l) => l.id === linkId);
    if (!link) return;
    this._error = "";
    this._modal = {
      mode: "detail",
      linkId,
      share: null,
      loadingShare: true,
      showQr: false,
    };
    this._render();
    await this._loadShareForModal(linkId);
  }

  async _loadShareForModal(linkId) {
    if (!this._hass) return;
    try {
      const res = await this._hass.callWS({
        type: "doorshare/get_share",
        link_id: linkId,
      });
      if (this._modal && this._modal.mode === "detail" && this._modal.linkId === linkId) {
        this._modal.share = {
          label: res.label,
          url: res.url,
          qr: res.qr_data_uri,
        };
        this._modal.loadingShare = false;
        this._renderDialog();
      }
    } catch (err) {
      if (this._modal && this._modal.mode === "detail" && this._modal.linkId === linkId) {
        this._modal.loadingShare = false;
        this._error = this._formatError(err, "err_share_failed");
        this._renderDialog();
      }
    }
  }

  _closeModal() {
    this._modal = null;
    this._error = "";
    const host = this.shadowRoot && this.shadowRoot.getElementById("dialogHost");
    if (host) {
      const modal = host.querySelector("#modal");
      if (modal) {
        modal.open = false;
        modal.removeAttribute("open");
      }
      host.innerHTML = "";
    }
  }

  _doorName(id) {
    const st = this._hass && this._hass.states ? this._hass.states[id] : null;
    return (st && st.attributes && st.attributes.friendly_name) || id;
  }

  _findLinkEntityId(linkId) {
    if (!this._hass || !this._hass.states) return null;
    for (const [entityId, st] of Object.entries(this._hass.states)) {
      if (st && st.attributes && st.attributes.link_id === linkId) {
        return entityId;
      }
    }
    return null;
  }

  _openMoreInfo(entityId) {
    if (!entityId) return;
    this._closeModal();
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        bubbles: true,
        composed: true,
        detail: { entityId },
      })
    );
  }

  _formatDt(iso) {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      return d.toLocaleString(resolveLang(this._hass), {
        dateStyle: "short",
        timeStyle: "short",
      });
    } catch (_) {
      return iso;
    }
  }

  _keyVisual(item) {
    if (item.status === "disabled") {
      return { icon: "mdi:key-remove", tone: "disabled" };
    }
    if (!item.pin_required) {
      return { icon: "mdi:key-alert", tone: "warn" };
    }
    if (item.status === "scheduled") {
      return { icon: "mdi:clock-outline", tone: "scheduled" };
    }
    return { icon: "mdi:key-variant", tone: "active" };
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
      this._error = this._formatError(err, "err_update_failed");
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
      if (this._modal && this._modal.linkId === linkId) {
        this._closeModal();
      }
      await this._refresh();
    } catch (err) {
      this._error = this._formatError(err, "err_revoke_failed");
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
      ta.setAttribute("readonly", "");
      ta.style.cssText =
        "position:fixed;top:0;left:0;width:2em;height:2em;opacity:0;pointer-events:none;";
      const container = (btn && btn.parentElement) || document.body;
      container.appendChild(ta);
      ta.focus({ preventScroll: true });
      ta.select();
      ta.setSelectionRange(0, url.length);
      try {
        ok = document.execCommand("copy");
      } catch (_) {}
      ta.remove();
    }
    if (!ok && this._modal) {
      this._modal.showFallbackUrl = true;
      this._renderDialog();
      const inp = this.shadowRoot.getElementById("fallbackUrlInput");
      if (inp) {
        inp.focus();
        inp.select();
      }
      return;
    }
    if (ok && btn) {
      const span = btn.querySelector("span");
      const icon = btn.querySelector("ha-icon");
      if (span) {
        const prev = span.textContent;
        span.textContent = this._t("copied");
        if (icon) icon.setAttribute("icon", "mdi:check");
        setTimeout(() => {
          span.textContent = prev;
          if (icon) icon.setAttribute("icon", "mdi:content-copy");
        }, 2000);
      } else if (icon) {
        icon.setAttribute("icon", "mdi:check");
        setTimeout(() => {
          icon.setAttribute("icon", "mdi:content-copy");
        }, 2000);
      } else {
        const prev = btn.textContent;
        btn.textContent = this._t("copied");
        setTimeout(() => {
          btn.textContent = prev;
        }, 2000);
      }
    }
  }

  async _nativeShare(url, label, btn) {
    if (navigator.share) {
      try {
        await navigator.share({ title: `DoorShare: ${label}`, url });
        return;
      } catch (err) {
        if (err && err.name === "AbortError") return;
      }
    }
    await this._copyUrl(url, btn);
  }

  _ensureShell() {
    if (this._shellRendered) return;
    this._shellRendered = true;
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          height: 100%;
          --ds-icon-size: 36px;
        }
        #cardRoot {
          height: 100%;
        }
        ha-card {
          padding: 12px 14px;
          height: 100%;
          display: flex;
          flex-direction: column;
          box-sizing: border-box;
          gap: 8px;
          overflow: hidden;
          container-type: inline-size;
        }
        .card-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          min-height: 40px;
        }
        .card-header.clickable {
          cursor: pointer;
          border-radius: 10px;
          padding: 4px;
          margin: -4px;
          transition: background-color 150ms ease;
        }
        .card-header.clickable:hover {
          background: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
        }
        .header-main {
          display: flex;
          align-items: center;
          gap: 12px;
          min-width: 0;
          flex: 1;
        }
        .tile-icon {
          width: var(--ds-icon-size);
          height: var(--ds-icon-size);
          border-radius: 50%;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          --mdc-icon-size: 20px;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 16%, transparent);
          color: var(--primary-color, #03a9f4);
        }
        .tile-icon.active {
          background: color-mix(in srgb, var(--state-lock-unlocked-color, #43a047) 18%, transparent);
          color: var(--state-lock-unlocked-color, #43a047);
        }
        .tile-icon.warn {
          background: color-mix(in srgb, var(--warning-color, #d97706) 18%, transparent);
          color: var(--warning-color, #d97706);
        }
        .tile-icon.scheduled {
          background: color-mix(in srgb, var(--info-color, #039be5) 18%, transparent);
          color: var(--info-color, #039be5);
        }
        .tile-icon.disabled {
          background: color-mix(in srgb, var(--disabled-text-color, #9e9e9e) 18%, transparent);
          color: var(--disabled-text-color, #9e9e9e);
        }
        .tile-info {
          min-width: 0;
          flex: 1;
        }
        .tile-primary {
          font-size: 0.95rem;
          font-weight: 500;
          color: var(--primary-text-color);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .tile-secondary {
          font-size: 0.78rem;
          color: var(--secondary-text-color);
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 6px;
          margin-top: 1px;
        }
        .add-btn {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          border: none;
          border-radius: 18px;
          padding: 7px 12px;
          font: inherit;
          font-size: 0.82rem;
          font-weight: 500;
          cursor: pointer;
          flex-shrink: 0;
          --mdc-icon-size: 16px;
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 14%, transparent);
          color: var(--primary-color, #03a9f4);
        }
        .add-btn:hover {
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 22%, transparent);
        }
        @container (max-width: 320px) {
          .add-btn {
            padding: 7px 9px;
          }
          .add-btn span {
            display: none;
          }
        }
        @container (max-width: 240px) {
          ha-card {
            padding: 10px;
            --ds-icon-size: 30px;
          }
          .key-tile {
            gap: 8px;
            padding: 6px 8px;
          }
        }
        .links-scroll {
          flex: 1;
          min-height: 0;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 6px;
        }
        .key-tile {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 8px 10px;
          border-radius: 12px;
          border: 1px solid var(--ha-card-border-color, var(--divider-color));
          background: var(--secondary-background-color);
          cursor: pointer;
          transition: background-color 150ms ease, border-color 150ms ease;
          text-align: left;
          width: 100%;
          box-sizing: border-box;
        }
        .key-tile:hover {
          background: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
        }
        .card-header.clickable:focus-visible,
        .add-btn:focus-visible,
        .key-tile:focus-visible,
        .chip:focus-visible,
        .door-link:focus-visible,
        .subtle-link:focus-visible,
        input:focus-visible,
        select:focus-visible {
          outline: 2px solid var(--primary-color, #03a9f4);
          outline-offset: 2px;
        }
        ha-icon-button.row-share-btn {
          color: var(--secondary-text-color);
          flex-shrink: 0;
          --mdc-icon-button-size: 36px;
          --mdc-icon-size: 18px;
        }
        ha-icon-button.row-share-btn:hover {
          color: var(--primary-text-color);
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
        .empty {
          font-size: 0.85rem;
          color: var(--secondary-text-color);
          padding: 6px 2px;
        }
        .error {
          color: var(--error-color, #db4437);
          font-size: 0.85rem;
          margin: 6px 0;
        }

        /* Dialog content styles */
        ha-dialog {
          --mdc-dialog-min-width: min(440px, 92vw);
          --mdc-dialog-max-width: 480px;
        }
        .dlg-body {
          display: flex;
          flex-direction: column;
          gap: 12px;
          padding-top: 4px;
        }
        .section-label {
          font-size: 0.8rem;
          font-weight: 500;
          color: var(--secondary-text-color);
          margin: 0 0 6px;
        }
        .chips {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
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
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
          border-color: var(--primary-color, #03a9f4);
          color: var(--primary-color, #03a9f4);
          font-weight: 500;
        }
        .grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
          gap: 8px;
        }
        .field {
          display: flex;
          flex-direction: column;
          gap: 4px;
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
          border: 1px solid var(--divider-color, #ccc);
          background-color: var(--primary-background-color, #fafafa);
          color: var(--primary-text-color, #212121);
          color-scheme: light dark;
          font: inherit;
          font-size: 0.9rem;
        }
        input::placeholder {
          color: var(--secondary-text-color);
          opacity: 0.85;
        }
        select option {
          background-color: var(--card-background-color, var(--primary-background-color, #fff));
          color: var(--primary-text-color, #212121);
        }
        .pin-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          font-size: 0.9rem;
          color: var(--primary-text-color);
          padding: 4px 0;
        }
        .pin-row label {
          cursor: pointer;
        }
        ha-button.share-primary {
          flex: 1;
        }
        ha-icon-button.action-icon-btn {
          --mdc-icon-button-size: 40px;
          --mdc-icon-size: 20px;
          color: var(--secondary-text-color);
          flex-shrink: 0;
        }
        ha-icon-button.action-icon-btn:hover {
          color: var(--primary-text-color);
        }
        ha-icon-button.action-icon-btn.active {
          color: var(--primary-color);
        }
        .share-bar {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-top: 4px;
        }
        .qr-reveal {
          display: flex;
          justify-content: center;
          padding: 4px 0 2px;
        }
        .qr-reveal img {
          display: block;
          max-width: 156px;
          border-radius: 10px;
          border: 1px solid var(--divider-color);
          background: #fff;
          padding: 8px;
        }
        .dlg-manage-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 12px;
          padding-top: 8px;
          border-top: 1px solid var(--divider-color);
        }
        .meta-list {
          display: grid;
          grid-template-columns: auto 1fr;
          gap: 6px 12px;
          font-size: 0.85rem;
          align-items: baseline;
        }
        .meta-k {
          color: var(--secondary-text-color);
          font-weight: 500;
        }
        .meta-v {
          color: var(--primary-text-color);
          word-break: break-word;
        }
        .door-links {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
        }
        .door-link {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          padding: 2px 8px;
          border-radius: 12px;
          border: 1px solid var(--divider-color);
          background: var(--secondary-background-color);
          color: var(--primary-color);
          font: inherit;
          font-size: 0.8rem;
          font-weight: 500;
          cursor: pointer;
          --mdc-icon-size: 13px;
        }
        .door-link:hover {
          background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent);
        }
        .subtle-link {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          border: none;
          background: transparent;
          padding: 2px 4px;
          color: var(--secondary-text-color);
          font: inherit;
          font-size: 0.78rem;
          cursor: pointer;
          --mdc-icon-size: 13px;
        }
        .subtle-link:hover {
          color: var(--primary-color);
          text-decoration: underline;
        }
        .dlg-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 8px;
          flex-wrap: wrap;
          padding-top: 8px;
          border-top: 1px solid var(--divider-color);
        }
        .dlg-footer-left {
          display: flex;
          gap: 8px;
          flex-wrap: wrap;
        }
      </style>
      <div id="cardRoot"></div>
      <div id="dialogHost"></div>
    `;
  }

  _render() {
    this._ensureShell();
    this._renderCard();
    this._renderDialog();
  }

  _renderCard() {
    const cardRoot = this.shadowRoot.getElementById("cardRoot");
    if (!cardRoot) return;

    const visibleLinks = this._visibleLinks();
    const createOnly = this._config.show_create_form && !this._config.show_active_links;
    const title = this._config.title || "DoorShare";
    const subtitle = createOnly
      ? this._t("tap_to_hand_out")
      : visibleLinks.length
        ? this._t("active_links", { count: visibleLinks.length })
        : this._t("no_active_links");

    cardRoot.innerHTML = `
      <ha-card>
        <div class="card-header ${createOnly ? "clickable" : ""}" id="cardHeader" ${
          createOnly ? 'role="button" tabindex="0"' : ""
        }>
          <div class="header-main">
            <div class="tile-icon" aria-hidden="true">
              <ha-icon icon="mdi:key-chain"></ha-icon>
            </div>
            <div class="tile-info">
              <div class="tile-primary">${esc(title)}</div>
              <div class="tile-secondary">${esc(subtitle)}</div>
            </div>
          </div>
          ${
            this._config.show_create_form
              ? `<button type="button" class="add-btn" id="openCreateBtn" aria-label="${esc(
                  this._t("hand_out_key")
                )}" title="${esc(this._t("hand_out_key"))}">
                   <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>
                   <span>${esc(this._t("hand_out_key"))}</span>
                 </button>`
              : ""
          }
        </div>

        ${
          this._error && !this._modal
            ? `<div class="error" role="alert">${esc(this._error)}</div>`
            : ""
        }

        ${
          this._config.show_active_links
            ? `<div class="links-scroll">
                ${
                  visibleLinks.length
                    ? visibleLinks
                        .map((item) => {
                          const vis = this._keyVisual(item);
                          const doorNames = Array.isArray(item.doors)
                            ? item.doors.map((d) => this._doorName(d)).join(", ")
                            : "";
                          return `
                            <div class="key-tile" role="button" tabindex="0" data-open-key="${esc(
                              item.id
                            )}">
                              <div class="tile-icon ${vis.tone}">
                                <ha-icon icon="${vis.icon}"></ha-icon>
                              </div>
                              <div class="tile-info">
                                <div class="tile-primary">${esc(item.label)}</div>
                                <div class="tile-secondary">
                                  <span>${esc(this._t(`status_${item.status}`))}</span>
                                  ${doorNames ? `<span>· ${esc(doorNames)}</span>` : ""}
                                  <span>· ${esc(
                                    this._t("uses", { count: item.use_count })
                                  )}</span>
                                  ${
                                    !item.pin_required
                                      ? `<span class="badge warn">${esc(
                                          this._t("no_pin")
                                        )}</span>`
                                      : ""
                                  }
                                </div>
                              </div>
                              <ha-icon-button class="row-share-btn" data-share="${esc(
                                item.id
                              )}" label="${esc(this._t("share_short"))}" title="${esc(
                                this._t("share_short")
                              )}">
                                <ha-icon icon="mdi:share-variant"></ha-icon>
                              </ha-icon-button>
                            </div>
                          `;
                        })
                        .join("")
                    : `<div class="empty">${esc(this._t("no_active_links"))}</div>`
                }
              </div>`
            : ""
        }
      </ha-card>
    `;

    this._bindCardEvents();
  }

  _renderDialog() {
    const host = this.shadowRoot.getElementById("dialogHost");
    if (!host) return;

    if (!this._modal) {
      if (host.firstChild) {
        host.innerHTML = "";
      }
      return;
    }

    let modal = host.querySelector("#modal");
    if (!modal) {
      host.innerHTML = `<ha-dialog id="modal"><div id="dialogBody"></div></ha-dialog>`;
      modal = host.querySelector("#modal");
      const onDismiss = () => {
        if (this._modal !== null) {
          this._modal = null;
          this._error = "";
          host.innerHTML = "";
          this._renderCard();
        }
      };
      modal.addEventListener("closed", onDismiss);
      modal.addEventListener("wa-after-hide", onDismiss);
    }
    const body = modal.querySelector("#dialogBody");
    if (!body) return;

    const canNativeShare = typeof navigator.share === "function";

    if (this._modal.mode === "create") {
      const doors = this._availableDoors();
      modal.heading = this._t("hand_out_key");
      body.innerHTML = `
        <form id="createForm" class="dlg-body">
          <div>
            <div class="section-label">${esc(this._t("doors"))}</div>
            <div class="chips" role="group" aria-label="${esc(this._t("doors"))}">
              ${
                doors.length
                  ? doors
                      .map(
                        (d) =>
                          `<button type="button" class="chip ${
                            this._selectedDoors.has(d.id) ? "selected" : ""
                          }" aria-pressed="${
                            this._selectedDoors.has(d.id) ? "true" : "false"
                          }" data-door="${esc(d.id)}">${esc(d.name)}</button>`
                      )
                      .join("")
                  : `<span class="empty">${esc(this._t("no_doors"))}</span>`
              }
            </div>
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
                  <label for="pinRequired">${esc(this._t("require_pin"))}</label>
                  <ha-switch id="pinRequired" ${
                    this._form.pinRequired ? "checked" : ""
                  }></ha-switch>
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

          ${this._error ? `<div class="error" role="alert">${esc(this._error)}</div>` : ""}

          <div class="dlg-footer">
            <ha-button appearance="filled" id="createSubmitBtn" style="width:100%;" ${
              this._loading ? "disabled" : ""
            }>${esc(
              this._loading ? this._t("creating_btn") : this._t("create_btn")
            )}</ha-button>
          </div>
        </form>
      `;
    } else if (this._modal.mode === "detail") {
      const link = this._links.find((l) => l.id === this._modal.linkId);
      if (!link) {
        this._closeModal();
        return;
      }
      modal.heading = link.label || this._t("key_details");
      const doorItems = Array.isArray(link.doors) ? link.doors : [];
      const doorsHtml = doorItems.length
        ? `<div class="door-links">${doorItems
            .map((d) => {
              const name = this._doorName(d);
              const exists = Boolean(this._hass && this._hass.states && this._hass.states[d]);
              return exists
                ? `<button type="button" class="door-link" data-more-info="${esc(d)}">
                     <span>${esc(name)}</span>
                     <ha-icon icon="mdi:open-in-new"></ha-icon>
                   </button>`
                : `<span>${esc(name)}</span>`;
            })
            .join("")}</div>`
        : "-";
      const linkEntityId = this._findLinkEntityId(link.id);
      const validityText = link.valid_until
        ? `${this._formatDt(link.valid_from)} → ${this._formatDt(link.valid_until)}`
        : this._t("dur_permanent");
      const lastUsedText = link.last_used_at
        ? this._formatDt(link.last_used_at)
        : this._t("never_used");
      const share = this._modal.share;

      body.innerHTML = `
        <div class="dlg-body">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <span class="badge ok">${esc(this._t(`status_${link.status}`))}</span>
              ${
                !link.pin_required
                  ? `<span class="badge warn">${esc(this._t("no_pin"))}</span>`
                  : link.pin_state === "pending"
                    ? `<span class="badge ok">${esc(this._t("pin_pending"))}</span>`
                    : `<span class="badge ok">${esc(this._t("pin_set"))}</span>`
              }
            </div>
            ${
              linkEntityId
                ? `<button type="button" class="subtle-link" data-more-info="${esc(
                    linkEntityId
                  )}"><span>${esc(
                    this._t("open_entity")
                  )}</span><ha-icon icon="mdi:open-in-new"></ha-icon></button>`
                : ""
            }
          </div>

          <div class="meta-list">
            <div class="meta-k">${esc(this._t("doors"))}</div>
            <div class="meta-v">${doorsHtml}</div>
            <div class="meta-k">${esc(this._t("validity"))}</div>
            <div class="meta-v">${esc(validityText)}</div>
            <div class="meta-k">${esc(this._t("last_used"))}</div>
            <div class="meta-v">${esc(lastUsedText)} (${esc(
              this._t("uses", { count: link.use_count })
            )})</div>
            ${
              link.note
                ? `<div class="meta-k">${esc(this._t("note"))}</div>
                   <div class="meta-v">${esc(link.note)}</div>`
                : ""
            }
          </div>

          ${this._error ? `<div class="error" role="alert">${esc(this._error)}</div>` : ""}

          <div class="share-bar">
            ${
              canNativeShare
                ? `<ha-button appearance="filled" class="share-primary" id="nativeShareBtn" ${
                    !share ? "disabled" : ""
                  }>
                     <ha-icon slot="start" icon="mdi:share-variant"></ha-icon>
                     <span>${esc(this._t("share_btn"))}</span>
                   </ha-button>`
                : `<ha-button appearance="filled" class="share-primary" id="copyLinkBtn" ${
                    !share ? "disabled" : ""
                  }>
                     <ha-icon slot="start" icon="mdi:content-copy"></ha-icon>
                     <span>${esc(this._t("copy_btn"))}</span>
                   </ha-button>`
            }
            ${
              !share || share.qr
                ? `<ha-icon-button class="action-icon-btn ${
                    this._modal.showQr ? "active" : ""
                  }" id="toggleQrBtn" label="${esc(
                    this._t("qr_btn")
                  )}" title="${esc(this._t("qr_btn"))}" aria-expanded="${
                    this._modal.showQr ? "true" : "false"
                  }" ${!share ? "disabled" : ""}>
                     <ha-icon icon="mdi:qrcode"></ha-icon>
                   </ha-icon-button>`
                : ""
            }
          </div>

          ${
            this._modal.showFallbackUrl && share && share.url
              ? `<input id="fallbackUrlInput" type="text" readonly value="${esc(
                  share.url
                )}">`
              : ""
          }

          ${
            this._modal.showQr && share && share.qr
              ? `<div class="qr-reveal"><img src="${share.qr}" alt="QR Code"></div>`
              : ""
          }

          ${
            this._config.allow_toggle || this._config.allow_revoke
              ? `<div class="dlg-manage-footer">
                  <div>
                    ${
                      this._config.allow_revoke
                        ? `<ha-button appearance="plain" variant="danger" data-revoke="${esc(
                            link.id
                          )}" data-label="${esc(link.label)}">
                             <ha-icon slot="start" icon="mdi:delete-outline"></ha-icon>
                             <span>${esc(this._t("delete_btn"))}</span>
                           </ha-button>`
                        : ""
                    }
                  </div>
                  <div>
                    ${
                      this._config.allow_toggle
                        ? `<ha-button appearance="plain" data-toggle="${esc(
                            link.id
                          )}" data-enabled="${link.enabled ? "0" : "1"}">
                             <ha-icon slot="start" icon="${
                               link.enabled
                                 ? "mdi:pause-circle-outline"
                                 : "mdi:play-circle-outline"
                             }"></ha-icon>
                             <span>${esc(
                               link.enabled
                                 ? this._t("pause_btn")
                                 : this._t("enable_btn")
                             )}</span>
                           </ha-button>`
                        : ""
                    }
                  </div>
                </div>`
              : ""
          }
        </div>
      `;
    }

    modal.open = true;
    modal.setAttribute("open", "");
    this._bindDialogEvents();
  }

  _bindCardEvents() {
    const root = this.shadowRoot;
    const openCreateBtn = root.getElementById("openCreateBtn");
    if (openCreateBtn) {
      openCreateBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        this._openCreateModal();
      });
    }
    const cardHeader = root.getElementById("cardHeader");
    if (cardHeader && this._config.show_create_form && !this._config.show_active_links) {
      cardHeader.addEventListener("click", () => this._openCreateModal());
      cardHeader.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          this._openCreateModal();
        }
      });
    }
    root.querySelectorAll("[data-open-key]").forEach((tile) => {
      const linkId = tile.getAttribute("data-open-key");
      tile.addEventListener("click", () => this._openDetailModal(linkId));
      tile.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          this._openDetailModal(linkId);
        }
      });
    });
    root.querySelectorAll("[data-share]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        this._openDetailModal(btn.getAttribute("data-share"));
      });
    });
  }

  _bindDialogEvents() {
    const body = this.shadowRoot.getElementById("dialogBody");
    if (!body) return;

    body.querySelectorAll("[data-door]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-door");
        if (this._selectedDoors.has(id)) {
          this._selectedDoors.delete(id);
        } else {
          this._selectedDoors.add(id);
        }
        this._renderDialog();
      });
    });

    const dur = body.querySelector("#duration");
    if (dur) {
      dur.addEventListener("change", (e) => {
        this._form.duration = e.target.value;
        this._renderDialog();
      });
    }
    const vf = body.querySelector("#validFrom");
    if (vf) vf.addEventListener("input", (e) => (this._form.validFrom = e.target.value));
    const vu = body.querySelector("#validUntil");
    if (vu) vu.addEventListener("input", (e) => (this._form.validUntil = e.target.value));
    const lbl = body.querySelector("#label");
    if (lbl) lbl.addEventListener("input", (e) => (this._form.label = e.target.value));
    const note = body.querySelector("#note");
    if (note) note.addEventListener("input", (e) => (this._form.note = e.target.value));
    const pinReq = body.querySelector("#pinRequired");
    if (pinReq) {
      pinReq.addEventListener("change", (e) => {
        this._form.pinRequired = e.target.checked;
        if (!this._form.pinRequired) this._form.pin = "";
        this._renderDialog();
      });
    }
    const pin = body.querySelector("#pin");
    if (pin) pin.addEventListener("input", (e) => (this._form.pin = e.target.value));

    const form = body.querySelector("#createForm");
    if (form) form.addEventListener("submit", (e) => this._handleCreate(e));
    const submitBtn = body.querySelector("#createSubmitBtn");
    if (submitBtn) submitBtn.addEventListener("click", (e) => this._handleCreate(e));

    const share = this._modal && this._modal.share;
    const copyBtn = body.querySelector("#copyLinkBtn");
    if (copyBtn && share) {
      copyBtn.addEventListener("click", () => this._copyUrl(share.url, copyBtn));
    }
    const shareBtn = body.querySelector("#nativeShareBtn");
    if (shareBtn && share) {
      shareBtn.addEventListener("click", () =>
        this._nativeShare(share.url, share.label, shareBtn)
      );
    }
    const qrBtn = body.querySelector("#toggleQrBtn");
    if (qrBtn && this._modal) {
      qrBtn.addEventListener("click", () => {
        this._modal.showQr = !this._modal.showQr;
        this._renderDialog();
      });
    }

    body.querySelectorAll("[data-more-info]").forEach((btn) => {
      btn.addEventListener("click", () =>
        this._openMoreInfo(btn.getAttribute("data-more-info"))
      );
    });
    body.querySelectorAll("[data-toggle]").forEach((btn) => {
      btn.addEventListener("click", () =>
        this._handleToggle(
          btn.getAttribute("data-toggle"),
          btn.getAttribute("data-enabled") === "1"
        )
      );
    });
    body.querySelectorAll("[data-revoke]").forEach((btn) => {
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

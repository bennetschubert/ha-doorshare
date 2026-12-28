"""Config flow, options flow, and link subentry flow for DoorShare."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    BooleanSelector,
    DateTimeSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    ALLOWED_DOOR_DOMAINS,
    CONF_ALLOW_NON_ADMIN,
    CONF_BASE_URL,
    CONF_NON_ADMIN_DOORS,
    DOMAIN,
    DURATION_OPTIONS,
    SUBENTRY_TYPE_LINK,
)
from .helpers import (
    build_link_url,
    compute_preset_expiry,
    make_qr_data_uri,
    parse_local_datetime,
)
from .links import ShareLink, hash_pin


def _build_settings_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Optional(
                CONF_BASE_URL,
                default=defaults.get(CONF_BASE_URL, ""),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
            vol.Optional(
                CONF_ALLOW_NON_ADMIN,
                default=bool(defaults.get(CONF_ALLOW_NON_ADMIN, False)),
            ): BooleanSelector(),
            vol.Optional(
                CONF_NON_ADMIN_DOORS,
                default=list(defaults.get(CONF_NON_ADMIN_DOORS, [])),
            ): _door_entity_selector(),
        }
    )


def _clean_settings_input(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_BASE_URL: str(user_input.get(CONF_BASE_URL, "")).strip().rstrip("/"),
        CONF_ALLOW_NON_ADMIN: bool(user_input.get(CONF_ALLOW_NON_ADMIN, False)),
        CONF_NON_ADMIN_DOORS: list(user_input.get(CONF_NON_ADMIN_DOORS, [])),
    }


def _door_entity_selector() -> EntitySelector:
    return EntitySelector(
        EntitySelectorConfig(
            domain=list(ALLOWED_DOOR_DOMAINS),
            multiple=True,
        )
    )


def _parse_flow_dt(raw: Any, field: str, errors: dict[str, str]) -> datetime | None:
    try:
        return parse_local_datetime(raw)
    except ValueError:
        errors[field] = "invalid_time_range"
        return None


def _map_link_error(
    err: ValueError, *, allowed_fields: set[str] | None = None
) -> tuple[str, str]:
    msg = str(err)
    if "already exists" in msg:
        field, code = "label", "duplicate_label"
    elif "PIN" in msg:
        field, code = "pin", "invalid_pin_format"
    elif "door" in msg.lower():
        field, code = "doors", "no_doors_selected"
    else:
        field, code = "valid_until", "invalid_time_range"
    if allowed_fields is not None and field not in allowed_fields:
        return "base", code
    return field, code


class DoorShareConfigFlow(ConfigFlow, domain=DOMAIN):  # type: ignore[call-arg]
    """Handle initial setup of DoorShare."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial configuration step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            cleaned = _clean_settings_input(user_input)
            return self.async_create_entry(title="DoorShare", data=cleaned)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_settings_schema(user_input),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler (integration settings)."""
        return DoorShareOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return supported subentry types (individual share links)."""
        return {SUBENTRY_TYPE_LINK: DoorShareLinkSubentryFlow}


class DoorShareOptionsFlow(OptionsFlow):
    """Edit DoorShare integration-wide settings (doors & public base URL)."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Edit public base URL."""
        cfg = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            cleaned = _clean_settings_input(user_input)
            return self.async_create_entry(title="", data=cleaned)

        return self.async_show_form(
            step_id="init",
            data_schema=_build_settings_schema(user_input or cfg),
        )


class DoorShareLinkSubentryFlow(ConfigSubentryFlow):
    """Create and manage individual DoorShare links as native HA subentries."""

    def __init__(self) -> None:
        self._draft: dict[str, Any] = {}
        self._shown_link: ShareLink | None = None
        self._is_reconfigure: bool = False
        self._pin_was_reset: bool = False

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Create a new temporary or permanent door-access link."""
        entry = self._get_entry()
        runtime = getattr(entry, "runtime_data", None)
        if runtime is None:
            return self.async_abort(reason="entry_not_loaded")

        errors: dict[str, str] = {}
        if user_input is not None:
            selected_doors = list(user_input.get("doors", []))
            raw_pin = str(user_input.get("pin", "")).strip()
            if not selected_doors:
                errors["doors"] = "no_doors_selected"
            elif raw_pin and (
                not (4 <= len(raw_pin) <= 6 and raw_pin.isascii() and raw_pin.isdigit())
            ):
                errors["pin"] = "invalid_pin_format"
            else:
                duration = str(user_input.get("duration", "15m"))
                clean_label = str(user_input.get("label", "")).strip() or "Guest"
                if any(
                    item.label.casefold() == clean_label.casefold()
                    for item in runtime.registry.list_links()
                ):
                    errors["label"] = "duplicate_label"
                elif duration == "custom":
                    self._draft = {
                        "doors": selected_doors,
                        "label": clean_label,
                        "note": str(user_input.get("note", "")).strip(),
                        "pin_required": bool(user_input.get("pin_required", False))
                        or bool(raw_pin),
                        "pin": raw_pin or None,
                    }
                    return await self.async_step_custom()
                else:
                    valid_until = compute_preset_expiry(duration)
                    pin_hash = (
                        await self.hass.async_add_executor_job(hash_pin, raw_pin)
                        if raw_pin
                        else None
                    )
                    try:
                        link = runtime.registry.create_link(
                            label=clean_label,
                            doors=selected_doors,
                            valid_until=valid_until,
                            pin_required=bool(user_input.get("pin_required", False)),
                            pin_hash=pin_hash,
                            note=str(user_input.get("note", "")).strip(),
                        )
                    except ValueError as err:
                        field_key, err_code = _map_link_error(
                            err,
                            allowed_fields={"doors", "label", "pin"},
                        )
                        errors[field_key] = err_code
                    else:
                        await runtime.async_save()
                        self._shown_link = link
                        self._is_reconfigure = False
                        return await self.async_step_show_link()

        schema = vol.Schema(
            {
                vol.Required("doors", default=[]): _door_entity_selector(),
                vol.Required("duration", default="15m"): SelectSelector(
                    SelectSelectorConfig(
                        options=list(DURATION_OPTIONS),
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key="duration",
                    )
                ),
                vol.Optional("label", default=""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Optional("note", default=""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
                vol.Optional("pin_required", default=False): BooleanSelector(),
                vol.Optional("pin", default=""): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_custom(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Pick explicit start/end timestamps for a custom-duration link."""
        entry = self._get_entry()
        runtime = getattr(entry, "runtime_data", None)
        if runtime is None:
            return self.async_abort(reason="entry_not_loaded")

        errors: dict[str, str] = {}
        if user_input is not None:
            valid_from = _parse_flow_dt(
                user_input.get("valid_from"), "valid_from", errors
            )
            valid_until = _parse_flow_dt(
                user_input.get("valid_until"), "valid_until", errors
            )
            if not errors and valid_until is None:
                errors["valid_until"] = "invalid_time_range"
            elif not errors:
                draft_pin = str(self._draft.get("pin") or "").strip()
                pin_hash = (
                    await self.hass.async_add_executor_job(hash_pin, draft_pin)
                    if draft_pin
                    else None
                )
                try:
                    link = runtime.registry.create_link(
                        label=self._draft["label"],
                        doors=self._draft["doors"],
                        valid_from=valid_from,
                        valid_until=valid_until,
                        pin_required=self._draft["pin_required"],
                        pin_hash=pin_hash,
                        note=self._draft.get("note", ""),
                    )
                except ValueError as err:
                    field_key, err_code = _map_link_error(
                        err, allowed_fields={"valid_from", "valid_until"}
                    )
                    errors[field_key] = err_code
                else:
                    await runtime.async_save()
                    self._shown_link = link
                    self._is_reconfigure = False
                    return await self.async_step_show_link()

        schema = vol.Schema(
            {
                vol.Optional("valid_from"): DateTimeSelector(),
                vol.Required("valid_until"): DateTimeSelector(),
            }
        )
        return self.async_show_form(
            step_id="custom",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_show_link(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Display the saved share link & QR code, then finish the flow."""
        link = self._shown_link
        if link is None:
            return self.async_abort(reason="link_not_found")

        if user_input is not None:
            if self._is_reconfigure:
                reason = "pin_reset" if self._pin_was_reset else "done"
                return self.async_abort(reason=reason)
            return self.async_create_entry(
                title=link.label,
                data={"link_id": link.id},
                unique_id=link.id,
            )

        entry = self._get_entry()
        url = build_link_url(self.hass, entry, link)
        schema = vol.Schema(
            {
                vol.Optional("url", default=url): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                )
            }
        )
        return self.async_show_form(
            step_id="show_link",
            data_schema=schema,
            description_placeholders={
                "label": link.label,
                "qr_code": f"![QR Code]({make_qr_data_uri(url, min_width=460)})",
            },
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Step 1: edit all link settings, save, then show QR & share URL."""
        entry = self._get_entry()
        runtime = getattr(entry, "runtime_data", None)
        if runtime is None:
            return self.async_abort(reason="entry_not_loaded")

        subentry = self._get_reconfigure_subentry()
        link_id = str(subentry.data.get("link_id") or subentry.unique_id or "")
        link = next(
            (item for item in runtime.registry.list_links() if item.id == link_id),
            None,
        )
        if link is None:
            return self.async_abort(reason="link_not_found")

        errors: dict[str, str] = {}
        if user_input is not None:
            selected_doors = list(user_input.get("doors", []))
            raw_pin = str(user_input.get("pin", "")).strip()
            valid_from = (
                _parse_flow_dt(user_input.get("valid_from"), "valid_from", errors)
                or link.valid_from
            )
            valid_until = _parse_flow_dt(
                user_input.get("valid_until"), "valid_until", errors
            )

            if not selected_doors:
                errors["doors"] = "no_doors_selected"
            elif raw_pin and (
                not (4 <= len(raw_pin) <= 6 and raw_pin.isascii() and raw_pin.isdigit())
            ):
                errors["pin"] = "invalid_pin_format"
            elif not errors and valid_until is not None and valid_until <= valid_from:
                errors["valid_until"] = "invalid_time_range"
            elif not errors:
                new_label = str(user_input.get("label", "")).strip() or "Guest"
                new_note = str(user_input.get("note", "")).strip()
                new_pin_required = bool(user_input.get("pin_required", False)) or bool(
                    raw_pin
                )
                label_changed = new_label != link.label

                try:
                    await runtime.async_update_link(
                        link.id,
                        doors=selected_doors,
                        label=new_label,
                        note=new_note,
                        valid_from=valid_from,
                        valid_until=valid_until,
                        pin_required=new_pin_required,
                        pin=raw_pin or None,
                    )
                except ValueError as err:
                    field_key, err_code = _map_link_error(
                        err,
                        allowed_fields={
                            "doors",
                            "label",
                            "pin",
                            "valid_from",
                            "valid_until",
                        },
                    )
                    errors[field_key] = err_code
                else:
                    if label_changed:
                        runtime.suppress_reload = True
                        try:
                            self.hass.config_entries.async_update_subentry(
                                entry, subentry, title=new_label
                            )
                        finally:
                            runtime.suppress_reload = False

                    self._pin_was_reset = False
                    if user_input.get("reset_pin") and new_pin_required and not raw_pin:
                        await runtime.async_reset_pin(link.id)
                        self._pin_was_reset = True

                    self._shown_link = link
                    self._is_reconfigure = True
                    return await self.async_step_show_link()

        default_valid_from = dt_util.as_local(link.valid_from).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        fields: dict[Any, Any] = {
            vol.Required("doors", default=list(link.doors)): _door_entity_selector(),
            vol.Optional("label", default=link.label): TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Optional("note", default=link.note): TextSelector(
                TextSelectorConfig(type=TextSelectorType.TEXT)
            ),
            vol.Optional("valid_from", default=default_valid_from): DateTimeSelector(),
            (
                vol.Optional(
                    "valid_until",
                    default=dt_util.as_local(link.valid_until).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                )
                if link.valid_until is not None
                else vol.Optional("valid_until")
            ): DateTimeSelector(),
            vol.Optional("pin_required", default=link.pin_required): BooleanSelector(),
            vol.Optional("pin", default=""): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
        if link.pin_required:
            fields[vol.Optional("reset_pin", default=False)] = BooleanSelector()

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(fields),
            errors=errors,
        )

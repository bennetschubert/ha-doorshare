"""Config and options flow for the DoorShare integration."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    BooleanSelector,
    DateTimeSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util
import voluptuous as vol

from . import build_link_url, resolve_door_info
from .const import (
    CONF_BASE_URL,
    CONF_DOORS,
    DOMAIN,
)
from .links import ShareLink

DURATION_OPTIONS = ["15m", "1h", "today", "weekend", "permanent", "custom"]
ACTION_OPTIONS = ["show", "reset_pin", "revoke"]


def _build_settings_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Required(
                CONF_DOORS, default=defaults.get(CONF_DOORS, [])
            ): EntitySelector(
                EntitySelectorConfig(
                    domain=["lock", "button", "cover", "script", "switch"],
                    multiple=True,
                )
            ),
            vol.Optional(
                CONF_BASE_URL,
                default=defaults.get(CONF_BASE_URL, ""),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        }
    )


def _clean_settings_input(user_input: dict[str, Any]) -> dict[str, Any]:
    return {
        CONF_DOORS: list(user_input.get(CONF_DOORS, [])),
        CONF_BASE_URL: str(user_input.get(CONF_BASE_URL, "")).strip().rstrip("/"),
    }


def _compute_preset_window(preset: str) -> tuple[datetime | None, datetime | None]:
    now_local = dt_util.now()
    if preset == "15m":
        return None, (now_local + timedelta(minutes=15)).astimezone(UTC)
    if preset == "1h":
        return None, (now_local + timedelta(hours=1)).astimezone(UTC)
    if preset == "today":
        end = now_local.replace(hour=23, minute=59, second=59, microsecond=0)
        return None, end.astimezone(UTC)
    if preset == "weekend":
        days_until_sunday = (6 - now_local.weekday()) % 7 or 7
        end = (now_local + timedelta(days=days_until_sunday)).replace(
            hour=23, minute=59, second=59, microsecond=0
        )
        return None, end.astimezone(UTC)
    return None, None


def _parse_local_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    result: datetime = parsed.astimezone(UTC)
    return result


def _format_expiry(link: ShareLink) -> str:
    if link.valid_until is None:
        return "Permanent"
    local_end = dt_util.as_local(link.valid_until)
    return str(local_end.strftime("%Y-%m-%d %H:%M"))


def _make_qr_markdown(url: str) -> str:
    """Return a Markdown image with an inline SVG QR code (dark-mode safe)."""
    try:
        import segno
    except ImportError:
        return ""
    uri = segno.make(url).svg_data_uri(
        scale=5, border=2, light="#ffffff", dark="#000000"
    )
    return f"![QR Code]({uri})"


class DoorShareConfigFlow(ConfigFlow, domain=DOMAIN):  # type: ignore[call-arg]
    """Handle initial setup of DoorShare."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial configuration step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        if user_input is not None:
            cleaned = _clean_settings_input(user_input)
            if not cleaned[CONF_DOORS]:
                errors[CONF_DOORS] = "no_doors_selected"
            else:
                return self.async_create_entry(title="DoorShare", data=cleaned)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_settings_schema(user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return DoorShareOptionsFlow()


class DoorShareOptionsFlow(OptionsFlow):
    """Menu-driven link management and settings inside HA integration config."""

    def __init__(self) -> None:
        self._draft: dict[str, Any] = {}
        self._shown_link: ShareLink | None = None

    def _current_config(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    def _link_url(self, link: ShareLink) -> str:
        return build_link_url(self.hass, self.config_entry, link)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Show the main DoorShare management menu."""
        return self.async_show_menu(
            step_id="init",
            menu_options=["create_link", "manage_links", "settings"],
        )

    async def async_step_create_link(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Create a new temporary or permanent door-access link."""
        cfg = self._current_config()
        door_ids = list(cfg.get(CONF_DOORS, []))
        door_info = resolve_door_info(self.hass, door_ids)
        door_options = [
            SelectOptionDict(value=d["entity_id"], label=d["name"])
            for d in door_info
        ]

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
                if duration == "custom":
                    self._draft = {
                        "doors": selected_doors,
                        "label": str(user_input.get("label", "")).strip() or "Guest",
                        "note": str(user_input.get("note", "")).strip(),
                        "pin_required": bool(user_input.get("pin_required", False))
                        or bool(raw_pin),
                        "pin": raw_pin or None,
                    }
                    return await self.async_step_create_link_custom()

                valid_from, valid_until = _compute_preset_window(duration)
                runtime = self.config_entry.runtime_data
                link = await runtime.async_create_link(
                    label=str(user_input.get("label", "")).strip() or "Guest",
                    doors=selected_doors,
                    valid_from=valid_from,
                    valid_until=valid_until,
                    pin_required=bool(user_input.get("pin_required", False)),
                    pin=raw_pin or None,
                    note=str(user_input.get("note", "")).strip(),
                )
                self._shown_link = link
                return await self.async_step_show_link()

        default_doors = [door_ids[0]] if door_ids else []
        schema = vol.Schema(
            {
                vol.Required("doors", default=default_doors): SelectSelector(
                    SelectSelectorConfig(
                        options=door_options,
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Required("duration", default="15m"): SelectSelector(
                    SelectSelectorConfig(
                        options=DURATION_OPTIONS,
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
                    TextSelectorConfig(type=TextSelectorType.TEXT)
                ),
            }
        )
        return self.async_show_form(
            step_id="create_link",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_create_link_custom(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Pick explicit start/end timestamps for a custom-duration link."""
        errors: dict[str, str] = {}
        if user_input is not None:
            valid_from = _parse_local_datetime(user_input.get("valid_from"))
            valid_until = _parse_local_datetime(user_input.get("valid_until"))
            if valid_until is None:
                errors["valid_until"] = "invalid_time_range"
            else:
                try:
                    runtime = self.config_entry.runtime_data
                    link = await runtime.async_create_link(
                        label=self._draft["label"],
                        doors=self._draft["doors"],
                        valid_from=valid_from,
                        valid_until=valid_until,
                        pin_required=self._draft["pin_required"],
                        pin=self._draft.get("pin"),
                        note=self._draft.get("note", ""),
                    )
                except ValueError:
                    errors["valid_until"] = "invalid_time_range"
                else:
                    self._shown_link = link
                    return await self.async_step_show_link()

        schema = vol.Schema(
            {
                vol.Optional("valid_from"): DateTimeSelector(),
                vol.Required("valid_until"): DateTimeSelector(),
            }
        )
        return self.async_show_form(
            step_id="create_link_custom",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_show_link(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Display the generated or selected share link for easy copying."""
        if user_input is not None or self._shown_link is None:
            return self.async_abort(reason="done")

        url = self._link_url(self._shown_link)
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
                "label": self._shown_link.label,
                "qr_code": _make_qr_markdown(url),
            },
        )

    async def async_step_manage_links(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Inspect, reset PIN, or revoke active links."""
        runtime = self.config_entry.runtime_data
        active = runtime.registry.list_links()

        if not active:
            return self.async_abort(reason="no_active_links")

        door_names = {
            d["entity_id"]: d["name"]
            for d in resolve_door_info(
                self.hass, list(self._current_config().get(CONF_DOORS, []))
            )
        }

        link_by_id = {link.id: link for link in active}
        link_options: list[SelectOptionDict] = []
        for link in active:
            doors_str = ", ".join(door_names.get(d, d) for d in link.doors)
            pin_str = f" • PIN: {link.pin_state}" if link.pin_required else ""
            label = (
                f"{link.label} ({doors_str} • {_format_expiry(link)} "
                f"• {link.use_count}×{pin_str})"
            )
            link_options.append(SelectOptionDict(value=link.id, label=label))

        errors: dict[str, str] = {}
        if user_input is not None:
            link_id = str(user_input.get("link_id", ""))
            action = str(user_input.get("action", "show"))
            selected = link_by_id.get(link_id)

            if selected is None:
                errors["link_id"] = "link_not_found"
            elif action == "show":
                self._shown_link = selected
                return await self.async_step_show_link()
            elif action == "reset_pin":
                if not await runtime.async_reset_pin(link_id):
                    errors["action"] = "pin_not_enabled"
                else:
                    return self.async_abort(reason="pin_reset")
            elif action == "revoke":
                await runtime.async_revoke_link(link_id)
                return self.async_abort(reason="link_revoked")

        schema = vol.Schema(
            {
                vol.Required("link_id", default=active[0].id): SelectSelector(
                    SelectSelectorConfig(
                        options=link_options,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required("action", default="show"): SelectSelector(
                    SelectSelectorConfig(
                        options=ACTION_OPTIONS,
                        mode=SelectSelectorMode.LIST,
                        translation_key="link_action",
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="manage_links",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Update configured doors, notification service, and base URL."""
        current = self._current_config()
        errors: dict[str, str] = {}

        if user_input is not None:
            cleaned = _clean_settings_input(user_input)
            if not cleaned[CONF_DOORS]:
                errors[CONF_DOORS] = "no_doors_selected"
            else:
                return self.async_create_entry(title="", data=cleaned)

        return self.async_show_form(
            step_id="settings",
            data_schema=_build_settings_schema(user_input or current),
            errors=errors,
        )

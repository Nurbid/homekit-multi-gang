"""HAP structure only: one accessory, several independently named Switch services."""

from __future__ import annotations

from collections.abc import Callable

from pyhap.accessory import Accessory, Bridge
from pyhap.characteristic import CharacteristicError
from pyhap.const import CATEGORY_SWITCH, HAP_SERVER_STATUS
from pyhap.accessory_driver import AccessoryDriver

from .const import GROUP_AID, NAME, VERSION


class PrivatePairingBridge(Bridge):
    """Don't print the pairing secret into Home Assistant's stdout log."""

    def setup_message(self) -> None:
        """The config entry creates an HA notification instead."""


class MultiGangAccessory(Accessory):
    """Equal sibling switches, not an all-on/all-off group or multiple accessories."""

    category = CATEGORY_SWITCH

    def __init__(self, driver, name: str, serial: str, members: list[dict],
                 write: Callable[[str, bool], None]):
        super().__init__(driver, name, aid=GROUP_AID)
        self.set_info_service(manufacturer="Home Assistant community", model=NAME,
                              serial_number=serial, firmware_revision=VERSION)
        self.on_chars = {}
        self.confirmed: dict[str, bool | None] = {}
        self.last_known: dict[str, bool] = {}
        for member in members:
            entity_id = member["entity_id"]
            # Name is optional in the HAP Switch service; add before IID allocation.
            service = self.add_preload_service("Switch", chars=["Name"], unique_id=entity_id)
            service.configure_char("Name", value=member["name"])
            on = service.configure_char("On", setter_callback=self._setter(entity_id, write))
            on.set_value(False, should_notify=False)
            self.on_chars[entity_id] = on
            self.confirmed[entity_id] = None
            self.last_known[entity_id] = False
        # Add display names after allocating every legacy service/characteristic IID.
        # Existing Home controllers can keep their switch references on upgrade.
        for member in members:
            service = self.on_chars[member["entity_id"]].service
            configured = driver.loader.get_char("ConfiguredName")
            configured.set_value(member["name"], should_notify=False)
            service.add_characteristic(configured)
            configured.broker = self
            self.iid_manager.assign(configured)
        # No primary switch: all services are peers. Apple Home determines presentation.

    def _setter(self, entity_id, write):
        def setter(value):
            try:
                write(entity_id, bool(value))
            except Exception as err:
                # pyhap assigns the requested value before calling its setter.
                # Restore the last confirmed state if the command cannot be queued.
                self.on_chars[entity_id].set_value(self.last_known[entity_id])
                raise CharacteristicError("Entity command rejected") from err
        return setter

    def sync(self, entity_id: str, value: bool | None, *, notify: bool = True) -> None:
        """Server-originated set_value never invokes the client-write callback."""
        self.confirmed[entity_id] = value
        if value is not None:
            self.last_known[entity_id] = value
            self.on_chars[entity_id].set_value(value, should_notify=notify)
        else:
            self.on_chars[entity_id].set_value(self.last_known[entity_id], should_notify=notify)

    def unavailable_iids(self) -> set[int]:
        return {self.iid_manager.get_iid(self.on_chars[entity_id])
                for entity_id, value in self.confirmed.items() if value is None}


class MultiGangDriver(AccessoryDriver):
    """Use standard HAP pairing and report per-switch communication errors."""

    group: MultiGangAccessory | None = None
    pairing_changed: Callable[[], None] | None = None

    def get_characteristics(self, char_ids):
        result = super().get_characteristics(char_ids)
        if self.group is not None:
            unavailable = self.group.unavailable_iids()
            for characteristic in result["characteristics"]:
                if characteristic["aid"] == GROUP_AID and characteristic["iid"] in unavailable:
                    characteristic.pop("value", None)
                    characteristic["status"] = HAP_SERVER_STATUS.SERVICE_COMMUNICATION_FAILURE
        return result

    def pair(self, client_username_bytes, client_public, client_permissions):
        success = super().pair(client_username_bytes, client_public, client_permissions)
        if success and self.pairing_changed:
            self.pairing_changed()
        return success

    def unpair(self, client_uuid):
        super().unpair(client_uuid)
        if self.pairing_changed:
            self.pairing_changed()

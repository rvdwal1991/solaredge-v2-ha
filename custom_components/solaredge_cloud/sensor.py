"""Sensors for SolarEdge Cloud."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfMass
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import SolarEdgeCloudConfigEntry
from .const import DOMAIN
from .coordinator import SolarEdgeCloudCoordinator


@dataclass(frozen=True, kw_only=True)
class SolarEdgeSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]
    attr_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    # Only created once SolarEdge reports a value (e.g. needs a meter or battery).
    optional: bool = False


def _energy(key: str, optional: bool = False) -> SolarEdgeSensorDescription:
    return SolarEdgeSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda d, key=key: d.get(key),
        optional=optional,
    )


SENSORS = (
    _energy("energy_today"),
    _energy("grid_export_today", optional=True),
    _energy("grid_import_today", optional=True),
    _energy("consumption_today", optional=True),
    _energy("self_consumption_today", optional=True),
    _energy("to_storage_today", optional=True),
    _energy("from_storage_today", optional=True),
    _energy("energy_this_month"),
    _energy("energy_this_year"),
    _energy("lifetime_energy"),
    SolarEdgeSensorDescription(
        key="specific_yield_today",
        translation_key="specific_yield_today",
        native_unit_of_measurement="kWh/kWp",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda d: d.get("specific_yield_today"),
    ),
    SolarEdgeSensorDescription(
        key="specific_yield_this_month",
        translation_key="specific_yield_this_month",
        native_unit_of_measurement="kWh/kWp",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.get("specific_yield_this_month"),
    ),
    SolarEdgeSensorDescription(
        key="open_alerts",
        translation_key="open_alerts",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("open_alerts"),
        attr_fn=lambda d: {"alerts": d.get("alerts", [])},
    ),
    SolarEdgeSensorDescription(
        key="co2_avoided",
        translation_key="co2_avoided",
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("co2_avoided"),
        attr_fn=lambda d: {"equivalent_ev_km": d.get("ev_km")},
    ),
    SolarEdgeSensorDescription(
        key="optimizer_count",
        translation_key="optimizer_count",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("optimizer_count"),
        attr_fn=lambda d: {"models": d.get("optimizer_models"), "inverters": d.get("inverters")},
    ),
    SolarEdgeSensorDescription(
        key="credits_remaining",
        translation_key="credits_remaining",
        native_unit_of_measurement="credits",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("credits_remaining"),
        attr_fn=lambda d: d.get("credits", {}),
        optional=True,
    ),
    SolarEdgeSensorDescription(
        key="site_status",
        translation_key="site_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("site_status"),
        attr_fn=lambda d: {"peak_power_kwp": d.get("peak_power"), "site_name": d.get("site_name")},
    ),
    SolarEdgeSensorDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("last_update"),
    ),
)


def site_device_info(coordinator: SolarEdgeCloudCoordinator) -> DeviceInfo:
    """One device per site; model and firmware of the (first) inverter."""
    inverter = next(iter(coordinator.data.get("inverters") or []), {})
    return DeviceInfo(
        identifiers={(DOMAIN, coordinator.site_id)},
        manufacturer="SolarEdge",
        name=f"SolarEdge site {coordinator.site_id}",
        model=inverter.get("model"),
        sw_version=inverter.get("firmware"),
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SolarEdgeCloudConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    registry = er.async_get(hass)

    def wanted(description: SolarEdgeSensorDescription) -> bool:
        if not description.optional or description.value_fn(coordinator.data) is not None:
            return True
        # Keep entities that exist already, so a temporary gap doesn't orphan them.
        unique_id = f"{coordinator.site_id}_{description.key}"
        return registry.async_get_entity_id(SENSOR_DOMAIN, DOMAIN, unique_id) is not None

    pending = list(SENSORS)

    @callback
    def add_wanted() -> None:
        """Add the sensors that have data; optional ones may follow later."""
        if new := [d for d in pending if wanted(d)]:
            for description in new:
                pending.remove(description)
            async_add_entities(SolarEdgeCloudSensor(coordinator, d) for d in new)

    add_wanted()
    entry.async_on_unload(coordinator.async_add_listener(add_wanted))


class SolarEdgeCloudSensor(CoordinatorEntity[SolarEdgeCloudCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: SolarEdgeSensorDescription

    def __init__(
        self, coordinator: SolarEdgeCloudCoordinator, description: SolarEdgeSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.site_id}_{description.key}"
        self._attr_device_info = site_device_info(coordinator)

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attr_fn:
            return self.entity_description.attr_fn(self.coordinator.data)
        return None

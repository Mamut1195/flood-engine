"""Own the process-wide Pint application registry."""

from __future__ import annotations

from collections.abc import Callable
from threading import Lock
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from pint import Quantity, UnitRegistry


_APPLICATION_REGISTRY: object | None = None
_REGISTRY_LOCK = Lock()


def get_application_registry() -> UnitRegistry[float]:
    """Create and publish the sole Pint registry on first boundary use."""
    global _APPLICATION_REGISTRY

    if _APPLICATION_REGISTRY is None:
        with _REGISTRY_LOCK:
            if _APPLICATION_REGISTRY is None:
                from pint import UnitRegistry, set_application_registry

                # The project contract selects Pint and one application
                # registry.  Keeping this constructor in this module prevents
                # scientific namespaces from creating another registry.
                # ``None`` avoids loading a definition file; the core defines
                # its canonical SI vocabulary plus a curated display
                # vocabulary of exact definitions only.
                registry: UnitRegistry[float] = UnitRegistry(None)
                registry.define("meter = [length] = m")
                registry.define("second = [time] = s")
                registry.define("kilogram = [mass] = kg")
                registry.define("pascal = kilogram / meter / second ** 2 = Pa")
                # Curated display vocabulary.  Every definition below is an
                # exact metrological multiple, not an empirical value:
                # BIPM SI Brochure, 9th edition (2019), table 8 (minute,
                # hour, day, hectare, litre) and the SI prefix table
                # (milli, centi, kilo).  No other display unit may be added
                # without its cited exact definition (M1-T01 spec §3).
                registry.define("minute = 60 * second = min")
                registry.define("hour = 60 * minute = hr")
                registry.define("day = 24 * hour = d")
                registry.define("millimeter = meter / 1000 = mm")
                registry.define("centimeter = meter / 100 = cm")
                registry.define("kilometer = 1000 * meter = km")
                registry.define("hectare = 10000 * meter ** 2 = ha")
                registry.define("liter = meter ** 3 / 1000 = L")
                cast(
                    Callable[[UnitRegistry[float]], None],
                    set_application_registry,
                )(registry)
                _APPLICATION_REGISTRY = registry

    from pint import UnitRegistry

    return cast(UnitRegistry[float], _APPLICATION_REGISTRY)


def get_quantity_type() -> type[Quantity[float]]:
    """Return the Quantity class bound to the sole application registry."""
    from pint import Quantity

    return cast(type[Quantity[float]], get_application_registry().Quantity)


if TYPE_CHECKING:
    APPLICATION_REGISTRY: UnitRegistry[float]
    ureg: UnitRegistry[float]
    Q_: type[Quantity[float]]


def __getattr__(name: str) -> object:
    """Expose registry aliases lazily without import-time dependency effects."""
    if name == "APPLICATION_REGISTRY" or name == "ureg":
        registry = get_application_registry()
        globals()[name] = registry
        return registry
    if name == "Q_":
        quantity_type = get_quantity_type()
        globals()[name] = quantity_type
        return quantity_type
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "APPLICATION_REGISTRY",
    "Q_",
    "get_application_registry",
    "get_quantity_type",
    "ureg",
]

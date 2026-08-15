"""Semantic Pint quantity aliases used at the engine boundary."""

from __future__ import annotations

from pint import Quantity

# Pint's generic Quantity annotation carries the scalar magnitude type.  The
# aliases below are semantic names only; runtime dimensionality is checked by
# the corresponding ingress functions in ``canonical.py``.
type QuantityFloat = Quantity[float]
type Length = QuantityFloat
type Area = QuantityFloat
type Duration = QuantityFloat
type Mass = QuantityFloat
type Pressure = QuantityFloat
type Discharge = QuantityFloat
type Speed = QuantityFloat
type Acceleration = QuantityFloat
type RainfallIntensity = QuantityFloat

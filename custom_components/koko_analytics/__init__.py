"""The Koko Analytics integration.

Brings statistics from WordPress sites running the Koko Analytics plugin
into Home Assistant. The config flow, sensors and card arrive in later
releases; this module only provides the package skeleton for now.
"""

from .const import DOMAIN

__all__ = ["DOMAIN"]

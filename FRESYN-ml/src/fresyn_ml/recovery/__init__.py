"""Module A: recover demand hidden by stock-outs."""

from .hourly_profile import RecoveryConfig, load_recovery_config, recover_demand

__all__ = ["RecoveryConfig", "load_recovery_config", "recover_demand"]

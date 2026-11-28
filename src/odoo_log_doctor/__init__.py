"""Explain the problems in an Odoo server log: group repeats, find the module, give the cause and fix."""

from .doctor import Problem, diagnose, diagnose_text

__version__ = "0.2.0"
__all__ = ["Problem", "__version__", "diagnose", "diagnose_text"]

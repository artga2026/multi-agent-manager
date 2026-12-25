"""Multi-Agent Manager — watch providers, switch models, create verified skills."""
__version__ = "1.0.0"
from .providers import Provider, demo_providers, load_providers
from .health import HealthMonitor, Status
from .router import Router, RouteResult
from .factory import SkillFactory, SkillSpec
from .audit import audit_text, audit_folder
__all__ = ["Provider","demo_providers","load_providers","HealthMonitor","Status","Router","RouteResult","SkillFactory","SkillSpec","audit_text","audit_folder","__version__"]

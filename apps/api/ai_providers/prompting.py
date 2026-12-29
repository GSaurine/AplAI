from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from apps.api.ai_providers.base import CapabilityTier

_PROMPTS_DIR = Path(__file__).parent / "prompts"
_env = Environment(loader=FileSystemLoader(_PROMPTS_DIR), autoescape=select_autoescape(enabled_extensions=()))


def render_prompt(task: str, tier: CapabilityTier, **context) -> str:
    variant = "compact" if tier == "local_small" else "full"
    template = _env.get_template(f"{task}_{variant}.jinja")
    return template.render(**context)

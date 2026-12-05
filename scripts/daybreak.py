"""Violet daybreak theme: the retro terminal at dawn, night violet into a peach sunrise."""
from functools import partial

import retro

PALETTE = {
    "bg": "#120d1f",
    "bar": "#1b1330",
    "border": "#3a2d5c",
    "text": "#f3eaff",
    "muted": "#9a89bd",
    "accent": "#d8b4fe",
    "ramp": ["#3b1f78", "#7c3aed", "#c084fc", "#f472b6", "#fdba74"],
    "off": "#1d1533",
    "lights": ["#f472b6", "#fdba74", "#c084fc"],
    "round_lights": True,
    "scanlines": False,
}

contributions_card = partial(retro.contributions_card, p=PALETTE)
stats_card = partial(retro.stats_card, p=PALETTE)
languages_card = partial(retro.languages_card, p=PALETTE)

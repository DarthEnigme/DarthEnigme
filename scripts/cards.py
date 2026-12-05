#!/usr/bin/env python3
"""Render the profile stats cards in every theme.

Usage: GITHUB_TOKEN=... python scripts/cards.py [out_dir]
Writes <out_dir>/<theme>/{contributions,stats,languages}.svg
"""
import os
import sys

import glass
import retro
import terminal
import daybreak
from github_data import fetch

THEMES = {"glass": glass, "retro": retro, "terminal": terminal, "daybreak": daybreak}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "cards"
    user, counts, today = fetch()
    for name, theme in THEMES.items():
        folder = os.path.join(out, name)
        os.makedirs(folder, exist_ok=True)
        cards = {
            "contributions": theme.contributions_card(user, counts, today),
            "stats": theme.stats_card(user),
            "languages": theme.languages_card(user),
        }
        for card, svg in cards.items():
            with open(os.path.join(folder, f"{card}.svg"), "w", encoding="utf-8") as f:
                f.write(svg)
    print("wrote", ", ".join(THEMES), "cards to", out)


if __name__ == "__main__":
    main()

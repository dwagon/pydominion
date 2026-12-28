#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Transportation"""

import unittest
from typing import Any

from dominion import Card, Game, Project, Player, Piles, OptionKeys


###############################################################################
class Project_Transportation(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "When you gain a card costing $5 or more, gain a Cart."
        self.name = "Transportation"
        self.cost = 5
        self.required_cards = [("Card", "Cart")]

    def hook_gain_card(self, game: "Game.Game", player: "Player.Player", card: "Card.Card") -> dict[OptionKeys, Any]:
        """When you gain a card costing $5 or more, gain a Cart."""
        if card.cost >= 5:
            player.output(f"Gained a Cart from Transportation")
            player.gain_card("Cart")
        return {}


###############################################################################
class Test_Transportation(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Transportation"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_play_cheap(self):
        """Gain a cheap card"""
        self.plr.assign_project("Transportation")
        self.plr.gain_card("Silver")
        self.assertNotIn("Cart", self.plr.piles[Piles.DISCARD])

    def test_play_expensive(self):
        """Gain an expensive card"""
        self.plr.assign_project("Transportation")
        self.plr.gain_card("Gold")
        self.assertIn("Cart", self.plr.piles[Piles.DISCARD])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

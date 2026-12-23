#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Cairn"""

import unittest
from typing import Any

from dominion import Card, Game, Project, OptionKeys, Player, Piles


###############################################################################
class Project_Cairn(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "When you trash a card, +1 Card."
        self.name = "Cairn"
        self.cost = 4

    def hook_trash_card(self, game: "Game.Game", player: "Player.Player", card: "Card.Card") -> dict[OptionKeys, Any]:
        """When you trash a card, +1 Card."""
        player.output("Cairn causes you to pick up a card")
        player.pickup_cards(num=1)
        return {}


###############################################################################
class Test_Cairn(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Cairn"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_trash(self):
        self.plr.assign_project("Cairn")
        copper = self.g.get_card_from_pile("Copper")
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.trash_card(copper)
        self.g.print_state()
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 1)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

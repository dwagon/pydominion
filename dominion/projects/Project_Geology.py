#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Geology"""

import unittest
from typing import Any

from dominion import Card, Game, Project, Player, Piles, OptionKeys, NoCardException

GEOLOGY = "geology"
# player.specials[GEOLOGY] is true if it has been used this turn, false otherwise


###############################################################################
class Project_Geology(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "The first time you gain a Treasure each turn, gain a Gold."
        self.name = "Geology"
        self.cost = 6

    def hook_gain_card(self, game: "Game.Game", player: "Player.Player", card: "Card.Card") -> dict[OptionKeys, Any]:
        if GEOLOGY not in player.specials:
            player.specials[GEOLOGY] = False
        if card.isTreasure() and not player.specials[GEOLOGY]:
            player.specials[GEOLOGY] = True
            try:
                player.gain_card("Gold")
                player.output("Gained a Gold from Geology")
            except NoCardException:
                player.output("No more Gold")
        return {}

    def hook_start_turn(self, game: "Game.Game", player: "Player.Player") -> None:
        if GEOLOGY not in player.specials:
            player.specials[GEOLOGY] = False
        player.specials[GEOLOGY] = False


###############################################################################
class Test_Geology(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Geology"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_gain(self):
        self.plr.assign_project("Geology")
        self.assertEqual(0, sum(1 for _ in self.plr.piles[Piles.DISCARD] if _.name == "Gold"))
        self.plr.gain_card("Silver")
        self.assertIn("Silver", self.plr.piles[Piles.DISCARD])
        self.assertEqual(1, sum(1 for _ in self.plr.piles[Piles.DISCARD] if _.name == "Gold"))
        self.plr.gain_card("Silver")
        self.assertEqual(1, sum(1 for _ in self.plr.piles[Piles.DISCARD] if _.name == "Gold"))


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

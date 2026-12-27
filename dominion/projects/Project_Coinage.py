#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Coinage"""

import unittest
from typing import Any

from dominion import Card, Game, Project, Player, Piles, OptionKeys


###############################################################################
class Project_Coinage(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "When you play a Silver, +1 Buy."
        self.name = "Coinage"
        self.cost = 3

    def hook_post_play(self, game: "Game.Game", player: "Player.Player", card: "Card.Card") -> dict[OptionKeys, Any]:
        """When you play a Silver, +1 Buy."""
        if card.name == "Silver":
            player.buys.add(1)
        return {}


###############################################################################
class Test_Coinage(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Coinage"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_play_silver(self):
        self.plr.assign_project("Coinage")
        self.plr.piles[Piles.HAND].set("Estate", "Copper", "Gold")
        silver = self.plr.gain_card("Silver")
        buys = self.plr.buys.get()
        self.plr.play_card(silver)
        self.assertEqual(self.plr.buys.get(), buys + 1)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

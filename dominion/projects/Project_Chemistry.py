#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Chemistry"""

import unittest

from dominion import Card, Game, Project, Player, Piles, PlayArea


###############################################################################
class Project_Chemistry(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "At the start of your turn, you may trash a Treasure from your hand for +1 Card."
        self.name = "Chemistry"
        self.cost = 6

    def hook_start_turn(self, game: "Game.Game", player: "Player.Player") -> None:
        """At the start of your turn, you may trash a Treasure from your hand for +1 Card."""
        treasures = PlayArea.PlayArea(initial=[_ for _ in player.piles[Piles.HAND] if _.isTreasure()])
        if player.plr_trash_card(cardsrc=treasures):
            player.pickup_cards(num=1)


###############################################################################
class Test_Chemistry(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Chemistry"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_trash(self):
        self.plr.assign_project("Chemistry")
        self.plr.piles[Piles.DECK].set("Province")
        self.plr.piles[Piles.HAND].set("Estate", "Copper", "Copper", "Silver", "Gold")
        self.plr.test_input = ["Trash Silver"]
        self.plr.start_turn()
        self.assertIn("Province", self.plr.piles[Piles.HAND])
        self.assertIn("Silver", self.g.trash_pile)

    def test_no_trash(self):
        self.plr.assign_project("Chemistry")
        self.plr.piles[Piles.DECK].set("Province")
        self.plr.piles[Piles.HAND].set("Estate", "Copper", "Copper", "Silver", "Gold")
        self.plr.test_input = ["Finish"]
        self.plr.start_turn()
        self.assertNotIn("Province", self.plr.piles[Piles.HAND])
        self.assertNotIn("Silver", self.g.trash_pile)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

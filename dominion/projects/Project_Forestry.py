#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Forestry"""

import unittest

from dominion import Card, Game, Project, Player


###############################################################################
class Project_Forestry(Project.Project):
    def __init__(self):
        Project.Project.__init__(self)
        self.base = Card.CardExpansion.ARCANA
        self.desc = "When scoring, +1VP per Victory card you have."
        self.name = "Forestry"
        self.cost = 9

    def special_score(self, game: "Game.Game", player: "Player.Player") -> int:
        """When scoring, +1VP per Victory card you have."""
        return sum(1 for _ in player.all_cards() if _.isVictory())


###############################################################################
class Test_Forestry(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, projects=["Forestry"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_score_plain(self):
        self.plr.assign_project("Forestry")
        score = self.plr.get_score_details()["Forestry"]
        self.plr.gain_card("Estate")
        self.assertEqual(self.plr.get_score_details()["Forestry"], score + 1)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Statue_Garden"""

import unittest

from dominion import Game, Card, Piles


###############################################################################
class Card_Statue_Garden(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.VICTORY
        self.base = Card.CardExpansion.ARCANA
        self.desc = "Worth 1VP per 4 cards you have costing exactly $4 (round down)."
        self.name = "Statue Garden"
        self.playable = False
        self.cost = 4

    def special_score(self, game, player):
        """Worth 1VP per 4 cards you have costing exactly $4 (round down)."""
        numcards = sum(1 for card in player.all_cards() if card.cost == 4)
        return int(numcards / 4)


###############################################################################
class Test_Statue_Garden(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Statue Garden", "Bureaucrat", "Gardens", "Militia"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]

    def test_score_0(self):
        self.plr.piles[Piles.HAND].set("Statue Garden", "Copper", "Copper")
        self.plr.piles[Piles.DECK].set("Copper", "Copper", "Copper")
        self.plr.piles[Piles.DISCARD].set("Copper", "Copper", "Copper")
        score = self.plr.get_score_details()
        self.assertEqual(score["Statue Garden"], 0)

    def test_score_1(self):
        self.plr.piles[Piles.HAND].set("Statue Garden", "Gardens", "Militia")
        self.plr.piles[Piles.DECK].set("Bureaucrat", "Bureaucrat", "Gardens", "Copper")
        self.plr.piles[Piles.DISCARD].set("Copper", "Copper", "Copper")
        score = self.plr.get_score_details()
        self.assertEqual(score["Statue Garden"], 1)

    def test_score_4(self):
        self.plr.piles[Piles.HAND].set("Statue Garden", "Statue Garden", "Militia")
        self.plr.piles[Piles.DECK].set("Bureaucrat", "Bureaucrat", "Gardens", "Militia")
        self.plr.piles[Piles.DISCARD].set("Militia", "Copper", "Copper")
        score = self.plr.get_score_details()
        self.assertEqual(score["Statue Garden"], 4)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

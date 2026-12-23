#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Cart"""

import unittest

from dominion import Game, Card, Piles


###############################################################################
class Card_Cart(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = "+1 Card, +1 Action, +$1"
        self.name = "Cart"
        self.cards = 1
        self.actions = 1
        self.coin = 1
        self.insupply = False
        self.cost = 4
        self.numcards = 40


###############################################################################
class Test_Cart(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Cart"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Cart")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play(self):
        """Play the Cart"""
        actions = self.plr.actions.get()
        coins = self.plr.coins.get()
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.actions.get(), actions + 1 - 1)
        self.assertEqual(self.plr.coins.get(), coins + 1)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 1 - 1)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

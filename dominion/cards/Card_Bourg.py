#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Bourg"""

import unittest

from dominion import Game, Card, Piles, Player


###############################################################################
class Card_Bourg(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = "+1 cards. Choose one: +2 Actions; or gain a Cart."
        self.name = "Bourg"
        self.cards = 1
        self.cost = 4
        self.required_cards = [("Card", "Cart")]

    def special(self, game: "Game.Game", player: "Player.Player") -> None:
        """Choose one: +2 Actions; or gain a Cart."""
        opt = player.plr_choose_options("Choose one", ("+2 Actions", False), ("Gain a Cart", True))
        if opt:
            player.gain_card("Cart")
        else:
            player.actions.add(2)


###############################################################################
class Test_Bourg(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Bourg"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Bourg")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play_actions(self):
        """Play the Bourg and gain actions"""
        self.plr.test_input = ["Actions"]
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.actions.get(), 2)

    def test_play_card(self):
        """Play the Bourg and gain a cart"""
        self.plr.test_input = ["Cart"]
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.actions.get(), 0)
        self.assertIn("Cart", self.plr.piles[Piles.DISCARD])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

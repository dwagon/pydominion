#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Trinkets"""

import unittest
from typing import Any

from dominion import Game, Card, Piles, Player, OptionKeys


###############################################################################
class Card_Trinkets(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.TREASURE
        self.base = Card.CardExpansion.ARCANA
        self.desc = "$1. When you gain or trash this, gain a Cart."
        self.name = "Trinkets"
        self.coin = 1
        self.cost = 4
        self.required_cards = [("Card", "Cart")]

    def hook_gain_this_card(self, game: "Game.Game", player: "Player.Player") -> dict[OptionKeys, Any]:
        if player.gain_card("Cart"):
            player.output("Gained a Cart from getting Trinkets")
        return {}

    def hook_trash_this_card(self, game: "Game.Game", player: "Player.Player") -> dict[OptionKeys, Any]:
        if player.gain_card("Cart"):
            player.output("Gained a Cart from trashing Trinkets")
        return {}


###############################################################################
class Test_Trinkets(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Trinkets"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Trinkets")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play(self):
        """Play the Trinkets"""
        coins = self.plr.coins.get()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.coins.get(), coins + 1)

    def test_gain(self):
        """Gain Trinkets"""
        self.plr.gain_card("Trinkets")
        self.assertIn("Cart", self.plr.piles[Piles.DISCARD])

    def test_trash(self):
        """Trash Trinkets"""
        self.plr.trash_card(self.card)
        self.assertIn("Cart", self.plr.piles[Piles.DISCARD])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Carriage_House"""

import unittest

from dominion import Game, Card, Piles, Player


###############################################################################
class Card_CarriageHouse(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = "+1 Action. Trash a card from your hand. If it's a Cart, +4 Cards. Otherwise, gain a Cart."
        self.name = "Carriage House"
        self.actions = 1
        self.cost = 5
        self.required_cards = [("Card", "Cart")]

    def special(self, game: "Game.Game", player: "Player.Player") -> None:
        """Trash a card from your hand. If it's a Cart, +4 Cards. Otherwise, gain a Cart."""
        cards = player.plr_trash_card(num=1)
        if not cards:
            return
        if cards[0].name == "Cart":
            player.pickup_cards(num=4)
        else:
            if player.gain_card("Cart"):
                player.output("Gained a Cart")


###############################################################################
class Test_CarriageHouse(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Carriage House"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Carriage House")

    def test_play_not(self):
        """Play the Carriage House and trash not a cart"""
        self.plr.piles[Piles.HAND].set("Copper", "Silver", "Gold")
        self.plr.add_card(self.card, Piles.HAND)
        self.plr.test_input = ["Trash Copper"]
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size - 1 - 1)  # -1 for trashed, -1 for played
        self.assertIn("Copper", self.g.trash_pile)
        self.assertIn("Cart", self.plr.piles[Piles.DISCARD])

    def test_play_cart(self):
        """Play the Carriage House and trash a cart"""
        self.plr.piles[Piles.HAND].set("Copper", "Silver", "Gold", "Cart")
        self.plr.add_card(self.card, Piles.HAND)
        self.plr.test_input = ["Trash Cart"]
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 4 - 1 - 1)  # -1 for trashed, -1 for played
        self.assertIn("Cart", self.g.trash_pile)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

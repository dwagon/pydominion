#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Scribe"""

import unittest

from dominion import Card, Game, Player, Piles


###############################################################################
class Card_Scribe(Card.Card):
    def __init__(self) -> None:
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = """+1 Card; +1 Action; +1 Buy. If you've gained any cards this turn, +1 Card."""
        self.name = "Scribe"
        self.cards = 1
        self.actions = 1
        self.buys = 1
        self.cost = 4

    def special(self, game: Game.Game, player: Player.Player) -> None:
        """If you've gained any cards this turn, +1 Card."""
        if player.stats["gained"]:
            player.pickup_cards(num=1)


###############################################################################
class Test_Scribe(unittest.TestCase):
    def setUp(self) -> None:
        self.g = Game.TestGame(numplayers=1, initcards=["Scribe"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Scribe")
        self.plr.piles[Piles.DECK].set("Estate", "Province", "Duchy")
        self.plr.piles[Piles.HAND].set("Copper", "Gold", "Silver")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play(self) -> None:
        """Play Card"""
        hand_size = self.plr.piles[Piles.HAND].size()
        actions = self.plr.actions.get()
        buys = self.plr.buys.get()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 1 - 1)  # 1 pickup, -1 played
        self.assertEqual(self.plr.actions.get(), actions - 1 + 1)
        self.assertEqual(self.plr.buys.get(), buys + 1)

    def test_play_gained(self) -> None:
        """Play Card after having gained"""
        hand_size = self.plr.piles[Piles.HAND].size()
        actions = self.plr.actions.get()
        buys = self.plr.buys.get()
        self.plr.gain_card("Copper")
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 2 - 1)  # 2 pickup, -1 played
        self.assertEqual(self.plr.actions.get(), actions - 1 + 1)
        self.assertEqual(self.plr.buys.get(), buys + 1)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Piper"""

import unittest

from dominion import Game, Card, Piles, Player, NoCardException


###############################################################################
class Card_Piper(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = "+1 Action; Draw cards, revealing them, until you draw one that doesn't cost $4."
        self.name = "Piper"
        self.actions = 1
        self.cost = 4

    def special(self, game: "Game.Game", player: "Player.Player") -> None:
        """Draw cards, revealing them, until you draw one that doesn't cost $4."""
        while True:
            try:
                card = player.next_card()
            except NoCardException:
                break
            player.reveal_card(card)
            player.pickup_card(card)
            if card.cost != 4:
                break


###############################################################################
class Test_Piper(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Piper", "Militia", "Smithy"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Piper")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play(self):
        """Play the Piper"""
        self.plr.piles[Piles.DECK].set("Gold", "Silver", "Militia", "Smithy")
        self.plr.play_card(self.card)
        self.assertIn("Smithy", self.plr.piles[Piles.HAND])
        self.assertIn("Militia", self.plr.piles[Piles.HAND])
        self.assertIn("Silver", self.plr.piles[Piles.HAND])
        self.assertNotIn("Gold", self.plr.piles[Piles.HAND])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

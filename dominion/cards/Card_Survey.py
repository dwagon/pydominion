#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Survey"""

import unittest
from typing import Any

from dominion import Game, Card, Piles, Player, OptionKeys


###############################################################################
class Card_Survey(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = "+3 Cards; +1 Action; Trash this."
        self.name = "Survey"
        self.actions = 1
        self.cards = 3
        self.cost = 3

    def special(self, game: "Game.Game", player: "Player.Player") -> None:
        """Trash this."""
        player.trash_card(self)

    def hook_any_gain_card(
        self, game: "Game.Game", player: "Player.Player", card: "Card.Card"
    ) -> dict[OptionKeys, Any]:
        """In games using this, when you gain a Victory card, you may gain a Survey from the trash."""
        if not card.isVictory():
            return {}
        if "Survey" in game.trash_pile:
            if player.plr_choose_options("Gain a Survey from the Trash?", ("No", False), ("Gain Survey", True)):
                survey = game.trash_pile["Survey"]
                assert survey is not None
                player.move_card(survey, Piles.DISCARD)
        return {}


def botresponse(player, kind, args=None, kwargs=None):  # pragma: no cover, pylint: disable=unused-argument
    """Never try and get the Survey"""
    return False


###############################################################################
class Test_Survey(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Survey", "Militia", "Smithy"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Survey")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play(self):
        """Play the Survey"""
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.play_card(self.card)
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size - 1 + 3)
        self.assertNotIn("Survey", self.plr.piles[Piles.PLAYED])
        self.assertIn("Survey", self.g.trash_pile)

    def test_gain(self):
        """Test gaining from trash"""
        self.g.trash_pile.add(self.card)
        self.card.location = Piles.TRASH
        self.plr.test_input = ["Gain Survey"]
        self.plr.gain_card("Province")
        self.g.print_state()
        self.assertNotIn("Survey", self.g.trash_pile)
        self.assertIn("Survey", self.plr.piles[Piles.DISCARD])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

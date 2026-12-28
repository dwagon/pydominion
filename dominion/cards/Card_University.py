#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/University"""

import unittest

from dominion import Game, Card, Piles, Player


class Card_University(Card.Card):
    """Univ ersity"""

    def __init__(self) -> None:
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ALCHEMY
        self.desc = "Gain an action card costing up to 5"
        self.name = "University"
        self.cost = 2
        self.required_cards = ["Potion"]
        self.potcost = True

    def special(self, game: Game.Game, player: Player.Player) -> None:
        """Gain an action card costing up to 5"""
        if card := player.plr_gain_card(5, types={Card.CardType.ACTION: True}):
            player.output(f"Gained {card} from university")


###############################################################################
class TestUniversity(unittest.TestCase):
    """Test University"""

    def setUp(self) -> None:
        self.g = Game.TestGame(
            numplayers=1,
            initcards=["University"],
            badcards=[
                "Animal Farm",
                "Berserker",
                "Blessed Village",
                "Cursed Village",
                "Death Cart",
                "Ducat",
                "Experiment",
                "Farmhands",
                "Hostelry",
                "Inn",
            ],
        )
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.university = self.g.get_card_from_pile("University")
        self.plr.add_card(self.university, Piles.HAND)

    def test_gain(self) -> None:
        self.plr.test_input = ["1"]
        self.plr.play_card(self.university)
        try:
            self.assertEqual(self.plr.piles[Piles.DISCARD].size(), 1)
            self.assertTrue(self.plr.piles[Piles.DISCARD][0].isAction())
            self.assertLessEqual(self.plr.piles[Piles.DISCARD][0].cost, 5)
        except AssertionError:  # pragma: no cover
            self.g.print_state()
            raise

    def test_none(self) -> None:
        self.plr.test_input = ["0"]
        self.plr.play_card(self.university)
        self.assertTrue(self.plr.piles[Piles.DISCARD].is_empty())


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

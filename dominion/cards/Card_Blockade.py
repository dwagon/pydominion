#!/usr/bin/env python
"""http://wiki.dominionstrategy.com/index.php/Blockade"""

import unittest
from typing import Any

from dominion import Game, Card, Piles, Player, NoCardException, OptionKeys, PlayArea


###############################################################################
class Card_Blockade(Card.Card):
    """Blockade"""

    def __init__(self) -> None:
        Card.Card.__init__(self)
        self.cardtype = [
            Card.CardType.ACTION,
            Card.CardType.DURATION,
            Card.CardType.ATTACK,
        ]
        self.base = Card.CardExpansion.SEASIDE
        self.desc = """Gain a card costing up to $4, setting it aside.
            At the start of your next turn, put it into your hand. While it's set aside, when another player
            gains a copy of it on their turn, they gain a Curse."""
        self.name = "Blockade"
        self.cost = 4
        self.required_cards = ["Curse"]

    def special(self, game: Game.Game, player: Player.Player) -> None:
        """Gain a card costing up to $4, setting it aside."""
        if self.uuid not in player.specials:
            player.specials[self.uuid] = PlayArea.PlayArea(name="Blockade")
        special_area = player.specials[self.uuid]
        num_in_special = len(special_area)
        player.plr_gain_card(4, destination=special_area)
        # Because cards can be moved elsewhere due to other interactions, only count the ones that arrive
        player.secret_count += len(special_area) - num_in_special

    def duration(self, game: Game.Game, player: Player.Player) -> dict[OptionKeys, str]:
        """At the start of your next turn, put it into your hand"""
        area = player.specials.pop(self.uuid, None)
        while area:
            player.move_card(area.next_card(), Piles.HAND)
            player.secret_count -= 1
        return {}

    def hook_all_players_gain_card(
        self,
        game: Game.Game,
        player: Player.Player,
        owner: Player.Player,
        card: Card.Card,
    ) -> dict[OptionKeys, Any]:
        """While it's set aside, when another player gains a copy of it on their turn, they gain a Curse."""
        if self.uuid not in owner.specials or not owner.specials[self.uuid] or player == owner:
            return {}
        blockade_card = owner.specials[self.uuid].top_card()
        if card.name != blockade_card.name:
            return {}
        try:
            player.output(f"Gained a Curse from {owner}'s Blockade")
            player.gain_card("Curse")
        except NoCardException:  # pragma: no coverage
            player.output("No more Curses")
        return {}


###############################################################################
class TestBlockade(unittest.TestCase):
    """Test Blockade"""

    def setUp(self) -> None:
        self.g = Game.TestGame(numplayers=2, initcards=["Blockade", "Moat"])
        self.g.start_game()
        self.plr, self.vic = self.g.player_list()
        self.card = self.g.get_card_from_pile("Blockade")

    def test_play_card(self) -> None:
        """Play the card"""
        self.plr.add_card(self.card, Piles.HAND)
        self.plr.test_input = ["Get Silver -"]
        self.plr.play_card(self.card)
        self.assertIn("Blockade", self.plr.piles[Piles.DURATION])
        self.assertNotIn("Silver", self.plr.piles[Piles.DISCARD])
        self.assertFalse(self.plr.specials[self.card.uuid].is_empty())
        self.vic.gain_card("Silver")
        self.assertIn("Curse", self.vic.piles[Piles.DISCARD])
        self.plr.end_turn()
        self.plr.start_turn()
        self.assertIn("Silver", self.plr.piles[Piles.HAND])
        self.assertNotIn(self.card.uuid, self.plr.specials)

    def _play_and_return(self, picks: list[str]) -> int:
        """Play Blockade once per pick, take a new turn, return the change in card count"""
        self.plr.add_card(self.card, Piles.HAND)
        before = self.g.count_cards()
        for pick in picks:
            self.plr.test_input = [pick]
            self.plr.play_card(self.card, cost_action=False)
        self.plr.end_turn()
        self.plr.start_turn()
        return self.g.count_cards() - before

    def test_gain_nothing(self) -> None:
        """Declining the gain doesn't create a phantom card"""
        self.assertEqual(self._play_and_return(["finish"]), 0)

    def test_played_twice(self) -> None:
        """Both set-aside cards come back"""
        self.assertEqual(self._play_and_return(["Get Silver -", "Get Silver -"]), 0)
        self.assertEqual(sum(card.name == "Silver" for card in self.plr.piles[Piles.HAND]), 2)
        self.assertEqual(self.plr.secret_count, 0)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

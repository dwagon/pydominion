#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Gallery"""

import unittest
from typing import Optional

from dominion import Game, Card, Piles, Player, PlayArea


###############################################################################
class Card_Gallery(Card.Card):
    def __init__(self):
        Card.Card.__init__(self)
        self.cardtype = [Card.CardType.ACTION, Card.CardType.VICTORY, Card.CardType.DURATION]
        self.base = Card.CardExpansion.ARCANA
        self.desc = """At the start of each of your turns this game, you may set aside a card from your hand (on this).
                     Worth 1VP per type among cards set aside on this."""
        self.name = "Gallery"
        self.cost = 5
        self.permanent = True

    def special(self, game: "Game.Game", player: "Player.Player") -> None:
        """Play for the first time"""
        player.specials[self.uuid] = PlayArea.PlayArea(initial=[])

    def hook_start_turn(self, game: "Game.Game", player: "Player.Player") -> None:
        """At the start of each of your turns this game, you may set aside a card from your hand (on this)."""
        if self.uuid not in player.specials:  # Have to play the card first
            return
        options: list[tuple[str, Optional[Card.Card]]] = [("Do nothing", None)]
        self._gallery_contents(game, player)
        for card in player.piles[Piles.HAND]:
            options.append((f"Set aside {card} [{card.get_cardtype_repr()}]", card))
        if opt := player.plr_choose_options("Put a card on your Gallery?", *options):
            player.move_card(opt, player.specials[self.uuid])
            player.secret_count += 1

    def _gallery_contents(self, game: "Game.Game", player: "Player.Player"):
        if len(player.specials[self.uuid]) == 0:
            player.output("Gallery is currently empty")
            return
        player.output(f"Current Gallery contents ({self.special_score(game, player)} types):")
        for card in player.specials[self.uuid]:
            player.output(f"\t{card} [{card.get_cardtype_repr()}]")

    def special_score(self, game: "Game.Game", player: "Player.Player") -> int:
        """Worth 1VP per type among cards set aside on this."""
        types = set()
        for card in player.specials.get(self.uuid, []):
            for card_type in card.cardtype:
                types.add(card_type)
        return len(types)


###############################################################################
class Test_Gallery(unittest.TestCase):
    def setUp(self):
        self.g = Game.TestGame(numplayers=1, initcards=["Gallery", "Militia"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.card = self.g.get_card_from_pile("Gallery")
        self.plr.add_card(self.card, Piles.HAND)

    def test_play_card_nothing(self):
        """Play the Gallery but add nothing"""
        self.plr.play_card(self.card)
        self.plr.test_input = ["Do nothing"]
        self.plr.start_turn()
        self.assertEqual(self.plr.specials[self.card.uuid].size(), 0)
        self.assertEqual(self.plr.get_score_details()["Gallery"], 0)

    def test_play_add_militia(self):
        """Play the Gallery but add militia"""
        self.plr.play_card(self.card)
        self.plr.test_input = ["Set aside Militia"]
        militia = self.g.get_card_from_pile("Militia")
        self.plr.piles[Piles.HAND].add(militia)
        self.plr.start_turn()
        self.assertEqual(self.plr.specials[self.card.uuid].size(), 1)
        self.assertEqual(self.plr.get_score_details()["Gallery"], 2)


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

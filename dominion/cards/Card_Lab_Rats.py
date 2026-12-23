#!/usr/bin/env python
"""https://wiki.dominionstrategy.com/index.php/Lab_Rats"""

import unittest
from typing import Any

from dominion import Card, Game, Piles, Player, OptionKeys, Phase


###############################################################################
class Card_LabRats(Card.Card):
    def __init__(self) -> None:
        Card.Card.__init__(self)
        self.cardtype = Card.CardType.ACTION
        self.base = Card.CardExpansion.ARCANA
        self.desc = """+2 Cards; Trash a card from your hand. When you trash this other than in Clean-up, play it."""
        self.name = "Lab Rats"
        self.cards = 2
        self.cost = 4

    def special(self, game: Game.Game, player: Player.Player) -> None:
        """Trash a card from your hand. When you trash this other than in Clean-up, play it."""
        player.plr_trash_card(force=True)

    def hook_trash_this_card(self, game: Game.Game, player: Player.Player) -> dict[OptionKeys, Any]:
        """When you trash this other than in Clean-up, play it."""
        if player.phase != Phase.CLEANUP:
            player.play_card(self, cost_action=False)
            player.output("Lab Rats gets played instead of trashing")
            return {OptionKeys.TRASH: False}
        return {}


###############################################################################
class Test_LabRats(unittest.TestCase):
    def setUp(self) -> None:
        self.g = Game.TestGame(numplayers=1, initcards=["Lab Rats"])
        self.g.start_game()
        self.plr = self.g.player_list()[0]
        self.rats = self.g.get_card_from_pile("Lab Rats")
        self.plr.piles[Piles.DECK].set("Estate", "Province", "Duchy")
        self.plr.piles[Piles.HAND].set("Copper", "Gold", "Silver")
        self.plr.add_card(self.rats, Piles.HAND)

    def test_play(self) -> None:
        """Play Lab Rats - pick up 2 cards, trash one card"""
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.test_input = ["trash copper"]
        self.plr.play_card(self.rats)
        self.assertIn("Copper", self.g.trash_pile)
        self.assertIn("Lab Rats", self.plr.piles[Piles.PLAYED])
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 2 - 1 - 1)  # 2 pickup, -1 trashed -1 played

    def test_trash_rats(self) -> None:
        """Trashing Rats - When you trash this other than in Clean-up, play it."""
        hand_size = self.plr.piles[Piles.HAND].size()
        self.plr.test_input = ["trash copper"]
        self.plr.trash_card(self.rats)
        self.g.print_state()
        self.assertEqual(self.plr.piles[Piles.HAND].size(), hand_size + 2 - 1 - 1)  # 2 pickup, -1 trashed -1 played
        self.assertIn("Copper", self.g.trash_pile)
        self.assertNotIn("Lab Rats", self.g.trash_pile)
        self.assertIn("Lab Rats", self.plr.piles[Piles.PLAYED])


###############################################################################
if __name__ == "__main__":  # pragma: no cover
    unittest.main()

# EOF

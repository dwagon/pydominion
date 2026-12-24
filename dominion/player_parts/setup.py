"""Choice related parts of a player"""

from typing import Optional, TYPE_CHECKING

from dominion import Piles, Token
from dominion.player_parts import PlayerBase

if TYPE_CHECKING:
    pass


###########################################################################
class SetupMixin(PlayerBase):
    ###########################################################################
    def _initial_deck(self, heirlooms: Optional[list[str]] = None, use_shelters: bool = False) -> None:
        """Provide the initial deck"""
        if heirlooms is None:
            heirlooms = []

        self.piles[Piles.DECK].empty()

        for _ in range(7 - len(heirlooms)):
            card = self.get_card_from_pile("Copper")
            self.add_card(card, Piles.DECK)

        for heirloom in heirlooms:
            card = self.get_card_from_pile(heirloom)
            self.add_card(card, Piles.DECK)

        if use_shelters:
            self._use_shelters()
        else:
            for _ in range(3):
                card = self.get_card_from_pile("Estate")
                self.add_card(card, Piles.DECK)

        for card in self.piles[Piles.DECK]:
            card.player = self.as_player

        self.piles[Piles.DECK].shuffle()

    ###########################################################################
    def _use_shelters(self) -> None:
        """Pick shelters out of the pile until we have one of each type"""
        shelters = ["Overgrown Estate", "Hovel", "Necropolis"]
        for shelter in shelters:
            card = self.get_card_from_pile("Shelters", shelter)
            self.add_card(card, Piles.DECK)

    ###########################################################################
    def _initial_tokens(self) -> None:
        self.tokens: dict[Token, Optional[str]] = {
            Token.TRASHING: None,
            Token.ESTATE: None,
            Token.PLUS_1_CARD: None,
            Token.PLUS_1_ACTION: None,
            Token.PLUS_1_BUY: None,
            Token.PLUS_1_COIN: None,
            Token.MINUS_2_COST: None,
            # '-1 Card': Handled by card_token
            # 'Journey': Handled by journey_token
            # '-1 Coin': Handled by coin_token
        }

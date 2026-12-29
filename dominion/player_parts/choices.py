"""Choice related parts of a player"""

from typing import Optional, Any, TYPE_CHECKING

from dominion import Piles, NoCardException
from dominion.Card import Card
from dominion.PlayArea import PlayArea
from dominion.player_parts import PlayerBase

if TYPE_CHECKING:
    from dominion.Player import Player


###########################################################################
class ChoicesMixin(PlayerBase):

    ###########################################################################
    def plr_trash_card(
        self,
        num: int = 1,
        anynum: bool = False,
        cardsrc: Piles | PlayArea | list[Card] = Piles.HAND,
        **kwargs: Any,
    ) -> list[Card]:
        """Ask player to trash num cards"""
        if "prompt" not in kwargs:
            kwargs["prompt"] = "Trash any cards" if anynum else f"Trash {num} cards"
        if isinstance(cardsrc, str):
            for pname, pile in self.piles.items():
                if pname.lower() == cardsrc.lower() and len(pile) == 0:
                    self.output(f"No cards to trash from {cardsrc}")
                    return []
        if isinstance(cardsrc, PlayArea) and len(cardsrc) == 0:
            self.output("No cards to trash")
            return []
        trash = self.card_sel(
            num=num,
            cardsrc=cardsrc,
            anynum=anynum,
            verbs=("Trash", "Untrash"),
            **kwargs,
        )
        for crd in trash:
            self.trash_card(crd, **kwargs)
        return trash

    ###########################################################################
    def plr_gain_card(
        self,
        cost: int,
        modifier: str = "less",
        recipient: Optional["Player"] = None,
        destination: Piles = Piles.DISCARD,
        **kwargs: Any,
    ) -> Optional[Card]:
        """Gain a card up to cost coin
        if recipient defined then that player gets the card
        kwargs:
            prompt = prompt
            ignore_debt - normally you can't gain a card with a debt cost
            ignore_potcost - normally you can't gain a card with a potion cost
        """
        if recipient is None:
            recipient = self.as_player

        kwargs["prompt"] = kwargs.get("prompt", self._get_buyable_prompt(cost, modifier))

        if "cardsrc" in kwargs:
            cardsrc = kwargs["cardsrc"]
            del kwargs["cardsrc"]
        else:
            cardsrc = self._get_buyable(cost, modifier, **kwargs)
            if not cardsrc:
                self.output("Nothing suitable to gain")
                return None
        if cards := self.card_sel(
            cardsrc=cardsrc,
            recipient=recipient,
            verbs=("Get", "Unget"),
            **kwargs,
        ):
            card_name = cards[0].name
            try:
                new_card = recipient.gain_card(card_name, destination)
                recipient.output(f"Got a {new_card}")
            except NoCardException:
                recipient.output(f"No more {card_name}")
                return None
            return new_card
        return None

    ###########################################################################
    def plr_pick_card(self, force: bool = False, **kwargs: Any) -> Optional[Card]:
        if sel := self.card_sel(force=force, **kwargs):
            return sel[0]
        return None

    ###########################################################################
    def plr_discard_cards(self, num: int = 1, any_number: bool = False, **kwargs: Any) -> list[Card]:
        """Get the player to discard exactly num cards"""
        if "prompt" not in kwargs:
            if any_number:
                kwargs["prompt"] = "Discard any number of cards"
            else:
                kwargs["prompt"] = f"Discard {num} cards"
        discard = self.card_sel(num=num, anynum=any_number, verbs=("Discard", "Undiscard"), **kwargs)
        for card in discard:
            self.output(f"Discarding {card}")
            self.discard_card(card)
        return discard

    ###########################################################################
    def plr_discard_down_to(self, num: int) -> None:
        """Get the player to discard down to {num} cards in their hand"""
        num_to_go = len(self.piles[Piles.HAND]) - num
        if num_to_go <= 0:
            return
        self.plr_discard_cards(num_to_go, force=True)

    ###########################################################################
    def plr_choose_options(self, prompt: str, *choices: tuple[str, Any]) -> Any:
        raise NotImplementedError

    ###########################################################################
    def card_sel(self, num: int = 1, **kwargs: Any) -> list[Card]:
        raise NotImplementedError

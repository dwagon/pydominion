"""Player methods involving moving cards around"""

from types import NoneType
from typing import TYPE_CHECKING, Any, Optional

from dominion import NoCardException, Piles, OptionKeys
from dominion.Card import Card
from dominion.CardPile import CardPile
from dominion.PlayArea import PlayArea
from dominion.player_parts import PlayerBase

if TYPE_CHECKING:
    pass


###########################################################################
class ZoneMixin(PlayerBase):
    ###########################################################################
    def trash_card(self, card: Card, **kwargs: Any) -> None:
        """Take a card out of the game"""
        assert isinstance(card, Card)
        self.debug(card, f"trash_card({card=})")
        if card.location == Piles.TRASH:
            self.output(f"{card} already in trash")
            return
        self.stats["trashed"].append(card)
        trash_opts: dict[OptionKeys, Any] = {}
        trash_opts |= card.hook_trash_this_card(game=self.game, player=self.as_player)
        if trash_opts.get(OptionKeys.TRASH, True):
            if card.location and card.location != Piles.TRASH:
                self.remove_card(card)
            self.game.trash_pile.add(card)
            card.player = None
            card.location = Piles.TRASH
        for hook_card in self.relevant_cards():
            if hook_card.name not in kwargs.get("exclude_hook", []):
                trash_opts |= hook_card.hook_trash_card(game=self.game, player=self.as_player, card=card)

    ###########################################################################
    def refill_deck(self) -> None:
        """Refill the player deck - shuffling if required"""
        self._shuffle_discard()
        while self.piles[Piles.DISCARD]:
            card = self.piles[Piles.DISCARD].next_card()
            if card.isShadow():
                self.add_card(card, Piles.DECK)
            else:
                self.add_card(card, Piles.TOPDECK)

        for card in self.relevant_cards():
            self.currcards.append(card)
            card.hook_post_shuffle(game=self.game, player=self.as_player)
            self.currcards.pop()

    ###########################################################################
    def pickup_card(self, card: Optional[Card] = None, verbose: bool = True, verb: str = "Picked up") -> Card:
        """Pick a card from the deck and put it into the players hand"""
        if card is None:
            card = self.next_card()
            if not card:
                self.output("No more cards to pickup")
                raise NoCardException
        assert isinstance(card, Card)
        self.debug(card, f"pickup_card({card=})")
        self.add_card(card, Piles.HAND)
        if verbose:
            self.output(f"{verb} {card}")
        return card

    ###########################################################################
    def _shuffle_discard(self) -> None:
        num_cards = len(self.piles[Piles.DISCARD])
        if num_cards == 0:
            self.output("No more cards to use")
            raise NoCardException
        self.output(f"Shuffling Pile of {num_cards} cards")
        for card in self.relevant_cards():
            self.currcards.append(card)
            card.hook_pre_shuffle(game=self.game, player=self.as_player)
            self.currcards.pop()

        self.piles[Piles.DISCARD].shuffle()

    ###########################################################################
    def pick_up_hand(self, hand_size: Optional[int] = None) -> None:
        """Replenish hand from deck"""
        if hand_size is None:
            hand_size = self.newhandsize
        if self.card_token:
            self.output("-Card token reduce draw by one")
            hand_size -= 1
            self.card_token = False
        while self.piles[Piles.HAND].size() < hand_size:
            try:
                self.pickup_card(verb="Dealt")
            except NoCardException:
                self.output("Not enough cards to fill hand")
                break

    ###########################################################################
    def remove_card(self, card: Card) -> None:
        """Remove a card from wherever it is"""
        self.debug(card, f"remove_card({card=}) {card.location=}")
        if card.location in self.piles:
            self.piles[card.location].remove(card)
        elif card.location == Piles.CARDPILE:
            self.game.card_piles[card.pile].remove()
        elif card.location == Piles.TRASH:
            self.game.trash_pile.remove(card)
        elif card.location in (Piles.SPECIAL, Piles.LIMBO):  # Ignore location
            pass
        else:
            raise AssertionError(f"Trying to remove_card {card} from unknown location: {card.location}")

    ###########################################################################
    def move_card(self, card: Card, dest: Piles | PlayArea) -> Card:
        """Move a card to {dest} card pile"""
        assert isinstance(card, Card), f"move_card({card=}) {type(card)}"
        self.debug(card, f"move_card({card=}, {dest=})")
        self.remove_card(card)
        return self.add_card(card, dest)

    ###########################################################################
    def add_card(self, card: Card, dest: Piles | PlayArea = Piles.DISCARD) -> Card:
        """Add an existing card to a new location"""
        self.debug(card, f"add_card({card=},{dest=}")
        assert isinstance(card, Card), f"{card=} {type(card)=}"
        assert isinstance(dest, (Piles, PlayArea)), f"{dest=} {type(dest)=}"
        card.player = self.as_player

        # There can be custom PlayAreas (such as part of card)
        if isinstance(dest, PlayArea):
            card.location = Piles.SPECIAL
            dest.add(card)
            return card

        # Return card to a card pile
        if dest == Piles.CARDPILE or isinstance(dest, CardPile):
            self.game.card_piles[card.pile].add(card)
            card.location = Piles.CARDPILE
            return card

        if dest == Piles.TRASH:
            self.game.trash_pile.add(card)
            card.location = Piles.TRASH
            return card

        if dest in self.piles:
            assert isinstance(dest, Piles)
            self.piles[dest].add(card)
            card.location = dest
        elif dest == Piles.TOPDECK:
            card.location = Piles.DECK
            self.piles[Piles.DECK].addToTop(card)
        else:
            raise AssertionError(f"Adding card {card} to unknown location: {dest}")
        return card

    ###########################################################################
    def discard_card(self, card: Card, source: Optional[Piles] = None, hook: bool = True) -> None:
        """Discard a card"""
        assert isinstance(card, Card)
        self.debug(card, f"discard_card({card=}, {source=}, {hook=})")
        if card in self.piles[Piles.HAND]:
            self.piles[Piles.HAND].remove(card)
        self.add_card(card, Piles.DISCARD)
        if hook:
            self.currcards.append(card)
            self.hook_discard_this_card(card, source)
            self.currcards.pop()
            for way, crd in self.played_ways:
                if crd != card:
                    continue
                way.hook_way_discard_this_card(game=self.game, player=self.as_player, card=crd)
            for other_card in self.relevant_cards():
                self.currcards.append(other_card)
                other_card.hook_discard_any_card(game=self.game, player=self.as_player, card=card)
                self.currcards.pop()

    ###########################################################################
    def discard_hand(self, options: dict[OptionKeys, Any]) -> None:
        """Discard the players hand"""
        # Activate hooks first, so they can still access contents of the
        # players hand etc. before they get discarded
        for card in self.piles[Piles.HAND]:
            self.hook_discard_this_card(card, Piles.HAND)
            for other_card in self.relevant_cards():
                other_card.hook_discard_any_card(game=self.game, player=self.as_player, card=card)
        for card in self.piles[Piles.PLAYED]:
            self.hook_discard_this_card(card, Piles.PLAYED)
            for other_card in self.relevant_cards():
                self.currcards.append(other_card)
                other_card.hook_discard_any_card(game=self.game, player=self.as_player, card=card)
                self.currcards.pop()
        for way, card in self.played_ways:
            self.currcards.append(way)
            way.hook_way_discard_this_card(game=self.game, player=self.as_player, card=card)
            self.currcards.pop()

        # Now do the discarding
        while self.piles[Piles.HAND]:
            card = self.piles[Piles.HAND].next_card()
            self.discard_card(card, Piles.HAND, hook=False)
        if options.get(OptionKeys.DISCARD_PLAYED, True):
            while self.piles[Piles.PLAYED]:
                card = self.piles[Piles.PLAYED].next_card()
                self.discard_card(card, Piles.PLAYED, hook=False)

    ###########################################################################
    def hook_discard_this_card(self, card: Card, source: Optional[PlayArea | Piles] = None) -> None:
        """A card has been discarded"""
        assert isinstance(source, (PlayArea, Piles, NoneType)), f"hook_discard_this_card {source=} {type(source)=}"
        self.currcards.append(card)
        card.hook_discard_this_card(game=self.game, player=self.as_player, source=source)
        self.currcards.pop()

    ###########################################################################
    def defer_card(self, card: Card) -> None:
        """Set a non-duration card to be played in its entirety next turn"""
        self.move_card(card, Piles.DEFER)

    ###########################################################################
    def gain_prize(self) -> None:
        """Pickup a Prize"""
        prizes = [self.game.card_piles[_] for _ in self.game.get_prizes()]
        options = []
        for prize_pile in prizes:
            if prize_pile.is_empty():
                continue
            prize = prize_pile.top_card()
            options.append((f"Gain {prize}", prize))
        if options:
            self.output("Gain a prize")
            if option := self.plr_choose_options("Gain a Prize", *options):
                prize_card = self.get_card_from_pile(option)
                self.add_card(card=prize_card)
        else:
            self.output("No prizes available")

    ###########################################################################
    def pickup_cards(self, num: int, verbose: bool = True, verb: str = "Picked up") -> list[Card]:
        """Pickup multiple cards into players hand"""
        cards: list[Card] = []
        for _ in range(num):
            try:
                if card := self.pickup_card(verbose=verbose, verb=verb):
                    cards.append(card)
            except NoCardException:
                break
        return cards

    ###########################################################################
    def next_card(self) -> Card:
        """Pick up and return the next card from the deck"""
        if not self.piles[Piles.DECK]:
            self.refill_deck()
        if not self.piles[Piles.DECK]:
            self.output("No more cards in deck")
            raise NoCardException
        crd = self.piles[Piles.DECK].next_card()
        crd.location = None  # We don't know where it is going yet
        return crd

    ###########################################################################
    def get_card_from_pile(self, pile: str, name: str = "") -> Card:
        """Get a card from a card pile"""
        card = self.game.get_card_from_pile(pile, name)
        card.player = self.as_player
        self.debug(card, f"Got {card} from pile")
        return card

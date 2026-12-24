"""Play related parts of a player"""

import contextlib
from typing import TYPE_CHECKING, cast, Any, Optional

from dominion import Action, NoCardException, OptionKeys, Token, Piles, Limits, Phase
from dominion.Card import Card
from dominion.Event import Event
from dominion.Option import Option
from dominion.Project import Project
from dominion.Way import Way
from dominion.player_parts import PlayerBase

if TYPE_CHECKING:
    pass


###########################################################################
class PlayMixin(PlayerBase):
    ###########################################################################
    def _perform_action(self, opt: Option) -> None:
        """Perform the action selected"""
        match opt["action"]:
            case Action.BUY:
                self.buy_card(cast(str, opt["name"]))
            case Action.EVENT:
                self.perform_event(cast(Event, opt["card"]))
            case Action.PROJECT:
                self.buy_project(cast(Project, opt["card"]))
            case Action.RESERVE:
                self.call_reserve(cast(Card, opt["card"]))
            case Action.COFFER:
                self.spend_coffer()
            case Action.VILLAGER:
                self.spend_villager()
            case Action.PLAY:
                self.play_card(cast(Card, opt["card"]))
            case Action.SPEND:
                self.play_card(cast(Card, opt["card"]))
            case Action.PAYBACK:
                self.payback()
            case Action.SPENDALL:
                self._spend_all_cards()
            case Action.QUIT:
                return
            case Action.WAY:
                self.perform_way(cast(Way, opt["way"]), cast(Card, opt["card"]))
            case Action.NONE:
                return

        self.misc["is_start"] = False

    ###########################################################################
    def spend_coffer(self) -> None:
        """Spend a coffer to gain a coin"""
        if self.coffers.get() <= 0:
            return
        self.coffers -= 1
        self.coins += 1
        self.output("Spent a coffer")

    ###########################################################################
    def spend_villager(self) -> None:
        """Spend a villager to gain an action"""
        if self.villagers.get() <= 0:
            self.output("No villagers to spend")
            return
        self.villagers -= 1
        self.add_actions(1)
        self.output("Spent a villager")

    ###########################################################################
    def perform_way(self, way: Way, card: Card) -> None:
        """Perform a way"""
        opts: dict[OptionKeys, Any] = {OptionKeys.DISCARD: True}
        self.currcards.append(way)
        self.actions -= 1
        if self.actions.get() < 0:
            self.actions.set(0)
            self.currcards.pop()
            self.output("Not enough actions")
            return
        self.output(f"Playing {way.name} instead of {card}")
        self.card_benefits(way)
        new_opts = way.special_way(game=self.game, player=self.as_player, card=card)
        if isinstance(new_opts, dict):
            opts |= new_opts
        if opts[OptionKeys.DISCARD]:
            self.move_card(card, Piles.PLAYED)
        self.played_ways.append((way, card))
        self.currcards.pop()

    ###########################################################################
    def payback(self) -> None:
        """Payback debt"""
        payback = min(self.coins.get(), self.debt.get())
        self.output(f"Paying back {payback} debt")
        self.coins -= payback
        self.debt -= payback

    ###########################################################################
    def _spend_all_cards(self) -> None:
        """Spend all treasure cards in hand"""
        for card in list(self.piles[Piles.HAND]):
            # Contents of hand can change as they are played
            if card.isTreasure() and card in self.piles[Piles.HAND]:
                self.play_card(card, cost_action=False)

    ###########################################################################
    def _play_card_tokens(self, card: Card) -> None:
        """Play any tokens on a card"""
        tkns = self.which_token(card.name)
        if Token.PLUS_1_ACTION in tkns:
            self.output("Gaining action from +1 Action token")
            self.add_actions(1)
        if Token.PLUS_1_CARD in tkns:
            try:
                if c := self.pickup_card():
                    self.output(f"Picked up {c} from +1 Card token")
            except NoCardException:
                pass
        if Token.PLUS_1_COIN in tkns:
            self.output("Gaining coin from +1 Coin token")
            self.coins += 1
        if Token.PLUS_1_BUY in tkns:
            self.output("Gaining buy from +1 Buy token")
            self.buys += 1

    ###########################################################################
    def _hook_pre_play(self, card: Card) -> dict[OptionKeys, str]:
        """Hook before an action card is played"""
        options: dict[OptionKeys, str] = {}
        for crd in self.piles[Piles.DURATION] + self.piles[Piles.PLAYED] + self.game.prophecy:
            options |= crd.hook_pre_play(game=self.game, player=self.as_player, card=card)
        return options

    ###########################################################################
    def hook_all_players_pre_play(self, card: Card) -> dict[OptionKeys, str]:
        """Call the hook_all_players_pre_play() hook for all relevant cards"""
        options: dict[OptionKeys, str] = {}
        for player in self.game.player_list():
            for crd in player.piles[Piles.DURATION]:
                options |= crd.hook_all_players_pre_play(game=self.game, player=self.as_player, owner=player, card=card)
        return options

    ###########################################################################
    def hook_all_players_post_play(self, card: Card) -> dict[OptionKeys, Any]:
        """Call the hook_all_players_post_play() hook for all relevant cards"""
        options: dict[OptionKeys, Any] = {}
        for player in self.game.player_list():
            for crd in player.piles[Piles.DURATION]:
                options |= crd.hook_all_players_post_play(
                    game=self.game, player=self.as_player, owner=player, card=card
                )
        return options

    ###########################################################################
    def move_after_play(self, card: Card, force: bool = False) -> None:
        """Move the card to its next location after it has been played"""
        if not force and card.isDuration():
            self.move_card(card, Piles.DURATION)
        elif not force and card.isReserve():
            self.move_card(card, Piles.RESERVE)
        # Cards should already be in Played so no need to move the there

    ###########################################################################
    def _play_limit_check(self) -> bool:
        """Did we hit limits on number of cards we can play - False if we can't play"""
        if self.limits[Limits.PLAY] is not None:
            if self.limits[Limits.PLAY] <= 0:
                return False
        return True

    ###########################################################################
    def call_reserve(self, card: str | Card) -> Optional[Card]:
        """Call a card from the reserve"""
        if isinstance(card, str):
            card = self.piles[Piles.RESERVE][card]  # type: ignore
            if not card:
                return None
        assert isinstance(card, Card)
        self.output(f"Calling {card} from Reserve")
        self.currcards.append(card)
        card.hook_call_reserve(game=self.game, player=self.as_player)
        self.currcards.pop()
        self.piles[Piles.RESERVE].remove(card)
        self.add_card(card, Piles.PLAYED)
        return card

    ###########################################################################
    def _play_limit(self):
        """Use up the play limit if we are using them"""
        if self.limits[Limits.PLAY] is not None:
            self.limits[Limits.PLAY] -= 1

    ###########################################################################
    def _play_enough_actions(self, card: Card, cost_action: bool) -> bool:
        """Do we have enough actions to play this card"""
        if card.isAction() and cost_action and self.phase not in (Phase.NIGHT, Phase.BUY):
            self.actions -= 1
        if self.actions.get() < 0:  # pragma: no cover
            self.actions.set(0)
            return False
        return True

    ###########################################################################
    def play_card(
        self,
        card: Card,
        discard: bool = True,
        cost_action: bool = True,
        post_action_hook: bool = True,
        move_card: bool = True,
    ) -> None:
        """Play the card {card}"""
        options: dict[OptionKeys, Any] = {
            OptionKeys.SKIP_CARD: False,
            OptionKeys.DISCARD: discard,
        }
        if not self._play_limit_check():
            self.output(f"Can't play {card} due to limits in number of plays")
            return
        self.debug(card, f"play_card({card=}, {discard=}, {cost_action=})")
        if not self._play_enough_actions(card, cost_action):
            self.output("Not enough actions")
            return

        self.output(f"Playing {card}")
        self._play_limit()
        self.currcards.append(card)
        options |= self._hook_pre_play(card)
        options |= self.hook_all_players_pre_play(card)

        # Card is now "in play"
        if move_card:
            self.move_card(card, Piles.PLAYED)
        self._play_card_tokens(card)
        if card.isOmen():
            self.game.remove_sun_token()

        if options[OptionKeys.DISCARD]:
            self.move_after_play(card, options[OptionKeys.SKIP_CARD])

        if not options[OptionKeys.SKIP_CARD]:
            self.card_benefits(card)
        if post_action_hook:
            self._post_play_hooks(card)
        self.currcards.pop()

    ###########################################################################
    def card_benefits(self, card: Card) -> None:
        """Gain the benefits of the card being played - including special()"""
        self.add_actions(card.actions)
        self.coins += self.hook_spend_value(card, actual=True)
        self.buys += card.buys
        self.favors += card.favors
        self.potions += card.potion

        modifier = 0
        if self.card_token and card.cards:
            self.output("-1 Card token reduces cards drawn")
            self.card_token = False
            modifier = -1

        for _ in range(card.cards + modifier):
            with contextlib.suppress(NoCardException):
                self.pickup_card()

        if self.phase == Phase.NIGHT:
            card.night(game=self.game, player=self.as_player)
        else:
            card.special(game=self.game, player=self.as_player)

    ###########################################################################
    def _post_play_hooks(self, card: Card) -> None:
        """Do all the post play hooks"""
        self.hook_all_players_post_play(card)
        for other_card in self.relevant_cards():
            self.currcards.append(other_card)
            other_card.hook_post_play(game=self.game, player=self.as_player, card=card)
            self.currcards.pop()

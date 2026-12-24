"""Buying related parts of a player"""

import operator
from typing import Optional, Any, Callable

from dominion import Piles, NoCardException, Limits, Token, Event, OptionKeys
from dominion.Card import Card, CardType
from dominion.PlayArea import PlayArea
from dominion.Project import Project
from dominion.player_parts import PlayerBase


###########################################################################
class BuyingMixin(PlayerBase):

    ###########################################################################
    def buy_card(self, card_name: str) -> None:
        """Buy a card"""
        assert isinstance(card_name, str), f"buy_card({card_name=}) {type(card_name)=}"
        card = self.game.card_instances[card_name]
        cost = self.card_cost(card)

        if not self.pre_buy_checks(card):
            return

        try:
            new_card = self.gain_card(card.name)
        except NoCardException:
            self.output(f"Couldn't buy card - no more {card.name}s available")
            return
        self.debug(new_card, f"buy_card({card_name=})")
        self.coins -= cost
        self.buys -= 1
        self.limits[Limits.BUY] -= 1
        if new_card.isDebt():
            self.debt += new_card.debtcost

        if new_card.overpay and self.coins.get():
            self.overpay(new_card)
        if self.game.card_piles[new_card.pile].embargo_level:
            self._buy_card_embargo(new_card)

        self.stats["bought"].append(new_card)
        self.output(f"Bought {new_card} for {cost} coin")
        self.hook_buy_card(new_card)
        new_card.hook_buy_this_card(game=self.game, player=self.as_player)
        self.hook_all_players_buy_card(new_card)

    ###########################################################################
    def card_cost(self, card: Card) -> int:
        """Return cost of a card with all modifiers"""
        assert isinstance(card, (Card, Project, Event)), f"Card{card=} {type(card)=}"
        cost = card.cost
        if Token.MINUS_2_COST in self.which_token(card.name):
            cost -= 2
        for crd in self.relevant_cards():
            cost += crd.hook_card_cost(game=self.game, player=self.as_player, card=card)
        cost += card.hook_this_card_cost(game=self.game, player=self.as_player)
        return max(0, cost)

    ###########################################################################
    def cards_under(
        self, coin: int, num_potions: int = 0, types: Optional[dict[CardType, bool]] = None, debt_ok: bool = True
    ) -> list[Card]:
        """Return the list of cards for under cost"""
        return self.cards_affordable(operator.le, coin, num_potions, types, debt_ok)

    ###########################################################################
    def cards_worth(
        self,
        coin: int,
        num_potions: int = 0,
        types: Optional[dict[CardType, bool]] = None,
        debt_ok: bool = True,
    ) -> list[Card]:
        """Return the list of cards that are exactly cost"""
        return self.cards_affordable(operator.eq, coin, num_potions, types, debt_ok)

    ###########################################################################
    def cards_over(
        self,
        coin: int,
        num_potions: int = 0,
        types: Optional[dict[CardType, bool]] = None,
        debt_ok: bool = True,
    ) -> list[Card]:
        """Return the list of cards that cost more than"""
        return self.cards_affordable(operator.gt, coin, num_potions, types, debt_ok)

    ###########################################################################
    def pre_buy_checks(self, card: Card) -> bool:
        """Pre buy checks - make sure we can buy the card"""
        if not self.buys:
            return False
        if not self.limits[Limits.BUY]:
            self.output("Buy limit stops buying")
            return False
        if self.debt:
            self.output("Must pay off debt first")
            return False
        if not card.always_buyable and self.coins.get() < self.card_cost(card):
            self.output("You can't afford this")
            return False
        return True

    ###########################################################################
    def replace_card(self, src: Card, dst: str, **kwargs: Any) -> None:
        """Replace the {src} card with the {dst} card"""
        # New card goes into hand as it is about to be discarded
        destination = kwargs.get("destination", Piles.DISCARD)
        assert isinstance(src, Card), f"replace_card {src=} {type(src)=}"
        assert isinstance(dst, str), f"replace_card {dst=} {type(dst)=}"

        if self.gain_card(card_name=dst, destination=destination, callhook=False):
            card_pile = self.game.card_piles[src.name]
            card_pile.add(src)
            src.player = None
            src.location = Piles.CARDPILE
            self.piles[Piles.PLAYED].remove(src)

    ###########################################################################
    def gain_card(
        self,
        card_name: Optional[str] = None,
        destination: Piles = Piles.DISCARD,
        new_card: Optional[Card] = None,
        callhook: bool = True,
    ) -> Card:
        """Add a new card to the players set of cards from a card pile, return the card gained"""

        options: dict[OptionKeys, Any] = {}
        if new_card is None:
            assert card_name is not None
            new_card = self._gain_card_from_name(card_name)
        if new_card is None:
            raise NoCardException

        if callhook:
            options |= self._gain_card_hooks(new_card)

        if options.get(OptionKeys.REPLACE):  # Replace is to gain a different card
            new_card = self._gain_card_replace(new_card, options[OptionKeys.REPLACE])

        if new_card is None:
            raise NoCardException
        self.debug(new_card, f"gain_card({card_name=}, {destination=})")
        self.stats["gained"].append(new_card)
        destination = options.get(OptionKeys.DESTINATION, destination)

        if Token.TRASHING in self.which_token(new_card.name):
            self.output("Trashing token allows you to trash a card")
            self.plr_trash_card()

        if options.get(OptionKeys.TRASH, False):
            self.add_card(new_card, Piles.HAND)
            self.trash_card(new_card)
            return new_card

        # check for un-exiling
        if new_card.name in self.piles[Piles.EXILE]:
            self.check_unexile(new_card.name)

        if not options.get(OptionKeys.DONTADD):
            self.move_card(new_card, destination)

        if options.get(OptionKeys.EXILE):
            self.exile_card(new_card)

        if options.get(OptionKeys.SHUFFLE, False):
            self.piles[Piles.DECK].shuffle()

        return new_card

    ###########################################################################
    def _gain_card_replace(self, old_card: Card, new_card_name: str) -> Card:
        """Replace the card just gained"""
        self.move_card(old_card, Piles.CARDPILE)
        try:
            new_card = self.get_card_from_pile(new_card_name)
        except NoCardException:
            self.output(f"No more {new_card_name}")
            raise
        return new_card

    ###########################################################################
    def _gain_card_from_name(self, card_name: str) -> Card:
        """Return the card if a name was specified"""
        if card_name == "Loot":
            pile = "Loot"
        else:
            pile = self.game.card_instances[card_name].pile
        if not pile:
            pile = card_name
        new_card = self.get_card_from_pile(pile)
        return new_card

    ###########################################################################
    def _buy_card_embargo(self, new_card: Card) -> None:
        """Handle Embargo on the card bought"""
        for _ in range(self.game.card_piles[new_card.pile].embargo_level):
            try:
                self.gain_card("Curse")
            except NoCardException:
                self.output("No more Curses")
            else:
                self.output("Gained a Curse from embargo")

    ###########################################################################
    def hook_all_players_buy_card(self, card: Card) -> None:
        for player in self.game.player_list():
            for crd in player.piles[Piles.DURATION]:
                crd.hook_all_players_buy_card(game=self.game, player=self.as_player, owner=player, card=card)
        for crd in self.game.landmarks.values():
            crd.hook_all_players_buy_card(game=self.game, player=self.as_player, owner=self.as_player, card=card)

    ###########################################################################
    def overpay(self, card: Card) -> None:
        """https://wiki.dominionstrategy.com/index.php/Overpay"""
        options = [(f"Spend {i} more", i) for i in range(self.coins.get() + 1)]
        ans = self.plr_choose_options("How much do you wish to overpay?", *options)
        if ans > 0:
            card.hook_overpay(game=self.game, player=self.as_player, amount=ans)
            self.coins -= ans

    ###########################################################################
    def buy_project(self, project: Project) -> None:
        """Buy a project"""
        assert issubclass(project.__class__, Project)
        if not self.buys:
            self.output("Need a buy to buy a project")
            return
        if self.debt:
            self.output("Must pay off debt first")
            return
        if self.coins.get() < project.cost:
            self.output(f"Need {project.cost} coins to buy this project")
            return
        if not self.assign_project(project.name):
            return
        self.buys -= 1
        self.coins -= project.cost
        self.debt += project.debtcost
        self.buys += project.buys

    ###########################################################################
    def hook_pre_buy(self) -> None:
        """Hook that fires off before the buy phase"""
        for card in self.relevant_cards():
            self.currcards.append(card)
            card.hook_pre_buy(game=self.game, player=self.as_player)
            self.currcards.pop()

    ###########################################################################
    def hook_allowed_to_buy(self, card: Card) -> bool:
        """Hook to check if you are allowed to buy a card"""
        return card.hook_allowed_to_buy(game=self.game, player=self.as_player)

    ###########################################################################
    def hook_buy_card(self, card: Card) -> None:
        """Hook for after purchasing a card"""
        for c in self.relevant_cards():
            c.hook_buy_card(game=self.game, player=self.as_player, card=card)

    ###########################################################################
    def cards_affordable(
        self,
        oper: Callable[[int, int], bool],
        coin: Optional[int],
        num_potions: int,
        types: Optional[dict[CardType, bool]],
        debt_ok: bool = False,
    ) -> list[Card]:
        """Return the list of cards for under|equal|over cost
        {coin} {num_potions} are the resources constraints we have
        """
        affordable = PlayArea("affordable")
        if types is None:
            types = {}
        types = self._type_selector(types)
        for _, pile in self.game.get_card_piles():
            if not pile:
                continue
            card = pile.get_top_card()
            if card is None:
                continue
            cost = self.card_cost(card)
            if not self.select_by_type(card, types):
                continue
            if not card.purchasable or not card.insupply:
                continue
            if not debt_ok and card.debtcost > 0:
                continue
            if card.always_buyable:
                affordable.add(card)
                continue
            if coin is None:
                affordable.add(card)
                continue
            if card.debtcost and not card.cost:
                affordable.add(card)
                continue
            if card.potcost and num_potions == 0:
                continue
            if oper(cost, coin):
                affordable.add(card)
                continue
        affordable.sort(key=self.card_cost)
        affordable.sort(key=lambda x: x.basecard)
        return list(affordable)

    ###########################################################################
    def _gain_card_hooks(self, gained_card: Card) -> dict[OptionKeys, Any]:
        """Hook which is fired by a card being obtained by a player
        There are a lot of different hooks so centralise them
        """
        assert isinstance(gained_card, Card)
        options: dict[OptionKeys, Any] = {}
        options |= self._hook_any_gain_card(gained_card)
        options |= self._hook_gain_card(gained_card)
        options |= self._hook_gain_this_card(gained_card)
        options |= self._hook_all_players_gain_card(gained_card)
        return options

    ###########################################################################
    def _hook_any_gain_card(self, gained_card: Card) -> dict[OptionKeys, Any]:
        """Trigger any game wide rather than in-play hard"""
        options: dict[OptionKeys, Any] = {}
        for card in list(self.game.card_instances.values()) + list(self.game.events.values()):
            self.currcards.append(card)
            options |= card.hook_any_gain_card(self.game, self.as_player, gained_card)
            self.currcards.pop()
        return options

    ###########################################################################
    def _hook_gain_card(self, gained_card: Card) -> dict[OptionKeys, Any]:
        """Run the hook_gain_card() for all relevant cards"""
        options: dict[OptionKeys, Any] = {}
        for card in self.relevant_cards():
            self.currcards.append(card)
            options |= card.hook_gain_card(game=self.game, player=self.as_player, card=gained_card)
            self.currcards.pop()
        return options

    ###########################################################################
    def _hook_gain_this_card(self, gained_card: Card) -> dict[OptionKeys, Any]:
        """Run the hook_gain_this_card() for all relevant cards"""
        options: dict[OptionKeys, Any] = {}
        self.currcards.append(gained_card)
        options |= gained_card.hook_gain_this_card(game=self.game, player=self.as_player)
        self.currcards.pop()

        return options

    ###########################################################################
    def _hook_all_players_gain_card(self, gained_card: Card) -> dict[OptionKeys, Any]:
        """Run the hook_all_players_gain_card() for all relevant cards"""
        options: dict[OptionKeys, Any] = {}

        for player in self.game.player_list():
            for card in player.relevant_cards():
                self.currcards.append(card)
                try:
                    options |= card.hook_all_players_gain_card(
                        game=self.game, player=self.as_player, owner=player, card=gained_card
                    )
                except TypeError:
                    print(f"HAPGC: failed on {card}")
                    raise
                self.currcards.pop()

        return options

    ###########################################################################
    def check_unexile(self, card_name: str) -> None:
        """Give players option to un-exile card"""
        num = sum(1 for _ in self.piles[Piles.EXILE] if _.name == card_name)
        choices = [
            (f"Un-exile {num} x {card_name}", True),
            ("Do nothing", False),
        ]
        if self.plr_choose_options(f"Un-exile {card_name}", *choices):
            self.unexile(card_name)

    ###########################################################################
    def unexile(self, cardname: str) -> int:
        """Un-exile cards
        Return number un-exiled"""
        count = 0
        if not self.piles[Piles.EXILE]:
            return 0
        for card in list(self.piles[Piles.EXILE]):
            if card.name == cardname:
                self.move_card(card, Piles.DISCARD)
                count += 1
        return count

    ###########################################################################
    def assign_project(self, project: str) -> bool:
        project_card = self.game.projects[project]
        if len(self.projects) == 2:
            self.output("Can't have more than two projects")
            return False
        if project in [_.name for _ in self.projects]:
            self.output(f"Already have project {project}")
            return False
        self.projects.append(project_card)
        return True

    ###########################################################################
    def exile_card_from_supply(self, card_name: str) -> None:
        """Exile a card from supply"""
        try:
            card = self.get_card_from_pile(card_name)
        except NoCardException:
            self.output(f"No more {card_name} in supply")
            return
        self.add_card(card, Piles.EXILE)

    ###########################################################################
    def exile_card(self, card: Card) -> None:
        """Send a card to the exile pile"""
        self.debug(card, f"exile_card({card=})")
        self.move_card(card, Piles.EXILE)

    ###########################################################################
    @classmethod
    def select_by_type(cls, card: Card, types: dict[CardType, bool]) -> bool:
        """Return if a card is of the specified type"""
        assert isinstance(card, Card), f"select_by_type {card=} {type(card)=}"
        if card.isAction() and not types[CardType.ACTION]:
            return False
        if card.isVictory() and not types[CardType.VICTORY]:
            return False
        if card.isTreasure() and not types[CardType.TREASURE]:
            return False
        if card.isNight() and not types[CardType.NIGHT]:
            return False
        if card.isCurse() and not types[CardType.CURSE]:
            return False
        return True

    ###########################################################################
    def _get_buyable_prompt(self, cost: int, modifier: str) -> str:
        """Return the prompt for buying cards"""
        prompt = "Gain a card "
        assert modifier in ("less", "equal", "greater")
        if cost:
            if modifier == "less":
                prompt += f"costing up to {cost}"
            elif modifier == "equal":
                prompt += f"costing exactly {cost}"
            elif modifier == "greater":
                prompt += f"costing more than {cost}"
        return prompt

    ###########################################################################
    def _get_buyable(self, cost: int, modifier: str, **kwargs: Any) -> list[Card]:
        """Return the list of cards that are buyable for cost"""
        types = kwargs.get("types", {})
        buyable: list[Card] = []
        assert modifier in ("less", "equal", "greater")
        types = self._type_selector(types)
        num_potions = self.piles[Piles.HAND].count("Potion")
        if kwargs.get("ignore_potcost", False):
            num_potions = 1
        match modifier:
            case "less":
                buyable = self.cards_under(cost, types=types, num_potions=num_potions)
            case "equal":
                buyable = self.cards_worth(cost, types=types, num_potions=num_potions)
            case "greater":
                buyable = self.cards_over(cost, types=types, num_potions=num_potions)
            case _:  # pragma: no cover
                raise AssertionError(f"{modifier=} not supported")
        buyable = [_ for _ in buyable if _.purchasable]
        if not kwargs.get("ignore_debt", False):
            buyable = [_ for _ in buyable if not _.debtcost]
        buyable = [_ for _ in buyable if _.name not in kwargs.get("exclude", [])]
        return buyable

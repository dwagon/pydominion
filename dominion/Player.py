#!/usr/bin/env python3
"""All the Player based stuff"""

from __future__ import annotations

import contextlib
import inspect
from collections import defaultdict
from typing import Any, Optional, TYPE_CHECKING

from dominion import Piles, Phase, Limits, NoCardException, Whens, OptionKeys, Prompt, Token, Action
from dominion.Artifact import Artifact
from dominion.Boon import Boon
from dominion.Card import Card, CardType
from dominion.Counter import Counter
from dominion.Event import Event
from dominion.Hex import Hex
from dominion.Option import Option
from dominion.PlayArea import PlayArea
from dominion.Project import Project
from dominion.State import State
from dominion.Way import Way
from dominion.player_parts import ScoringMixin, BuyingMixin, ChoicesMixin, SetupMixin, ZoneMixin, PlayMixin

if TYPE_CHECKING:
    from dominion.Game import Game


###############################################################################
###############################################################################
###############################################################################
class Player(ScoringMixin, BuyingMixin, ChoicesMixin, SetupMixin, ZoneMixin, PlayMixin):
    """All things player - generally subclassed for interface reasons"""

    def __init__(
        self,
        game: "Game",
        name: str,
        quiet: bool = False,
        **kwargs: Any,
    ) -> None:
        self.game = game
        self.name = name
        self.quiet = quiet
        self.currcards: list[Card] = []
        self.score: dict[str, int] = {}
        self.had_cards: list[Card] = []
        self.messages: list[str] = []
        self.piles: dict[Piles, PlayArea] = {
            Piles.HAND: PlayArea(Piles.HAND, game=self.game),
            Piles.EXILE: PlayArea(Piles.EXILE, game=self.game),
            Piles.DURATION: PlayArea(Piles.DURATION, game=self.game),
            Piles.DEFER: PlayArea(Piles.DEFER, game=self.game),
            Piles.DECK: PlayArea(Piles.DECK, game=self.game),
            Piles.PLAYED: PlayArea(Piles.PLAYED, game=self.game),
            Piles.DISCARD: PlayArea(Piles.DISCARD, game=self.game),
            Piles.RESERVE: PlayArea(Piles.RESERVE, game=self.game),
        }
        self.projects: list[Project] = []
        self.states: list[State] = []
        self.artifacts: list[Artifact] = []

        self.buys = Counter("Buys", 1)
        self.actions = Counter("Actions", 1)
        self.coins = Counter("Coins", 0)
        self.potions = Counter("Potions", 0)
        self.villagers = Counter("Villager", 0)
        self.debt = Counter("Debt", 0)
        self.coffers = Counter("Coffers", 0)
        self.favors = Counter("Favors", 0)
        self.newhandsize = 5
        self.specials: dict[str, Any] = {}  # Used by cards for special reasons
        self.limits: dict[Limits, Any] = {Limits.PLAY: None, Limits.BUY: 999}
        self.card_token: bool = False
        self.coin_token: bool = False
        self.journey_token: bool = True
        self.test_input: list[str] = []
        self.forbidden_to_buy: list[Card] = []
        self.played_events = PlayArea("played_events", game=self.game)
        self.played_ways: list[tuple[Way, Card]] = []
        self.once: dict[str, bool] = {}
        self.turn_number = 0
        self.stats: dict[str, list[Card]] = {"gained": [], "bought": [], "trashed": []}
        self.secret_count = 0  # Hack to count cards that aren't anywhere normal
        self.end_of_game_cards: list[Card] = []
        self.phase: Phase = Phase.NONE
        self.misc = {"is_start": False, "cleaned": False}
        self.skip_turn: bool = False
        self.uuid: str = ""
        self._initial_deck(kwargs.get("heirlooms", None), kwargs.get("use_shelters", False))
        self._initial_tokens()
        self.pick_up_hand()
        game.output(f"Player {name} is at the table")

    ###########################################################################
    def print_state(self) -> None:
        """Print the player state for debugging"""
        print(f"\n{self.name} {self.turn_number} --------------------------")
        print(f"  state: {', '.join([_.name for _ in self.states])}")
        print(f"  artifacts: {', '.join([_.name for _ in self.artifacts])}")
        print(f"  projects: {', '.join([_.name for _ in self.projects])}")
        for pile in self.piles:
            self.piles[pile].dump(f"  {pile.name}")
        print(f"  score: {self.get_score()} {self.get_score_details()}")
        print(f"  tokens: {self.tokens}")
        print(f"  phase: {self.phase}")
        print(
            f"  coin={self.coins.get()} debt={self.debt.get()} actions={self.actions.get()}"
            f" buys={self.buys.get()} favors={self.favors.get()}"
            f" coffers={self.coffers.get()}"
            f" villagers={self.villagers.get()} potions={self.potions.get()}"
        )
        print("  messages:")
        for msg in self.messages:
            print(f"\t{msg}")

    ###########################################################################
    def replace_traveller(self, src: Card, replace_with: str) -> None:
        """For traveller cards replace the src card with a copy of the
        dst card"""
        assert isinstance(src, Card)
        assert isinstance(replace_with, str)

        if src not in self.piles[Piles.PLAYED]:
            self.output(f"Not activating {src} traveller as not played")
            return

        if self.game.card_piles[replace_with].is_empty():
            self.output(f"No more {replace_with} cards")
            return

        if self.plr_choose_options(
            "Replace Traveller",
            (f"Keep {src}", False),
            (f"Replace with a {replace_with}?", True),
        ):
            self.replace_card(src, replace_with, destination=Piles.HAND)

    ###########################################################################
    def flip_journey_token(self) -> bool:
        """Flip a journey token - and return its new state"""
        self.journey_token = not self.journey_token
        return self.journey_token

    ###########################################################################
    def receive_hex(self, hx: Optional[Hex] = None) -> None:
        """Receive a hex"""
        if hx is None:
            hx = self.game.receive_hex()
        if hx is None:
            self.output("No more hexes")
            return
        self.output(f"Received {hx} as a hex")
        self.output(hx.description(self))
        for _ in range(hx.cards):
            with contextlib.suppress(NoCardException):
                self.pickup_card()
        self.add_actions(hx.actions)
        self.buys += hx.buys
        self.coins += self.hook_spend_value(hx, actual=True)
        hx.special(game=self.game, player=self)
        self.game.discard_hex(hx)

    ###########################################################################
    def receive_boon(self, boon: Optional[Boon] = None, discard: bool = True) -> Optional[Boon]:
        """Receive a boon"""
        if boon is None:
            boon = self.game.receive_boon()
        if boon is None:
            self.output("No more boons")
            return None
        self.output(f"Received {boon} as a boon")
        self.output(boon.description(self))
        for _ in range(boon.cards):
            with contextlib.suppress(NoCardException):
                self.pickup_card()
        self.add_actions(boon.actions)
        self.buys += boon.buys
        self.coins += self.hook_spend_value(boon, actual=True)
        boon.special(game=self.game, player=self)
        if discard:
            self.game.discard_boon(boon)
        return boon

    ###########################################################################
    def do_once(self, name: str) -> bool:
        """Allow a player to do something once per turn"""
        if self.has_done_once(name):
            return False
        self.once[name] = True
        return True

    ###########################################################################
    def has_done_once(self, name: str) -> bool:
        """Check if the player has done the thing already"""
        return name in self.once

    ###########################################################################
    def place_token(self, token: Token, pilename: str) -> None:
        """Place a token on the specified pile"""
        assert isinstance(token, Token)
        self.tokens[token] = pilename

    ###########################################################################
    def which_token(self, pilename: str) -> list[Token]:
        """Return which token(s) are on a cardstack"""
        assert isinstance(pilename, str)
        return [token for token, location in self.tokens.items() if location == pilename]

    ###########################################################################
    def reveal_card(self, card: Card) -> None:
        """Reveal a card to everyone"""
        if not card:
            return
        self.game.output(f"{self.name} reveals {card}")
        card.hook_reveal_this_card(game=self.game, player=self)

    ###########################################################################
    def top_card(self) -> Card:
        """Return the top card from the deck but don't pick it up"""
        if not self.piles[Piles.DECK]:
            self.refill_deck()
        if not self.piles[Piles.DECK]:
            self.output("No more cards in deck")
            raise NoCardException
        return self.piles[Piles.DECK].top_card()

    ###########################################################################
    def debug(self, card: Card, msg: str) -> None:  # pragma: no coverage
        """Debug card messages"""
        if card.debug:
            func_calls = []
            stack = inspect.stack()
            for rec in stack:
                if "pydominion" not in rec.filename:
                    continue
                if rec.function == "<module>":
                    break
                func_calls.append(f"{rec.function}: {rec.lineno}")
            print(f"# DBG {msg} {func_calls[1:]}")

    ###########################################################################
    def _get_whens(self) -> list[Whens]:
        """Return when we are for calling reserve cards"""
        whens: list[Whens] = [Whens.ANY]
        for card in self.piles[Piles.PLAYED]:
            if card.isAction() and self.phase == Phase.ACTION:
                whens.append(Whens.POSTACTION)
        if self.misc["is_start"]:
            whens.append(Whens.START)
        return whens

    ###########################################################################
    def _card_check(self) -> None:
        """Check card locations match those locations"""
        for pile, contents in self.piles.items():
            for card in contents:
                assert card.location == pile, f"{self.name} {card=} {pile=} {card.location=}"

    ###########################################################################
    def turn(self) -> None:
        """Have a player turn"""
        self.start_turn()
        self.do_turn()
        self.end_turn()

    ###########################################################################
    def do_turn(self) -> None:
        """Have a turn as the player"""
        self.turn_number += 1
        print()
        self.output(f"{'#' * 30} Turn {self.turn_number} {'#' * 30}")
        stats = f"({self.get_score()} points, {self.count_cards()} cards)"
        if self.skip_turn:
            self.skip_turn = False
            return
        self.output(f"{self.name}'s Turn {stats}")
        self.phase = Phase.ACTION
        # This bizarre loop is so cards can change player phases
        while True:
            self._card_check()  # DEBUG
            match self.phase:
                case Phase.ACTION:
                    self.action_phase()
                    if self.phase == Phase.ACTION:
                        self.phase = Phase.BUY
                case Phase.BUY:
                    self.buy_phase()
                    if self.phase == Phase.BUY:
                        self.phase = Phase.NIGHT
                case Phase.NIGHT:
                    self.night_phase()
                    if self.phase == Phase.NIGHT:
                        self.phase = Phase.CLEANUP
                case Phase.CLEANUP:
                    self.cleanup_phase()
                    break
        self._card_check()  # DEBUG

    ###########################################################################
    def night_phase(self) -> None:
        """Do the Night Phase"""
        nights = [_ for _ in self.piles[Piles.HAND] if _.isNight()]
        if not nights:
            return
        self.output("************ Night Phase ************")
        while True:
            Prompt.display_overview(self)
            options = Prompt.choice_selection(self)
            prompt = Prompt.generate_prompt(self)

            opt = self.user_input(options, prompt)
            self._perform_action(opt)
            if opt["action"] == Action.QUIT:
                return

    ###########################################################################
    def action_phase(self) -> None:
        """Do the Action phase"""
        self.output("************ Action Phase ************")
        while True:
            Prompt.display_overview(self)
            options = Prompt.choice_selection(self)
            prompt = Prompt.generate_prompt(self)

            opt = self.user_input(options, prompt)
            self._perform_action(opt)
            if opt["action"] == Action.QUIT:
                return

    ###########################################################################
    def buy_phase(self) -> None:
        """Do the Buy phase"""
        self.output("************ Buy Phase ************")
        self.hook_pre_buy()
        while True:
            Prompt.display_overview(self)
            options = Prompt.choice_selection(self)
            prompt = Prompt.generate_prompt(self)

            opt = self.user_input(options, prompt)
            self._perform_action(opt)
            if opt["action"] == Action.QUIT:
                break
        self.hook_end_buy_phase()

    ###########################################################################
    def playable_actions(self) -> list[Card]:
        """Return a list of playable actions from hand, shadows from deck etc"""
        actions = []
        for card in self.piles[Piles.HAND]:
            if card.isAction():
                actions.append(card)
        for card in self.piles[Piles.DECK]:
            if card.isAction() and card.isShadow():
                actions.append(card)
        return actions

    ###########################################################################
    def hook_end_buy_phase(self) -> None:
        for card in self.piles[Piles.PLAYED] + self.projects:
            card.hook_end_buy_phase(game=self.game, player=self)

    ###########################################################################
    def cleanup_phase(self) -> None:
        """Cleanup Phase"""
        # Save the cards we had so that the hook_end_turn has something to apply against
        options: dict[OptionKeys, Any] = {}
        self.had_cards = (
            self.piles[Piles.PLAYED]
            + self.piles[Piles.RESERVE]
            + self.played_events
            + PlayArea(initial=list(self.game.landmarks.values()))
            + self.piles[Piles.DURATION]
        )

        self.game.cleanup_boons()
        if self.game.prophecy:
            self.currcards.append(self.game.prophecy)
            self.game.prophecy.hook_cleanup(self.game, self)
            self.currcards.pop()
        for trait in self.game.traits.values():
            self.currcards.append(trait)
            options |= trait.hook_cleanup(self.game, self)
            self.currcards.pop()
        for card in self.piles[Piles.PLAYED] + self.piles[Piles.RESERVE] + self.artifacts:
            self.currcards.append(card)
            options |= card.hook_cleanup(self.game, self)
            self.currcards.pop()
        for event in self.played_events:
            self.currcards.append(event)
            options |= event.hook_cleanup(self.game, self)
            self.currcards.pop()
        if self.game.ally:
            self.currcards.append(self.game.ally)
            options |= self.game.ally.hook_cleanup(self.game, self)
            self.currcards.pop()
        self.discard_hand(options)
        self.pick_up_hand()
        self.misc["cleaned"] = True

    ###########################################################################
    def start_turn(self) -> None:
        """Start of a players turn - reset everything"""
        self.phase = Phase.START
        self.buys.set(1)
        self.actions.set(1)
        self.coins.set(0)
        self.potions.set(0)
        self.played_ways = []
        self.misc = {"is_start": True, "cleaned": False}
        self.stats = {"gained": [], "bought": [], "trashed": []}
        Prompt.display_overview(self)
        self._hook_start_turn()
        self._duration_start_turn()
        self._defer_start_turn()

    ###########################################################################
    def _defer_start_turn(self) -> None:
        """Perform the defer-pile cards at the start of the turn"""
        for card in list(self.piles[Piles.DEFER]):
            self.output(f"Playing deferred {card}")
            self.currcards.append(card)
            self.move_card(card, Piles.HAND)
            self.play_card(card, cost_action=False)
            self.currcards.pop()

    ###########################################################################
    def _duration_start_turn(self) -> None:
        """Perform the duration pile at the start of the turn"""
        for card in list(self.piles[Piles.DURATION]):
            options: dict[OptionKeys, Any] = {OptionKeys.DESTINATION: Piles.PLAYED}
            if not card.permanent:
                self.output(f"Playing {card} from duration pile")
            self.currcards.append(card)
            upd_opts = card.duration(game=self.game, player=self)
            if isinstance(upd_opts, dict):
                options.update(upd_opts)
            self.currcards.pop()
            if not card.permanent:
                # Handle case where cards move themselves elsewhere
                if card.location != Piles.DURATION:
                    continue
                self.move_card(card, options[OptionKeys.DESTINATION])
        for event in self.game.events.values():
            event.duration(game=self.game, player=self)

    ###########################################################################
    def _hook_start_turn(self) -> None:
        """Start of turn hooks"""
        for card_name in self.game.card_instances:
            self.game.card_instances[card_name].hook_start_every_turn(self.game, self)
        for event_name in self.game.events:
            self.game.events[event_name].hook_start_every_turn(self.game, self)
        for card in self.relevant_cards():
            self.currcards.append(card)
            card.hook_start_turn(self.game, self)
            self.currcards.pop()

    ###########################################################################
    def end_turn(self) -> None:
        """End of turn"""
        if not self.misc["cleaned"]:
            self.cleanup_phase()
        self.limits[Limits.PLAY] = None
        self.limits[Limits.BUY] = 999
        self.end_turn_hooks()
        self.newhandsize = 5
        self.played_events = PlayArea("played_events", initial=[])
        self.messages = []
        self.forbidden_to_buy = []
        self.once = {}
        self.phase = Phase.NONE
        self.had_cards = []

    ###########################################################################
    def end_turn_hooks(self):
        """Call all the various end_turn related hooks"""
        for card in self.had_cards:
            self.currcards.append(card)
            card.hook_end_turn(game=self.game, player=self)
            self.currcards.pop()
        for trait in self.game.traits.values():
            trait.hook_end_turn(game=self.game, player=self)
        if self.game.ally:
            self.currcards.append(self.game.ally)
            self.game.ally.hook_end_turn(game=self.game, player=self)
            self.currcards.pop()

    ###########################################################################
    def hook_spend_value(self, card: Card, actual: bool = False) -> int:
        """How much do you get for spending the card
        If actual is True then we are spending the coin rather than
        just working out what we would get for spending it
        """
        val = card.hook_coinvalue(game=self.game, player=self)
        for c in self.piles[Piles.PLAYED]:
            val += c.hook_spend_value(game=self.game, player=self, card=card)
        for s in self.states:
            val += s.hook_spend_value(game=self.game, player=self, card=card)
        if val and self.coin_token:
            val -= 1
            if actual:
                self.coin_token = False
        return val

    ###########################################################################
    def has_defense(self, attacker: "Player", verbose: bool = True) -> bool:
        """Does this player have a defense against attack"""
        for crd in self.piles[Piles.HAND]:
            if crd.has_defense():
                if verbose:
                    attacker.output(f"Player {self.name} is defended")
                return True
        return False

    ###########################################################################
    def add_actions(self, num: int = 1) -> None:
        assert isinstance(num, int)
        if self.misc.get("no_actions"):
            self.output("No more additional actions allowed")
        else:
            self.actions += num

    ###########################################################################
    def __str__(self) -> str:
        return self.name

    ###########################################################################
    def __repr__(self) -> str:
        return self.name

    ###########################################################################
    def perform_event(self, event: Event) -> bool:
        """Perform an event"""
        assert isinstance(event, Event), f"Event={event} ({type(event)})"
        if not self.buys:
            self.output("Need a buy to perform an event")
            return False
        if self.debt:
            self.output("Must pay off debt first")
            return False
        if self.coins < event.cost:
            self.output(f"Need {event.cost} coins to perform this event")
            return False
        self.buys -= 1
        self.coins -= event.cost
        self.debt += event.debtcost
        self.buys += event.buys
        self.output(f"Using event {event}")
        self.currcards.append(event)
        event.special(game=self.game, player=self)
        self.currcards.pop()
        self.played_events.add(event)
        return True

    ###########################################################################
    def get_cards(self) -> dict[str, int]:
        """Return a list of all the cards owned"""
        cards: defaultdict[str, int] = defaultdict(int)
        for _, stack in self.piles.items():
            for card in stack:
                cards[card.name] += 1
        return dict(cards)

    ###########################################################################
    @classmethod
    def _type_selector(cls, types: Optional[dict[CardType, bool]] = None) -> dict[CardType, bool]:
        if types is None:
            types = {}
        assert set(types.keys()) <= {
            CardType.ACTION,
            CardType.VICTORY,
            CardType.TREASURE,
            CardType.NIGHT,
            CardType.CURSE,
        }
        if not types:
            return {
                CardType.ACTION: True,
                CardType.VICTORY: True,
                CardType.TREASURE: True,
                CardType.NIGHT: True,
                CardType.CURSE: True,
            }
        _types = {
            CardType.ACTION: False,
            CardType.VICTORY: False,
            CardType.TREASURE: False,
            CardType.NIGHT: False,
            CardType.CURSE: False,
        }
        _types.update(types)
        return _types

    ###########################################################################
    def attack_victims(self) -> list[Player]:
        """Return list of other players who don't have defences"""
        victims: list[Player] = []
        for plr in list(self.game.players.values()):
            if plr == self:
                continue
            for crd in plr.piles[Piles.HAND]:
                crd.hook_under_attack(game=self.game, player=plr, attacker=self)
            if plr.has_defense(self):
                continue
            victims.append(plr)
        return victims

    ###########################################################################
    def _cost_string(self, card: Card) -> str:
        """Generate the string showing the cost of the card"""
        assert isinstance(card, (Card, Event, Project))
        cost = [f"{self.card_cost(card)} Coins"]
        if card.debtcost:
            cost.append(f"{card.debtcost} Debt")
        if card.potcost:
            cost.append("Potion")
        if card.overpay:
            cost.append("Overpay")
        cost_str = ", ".join(cost)
        return cost_str.strip()

    ###########################################################################
    def has_state(self, state: str) -> bool:
        return state in [_.name for _ in self.states]

    ###########################################################################
    def has_artifact(self, artifact: str) -> bool:
        return artifact in [_.name for _ in self.artifacts]

    ###########################################################################
    def assign_state(self, state: str) -> None:
        """Assign a state to the player - remove from other players if unique"""
        assert isinstance(state, str)
        state_card = self.game.states[state]

        if state_card.unique_state:
            for player in self.game.player_list():
                for st in player.states[:]:
                    if st.name == state:
                        player.states.remove(st)
                        break
        self.states.append(state_card)

    ###########################################################################
    def assign_artifact(self, artifact: str) -> None:
        assert isinstance(artifact, str)
        artifact_card = self.game.artifacts[artifact]
        # Remove artifact from whoever currently has it
        for pl in self.game.player_list():
            for st in pl.artifacts[:]:
                if st.name == artifact and self != pl:
                    pl.output(f"{self.name} took your {artifact}")
                    pl.artifacts.remove(st)
                    break
        # If we already have it don't get it again
        if artifact_card not in self.artifacts:
            self.artifacts.append(artifact_card)

    ###########################################################################
    def remove_state(self, state: State | str) -> None:
        if isinstance(state, str):
            name = state
        else:
            name = state.name
        self.states.remove([_ for _ in self.states if _.name == name][0])

    ###########################################################################
    def remove_artifact(self, artifact: Artifact | str) -> None:
        if isinstance(artifact, str):
            name = artifact
        else:
            name = artifact.name
        self.artifacts.remove([_ for _ in self.artifacts if _.name == name][0])

    ###########################################################################
    def game_over(self) -> None:
        """Game is over - do anything special required"""
        for card in self.end_of_game_cards + list(self.game.landmarks.values()) + self.projects:
            self.currcards.append(card)
            card.hook_end_of_game(game=self.game, player=self)
            self.currcards.pop()

    ###########################################################################
    def output(self, msg: str, end: str = "") -> None:
        """Output to a players device"""
        raise NotImplementedError

    ###########################################################################
    def user_input(self, options: list[Option], prompt: str) -> Any:
        raise NotImplementedError

    ###########################################################################
    def card_pile_sel(self, num: int = 1, **kwargs: Any) -> list[str] | None:
        raise NotImplementedError

    ###########################################################################
    def debug_all_cards(self):
        for card in self.all_cards():
            card.debug_dump(self)

    ###########################################################################
    def relevant_cards(self) -> list[Card]:
        """Return a list of all cards whose hooks we should look at"""
        return (
            self.piles[Piles.HAND]
            + self.piles[Piles.PLAYED]
            + self.piles[Piles.DURATION]
            + self.piles[Piles.RESERVE]
            + self.game.landmarks
            + self.projects
            + self.game.ways
            + self.played_events
            + self.states
            + self.artifacts
            + self.game.ally
            + self.game.traits
            + self.game.prophecy
        )


# EOF

"""Base type definitions for player mixins"""

from typing import TYPE_CHECKING, Any, Optional, cast

if TYPE_CHECKING:
    from dominion.Game import Game
    from dominion.Player import Player
    from dominion import Limits, Phase, Piles, Token
    from dominion.Artifact import Artifact
    from dominion.Card import Card, CardType
    from dominion.Counter import Counter
    from dominion.PlayArea import PlayArea
    from dominion.Project import Project
    from dominion.State import State
    from dominion.Way import Way
    from dominion.Event import Event


###########################################################################
###########################################################################
class PlayerBase:
    game: Game
    name: str
    quiet: bool
    uuid: str
    phase: Phase
    turn_number: int
    skip_turn: bool

    piles: dict[Piles, PlayArea]
    projects: list[Project]
    states: list[State]
    artifacts: list[Artifact]
    played_events: PlayArea
    played_ways: list[tuple[Way, Card]]
    currcards: list[Any]  # holds cards, events, ways, allies, etc.
    had_cards: list[Card]
    end_of_game_cards: list[Card]
    forbidden_to_buy: list[Card]

    buys: Counter
    actions: Counter
    coins: Counter
    potions: Counter
    villagers: Counter
    debt: Counter
    coffers: Counter
    favors: Counter

    newhandsize: int
    limits: dict[Limits, Any]
    tokens: dict[Token, Optional[str]]
    card_token: bool
    coin_token: bool
    journey_token: bool

    score: dict[str, int]
    stats: dict[str, list[Card]]
    specials: dict[str, Any]
    once: dict[str, bool]
    misc: dict[str, bool]
    messages: list[str]
    test_input: list[str]
    secret_count: int

    @property
    def as_player(self) -> Player:
        """self, typed as the full Player"""
        return cast("Player", self)

    if TYPE_CHECKING:
        # Methods that mixins call on each other. Add them as you go.
        def output(self, msg: str, end: str = "") -> None: ...
        def debug(self, card: Card, msg: str) -> None: ...
        def which_token(self, pilename: str) -> list[Token]: ...
        def relevant_cards(self) -> list[Card]: ...
        def plr_trash_card(
            self,
            num: int = 1,
            anynum: bool = False,
            cardsrc: Piles | PlayArea = Piles.HAND,
            **kwargs: Any,
        ) -> list[Card]: ...
        def add_card(self, card: Card, dest: Piles | PlayArea = Piles.DISCARD) -> Card: ...
        def trash_card(self, card: Card, **kwargs: Any) -> None: ...
        def move_card(self, card: Card, dest: Piles | PlayArea) -> Card: ...
        def get_card_from_pile(self, pile: str, name: str = "") -> Card: ...
        def plr_choose_options(self, prompt: str, *choices: tuple[str, Any]) -> Any: ...
        @classmethod
        def _type_selector(cls, types: Optional[dict[CardType, bool]] = None) -> dict[CardType, bool]: ...
        def discard_card(self, card: Card, source: Optional[Piles] = None, hook: bool = True) -> None: ...
        def _get_buyable(self, cost: int, modifier: str, **kwargs: Any) -> list[Card]: ...
        def _get_buyable_prompt(self, cost: int, modifier: str) -> str: ...
        def buy_card(self, card_name: str) -> None: ...
        def perform_event(self, event: Event) -> bool: ...
        def buy_project(self, project: Project) -> None: ...
        def perform_way(self, way: Way, card: Card) -> None: ...
        def pickup_cards(self, num: int, verbose: bool = True, verb: str = "Picked up") -> list[Card]: ...
        def pickup_card(self, card: Optional[Card] = None, verbose: bool = True, verb: str = "Picked up") -> Card: ...
        def add_actions(self, num: int = 1) -> None: ...
        def hook_spend_value(self, card: Card, actual: bool = False) -> int: ...

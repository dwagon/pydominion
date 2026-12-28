"""Scoring related parts of a player"""

import json

from dominion import Piles
from dominion.PlayArea import PlayArea
from dominion.player_parts import PlayerBase


###########################################################################
class ScoringMixin(PlayerBase):

    #######################################################################
    def add_score(self, reason: str, points: int = 1) -> None:
        """Add score to the player"""
        if reason not in self.score:
            self.score[reason] = 0
        self.score[reason] += points

    ###########################################################################
    def get_score(self, verbose: bool = False) -> int:
        """Return the scores - print them if {verbose} is True"""
        scr = self.get_score_details()
        vp = sum(scr.values())
        if verbose:
            self.game.output(f"{self.name} (Turn {self.turn_number}): {json.dumps(scr, indent=2)}")
        return vp

    ###########################################################################
    def get_score_details(self) -> dict[str, int]:
        """Calculate score of the player from all factors"""
        score: dict[str, int] = {}
        for card in self.all_cards():
            score[card.name] = score.get(card.name, 0) + card.victory + card.special_score(self.game, self.as_player)
        for state in self.states:
            score[state.name] = score.get(state.name, 0) + state.victory
        if self.game.ally:
            score[self.game.ally.name] = self.game.ally.special_score(self.game, self.as_player)
        for project in self.projects:
            score[project.name] = score.get(project.name, 0) + project.special_score(self.game, self.as_player)
        score.update(self.score)
        return score

    ###########################################################################
    def all_cards(self) -> PlayArea:
        """Return all the cards that the player has"""
        x = PlayArea("all")
        x += self.piles[Piles.DISCARD]
        x += self.piles[Piles.HAND]
        x += self.piles[Piles.DECK]
        x += self.piles[Piles.PLAYED]
        x += self.piles[Piles.DURATION]
        x += self.piles[Piles.DEFER]
        x += self.piles[Piles.RESERVE]
        x += self.piles[Piles.EXILE]
        return x

    ###########################################################################
    def count_cards(self) -> int:
        """How many cards does the player have"""
        count: dict[str, int] = {name: len(stack) for name, stack in self.piles.items()}
        total = sum(count.values())
        total += self.secret_count
        return total

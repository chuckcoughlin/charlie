# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""Countin - perform a count down before dancing."""
from .IrishAction import IrishAction
from booster_agent_framework import (
    DefaultStateIconComponent,
    LocaleString
)

NAME    = "countin"
BEAT    = 0.25  # seconds
COMPONENT_NAME = "count_action"
ONE = "one"
TWO = "two"
THREE = "three"


class Countin(IrishAction):
    """Within the IrishAgent, perform a count down before dancing"""

    def __init__(self, agent):
        super().__init__(NAME, agent,agent.robot)
        self.component = DefaultStateIconComponent(
            COMPONENT_NAME,
            LocaleString({"en": "Count", "zh": "Count down"}),
            "res/countdown.png",
            False,
            self.on_component_click
        )

    # Called on component click
    def execute(self):
        self.logger.info(f"Executing action {self.name}")
        #self.wait(BEAT)
        if not self.agent.stop_requested.is_set(): self.utter(ONE)
        #self.wait(BEAT)
        if not self.agent.stop_requested.is_set(): self.utter(TWO)
        #self.wait(BEAT)
        if not self.agent.stop_requested.is_set(): self.utter(THREE)
        #self.wait(BEAT)
        #self.wait(BEAT)
        self.logger.info(f"Completed {self.name}")

    def prepare(self):
        pass
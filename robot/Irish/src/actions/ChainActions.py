# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""Chain: Execute countin, jig and bow in succession."""
from .IrishAction import IrishAction
from booster_agent_framework import (
    DefaultStateIconComponent,
    LocaleString,
)
NAME    = "chain"
COMPONENT_NAME = "chain_action"

class ChainActions(IrishAction):
    """Within the IrishAgent, perform a count. jig, bow sequence"""

    def __init__(self,agent):
        super().__init__(NAME,agent,agent.robot)
        self.component = DefaultStateIconComponent(
            COMPONENT_NAME,
            LocaleString({"en": "Chain", "zh": "Chain"}),
            "res/chainlink.png",
            False,
            self.on_component_click
        )

    # Called on component click
    def execute(self):
        self.logger.info( f"Executing action {self.name}")
        if not self.agent.stop_requested.is_set(): self.agent.stand_action.execute()
        if not self.agent.stop_requested.is_set(): self.agent.count_action.execute()
        if not self.agent.stop_requested.is_set(): self.agent.jig_action.execute()
        if not self.agent.stop_requested.is_set(): self.agent.bow_action.execute()
        if not self.agent.stop_requested.is_set(): self.agent.wave_action.execute()
        self.logger.info( f"Completed action {self.name}")

    def prepare(self):
        pass
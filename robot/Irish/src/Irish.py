# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Irish Agent - includes 6 custom actions."""

from booster_agent_framework import (
    AgentBase,
    AgentFeatures,
    ComponentStatePageProxy
)
from boosteros.robots.booster import BoosterRobot

from .actions.Bow import Bow
from .actions.ChainActions import ChainActions
from .actions.Countin import Countin
from .actions.DanceJig import DanceJig
from .actions.Flex import Flex
from .actions.Stand import Stand
from .actions.Trial import Trial
from .actions.Wave import Wave

IRISH_PAGE_ID: str = "IrishAgentMode"

class IrishAgent(AgentBase):
    """Irish Agent - includes Countin, DanceJig, Bow and Chain actions."""

    def __init__(self):
        super().__init__(AgentFeatures(enable_auto_getup=True))
        robot = BoosterRobot()
        self.bow_action   = Bow(self,robot)
        self.chain_action = ChainActions(self,robot)
        self.count_action = Countin(self,robot)
        self.flex_action = Flex(self,robot)
        self.jig_action   = DanceJig(self,robot)
        self.stand_action = Stand(self,robot)
        self.trial_action   = Trial(self,robot)
        self.wave_action  = Wave(self,robot)
        self.page_id = IRISH_PAGE_ID
        self.setup_components(robot)

    def on_agent_activated(self):
        self.logger.info("IrishAgent: activated")

    def on_agent_close(self):
        self.logger.info("IrishAgent is closing")

    # Configure conponents to show on the Android app
    def setup_components(self,robot):
        self.page_proxy = ComponentStatePageProxy(self)
        self.page_proxy.register_page(
            self.page_id, lambda *_: robot.get_mode() == "walk"
        )

        # ---------------------------------------------------------------------
        # Register the action buttons
        # ---------------------------------------------------------------------

        self.page_proxy.register_component(self.page_id, self.bow_action.component)
        self.page_proxy.register_component(self.page_id, self.chain_action.component)
        self.page_proxy.register_component(self.page_id, self.count_action.component)
        self.page_proxy.register_component(self.page_id, self.flex_action.component)
        self.page_proxy.register_component(self.page_id, self.trial_action.component)
        self.page_proxy.register_component(self.page_id, self.jig_action.component)
        self.page_proxy.register_component(self.page_id, self.stand_action.component)
        self.page_proxy.register_component(self.page_id, self.wave_action.component)



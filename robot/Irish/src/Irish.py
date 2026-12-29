# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Irish Agent - includes a collection of custom actions for purposes of dancing a jig."""

import threading
import time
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
from .utils.initializeJoints import initializeJoints

IRISH_PAGE_ID: str = "IrishAgentMode"                                                                                                                                                                                                   
# BoosterRobot() discovers the loco service at construction time and gives up
# after ~5s. Right after an agent (re)start that service can still be coming
# up, which aborts construction with LocoClientInitError, so retry.                                                                                                             
ROBOT_INIT_ATTEMPTS = 5                                                                                                                                                                                                                                                                                                                                                 
ROBOT_INIT_RETRY_DELAY = 2.0

class IrishAgent(AgentBase):                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                
    """Irish Agent - includes Stand, Countin, DanceJig, Bow and Chain actions."""

    def __init__(self):                                                                                                                                                                                                               
        super().__init__(AgentFeatures(enable_auto_getup=True))
        self.robot = self.create_robot()
        self.execution_lock = threading.Lock()
        self.stop_requested = threading.Event()
        self.bow_action   = Bow(self)
        self.chain_action = ChainActions(self)
        self.count_action = Countin(self)
        self.flex_action  = Flex(self)
        self.jig_action   = DanceJig(self)
        self.stand_action = Stand(self)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         
        self.trial_action   = Trial(self)
        self.wave_action  = Wave(self)
        self.page_id = IRISH_PAGE_ID 
        self.upper_body_enabled = False

    def create_robot(self):
        """Create the robot client, retrying while loco_server finishes starting."""
        last_error = None
        for attempt in range(1, ROBOT_INIT_ATTEMPTS + 1):
            try:
                return BoosterRobot()
            except Exception as e:
                last_error = e
                self.logger.warn(
                    f"BoosterRobot attempting initialization ... "
                    + f"({attempt}/{ROBOT_INIT_ATTEMPTS}): "
                    + f"{e.__class__.__name__}: {e}"
                )
                if attempt < ROBOT_INIT_ATTEMPTS:
                    time.sleep(ROBOT_INIT_RETRY_DELAY)
        if last_error is not None: raise last_error

    def checkFullBodyControl(self):
        if self.robot is not None:
            if self.robot.get_mode() != "walk":
                self.robot.set_mode("walk")
        
    def checkUpperBodyControl(self):
        if self.robot is not None:
            if self.robot.get_mode() != "walk":
                self.robot.set_mode("walk")

            if not self.upper_body_enabled:
                self.upper_body_enabled = True
                self.robot.upper_body_control(self.upper_body_enabled)
                time.sleep(5)
                initializeJoints(self.robot)
                self.logger.info(f"Upper body control is enabled ....")

    def on_agent_activated(self):
        self.logger.info("IrishAgent: activated")
        self.stop_requested.clear()

    def on_agent_close(self):
        self.logger.info("IrishAgent is closing")

    # Configure conponents to show on the Android app
    def setup_components(self):
        self.page_proxy = ComponentStatePageProxy(self)
        self.page_proxy.register_page(
            self.page_id, lambda *_: self.robot is not None and self.robot.get_mode() == "walk"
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



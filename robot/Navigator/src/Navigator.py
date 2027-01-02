# coding: utf-8
"""Example Agent - Python version demonstrating booster_agent_framework usage."""

import threading
import time
from typing import cast

from booster_agent_framework import (
    AgentBase,
    AgentFeatures,
    Component,
    ComponentStatePageProxy,
    DefaultStateIconComponent,
    LocaleString,
)
from boosteros.robots.booster import BoosterRobot
from .utils.initializeJoints import initializeJoints

NAVIGATOR_PAGE_ID: str = "NavigatorAgentMode"
# BoosterRobot() discovers the loco service at construction time and gives up
# after ~5s. Right after an agent (re)start that service can still be coming
# up, which aborts construction with LocoClientInitError, so retry.
ROBOT_INIT_ATTEMPTS = 5
ROBOT_INIT_RETRY_DELAY = 2.0



class NavigatorAgent(AgentBase):
    """Navigator Agent demonstrates enhanced speech, obstacle detection."""

    def __init__(self):
        super().__init__(AgentFeatures(enable_auto_getup=True))
        self.robot = self.create_robot()
        self.execution_lock = threading.Lock()
        self.stop_requested = threading.Event()
        self.page_id = NAVIGATOR_PAGE_ID
        self.setup_components()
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

    def on_agent_activated(self):
        """Called when the Agent is activated."""

        self.logger.info("NavigatorAgent is activated")

    def on_agent_close(self):
        """Called when the Agent is closing."""

        self.logger.info("NavigatorAgent is closing")

    # Configure conponents to show on the Android app
    def setup_components(self):
        self.page_proxy = ComponentStatePageProxy(self)
        self.page_proxy.register_page(
            self.page_id, lambda *_: self.robot is not None and self.robot.get_mode() == "walk"
        )

        # ---------------------------------------------------------------------
        # Register the action buttons
        # ---------------------------------------------------------------------

        # self.page_proxy.register_component(self.page_id, self.bow_action.component)


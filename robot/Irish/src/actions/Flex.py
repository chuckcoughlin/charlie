# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""Flex - flex bicep from trajectory recorded from Easy Teach.
          this is a very simple movement for debugging. """
from .IrishPlaybackAction import IrishPlaybackAction
from booster_agent_framework import (
    DefaultStateIconComponent,
    LocaleString
)

NAME    = "flex"
COMPONENT_NAME = "flex_action"
TRAJECTORY_FILE = "flex.json"

class Flex(IrishPlaybackAction):
    """Within the Irish agent, flex the left bicep"""

    def __init__(self,agent):
        super().__init__(NAME, agent)
        self.trajectory_file = TRAJECTORY_FILE
        self.display_joint = "Left_Elbow_Yaw"
        self.component = DefaultStateIconComponent(
            COMPONENT_NAME,
            LocaleString({"en": "Flex", "zh": "Flex bicep"}),
            "res/flexbiceps.png",
            False,
            self.on_component_click
        )

    # Called on component click
    def execute(self):
        self.logger.info(f"Executing action {self.name}")
        super().execute()
        self.logger.info(f"{self.name} action completed")

    def prepare(self):
        super().prepare()

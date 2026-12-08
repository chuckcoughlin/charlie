# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""Stand - stand at attention using recorded trajectory from Easy Teach."""
from .IrishPlaybackAction import IrishPlaybackAction
from booster_agent_framework import (
    DefaultStateIconComponent,
    LocaleString
)

NAME    = "stand"
COMPONENT_NAME = "stand_action"
TRAJECTORY_FILE = "stand.json"

class Stand(IrishPlaybackAction):
    """Within the Irish agent, stand at attention"""

    def __init__(self, agent):
        super().__init__(NAME, agent)
        self.trajectory_file = TRAJECTORY_FILE
        self.component = DefaultStateIconComponent(
            COMPONENT_NAME,
            LocaleString({"en": "Stand", "zh": "Stand Attention"}),
            "res/stand.png",
            False,
            self.on_component_click
        )

   
    # Called on component click
    def execute(self):
        self.logger.info(f"Executing action {self.name}")
        super.execute()
        self.logger.info(f"{self.name} action completed")

    def prepare(self):
        super().prepare()
# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""DanceJig - dance a jig.

The jig is a *whole-body-control* resource (a `.wbc` bundle exported from
Action Workshop), not an Easy Teach JSON trajectory.  A `.wbc` file is a zip
archive holding a trained motion policy so the dance can move the whole body,
legs included, instead of only the upper body.  It is played with
`BoosterRobot.execute_whole_body_control()`, which needs a real filesystem
path (not the text-file storage API), so the resource is resolved against the
agent's storage root.
"""
import time
from pathlib import Path
from .IrishAction import IrishAction
from booster_agent_framework import (
    DefaultStateIconComponent,
    LocaleString
)

NAME    = "jig"
COMPONENT_NAME = "jig_action"
MOTION_FILE = "GabiFastner.wbc"      # Relative to the agent storage root

# The bundled motion is ~60 secs of playback; allow generous headroom for a
# slow start before giving up on the task.
DEFAULT_MOTION_TIMEOUT = 180.0

# How often to re-check the motion task, so a stop request is honored promptly.
POLL_INTERVAL = 0.25


class DanceJig(IrishAction):
    """Within the IrishAgent, dance a jig"""

    def __init__(self,agent):
        super().__init__(NAME,agent,agent.robot)
        self.motion_path: Path|None = None
        self.component = DefaultStateIconComponent(
            COMPONENT_NAME,
            LocaleString({"en": "Jig", "zh": "Irish jig"}),
            "res/irishjig.png",
            False,
            self.on_component_click
        )

    # Called on component click
    def execute(self):
        self.logger.info( f"Executing action {self.name} ({MOTION_FILE})")
        self.agent.checkFullBodyControl()
        self.release_upper_body_control()
        self.prepare()
        self.play_motion()
        self.logger.info(f"{self.name} action completed")

    def release_upper_body_control(self):
        """The jig drives the legs as well as the arms, so an upper-body-only
           session left enabled by an earlier action (the Chain runs the jig
           after Countin) would conflict with whole-body control."""
        if not getattr(self.agent, "upper_body_enabled", False):
            return

        try:
            self.robot.upper_body_control(False)
            self.agent.upper_body_enabled = False
            self.logger.info(f"{self.name} released upper body control")
            time.sleep(1.0)
        except Exception as e:
            self.logger.warn(
                      f"{self.name} could not release upper body control "
                    + f"{e.__class__.__name__}: {e}"
                )

    def prepare(self):
        """Resolve the motion resource. Whole-body control needs a real path,
           so anchor the relative name at the agent storage root."""
        if self.motion_path is not None:
            return

        try:
            root = self.agent.storage_manager.node_config_path
        except Exception as e:
            self.logger.warn(f"Storage root unavailable for {self.name}: {e}")
            root = None

        path = Path("data") / MOTION_FILE if root is None else Path(root) / "data" / MOTION_FILE
        if path.exists():
            self.motion_path = path
            self.logger.info(f"{self.name} motion resource: {self.motion_path}")
        else:
            self.logger.error(
                      f"{self.name} motion resource not found: {path}. "
                    + "Make sure the .wbc file is deployed with the agent data"
                )

    def sdk_version(self) -> str:
        """Report the boosteros build that is actually running, for triage."""
        try:
            from importlib.metadata import version
            return version("boosteros")
        except Exception:
            return "unknown"

    def play_motion(self):
        """Hand the `.wbc` bundle to the robot and block until it finishes."""
        if self.motion_path is None:
            self.logger.error(f"No motion resource available for {self.name} action")
            return

        if not hasattr(self.robot, "execute_whole_body_control"):
            self.logger.error(
                      "execute_whole_body_control is unavailable, so the jig "
                    + f"cannot be played. Installed boosteros {self.sdk_version()}; "
                    + "whole-body control needs boosteros >= 1.2.4"
                )
            return

        try:
            self.logger.info(f"Starting {self.name} motion {self.motion_path.name}")
            handle = self.robot.execute_whole_body_control(str(self.motion_path))
        except Exception as e:
            self.logger.error(
                      f"Failed to start {self.name} motion "
                    + f"{e.__class__.__name__}: {e}"
                )
            return

        self.wait_for_motion(handle)
        self.logger.info(f"{self.name} motion ended with status {handle.status}")

    def wait_for_motion(self, handle, timeout: float|None = None):
        """Poll the motion task so a stop request cancels it instead of
           blocking until the whole dance finishes."""
        timeout = DEFAULT_MOTION_TIMEOUT if timeout is None else timeout
        deadline = time.monotonic() + timeout

        while not handle.done():
            if self.agent.stop_requested.is_set():
                self.logger.info(f"{self.name} stop requested, cancelling motion")
                handle.cancel()
                return

            if time.monotonic() >= deadline:
                self.logger.warn(f"{self.name} motion timed out after {timeout:.0f} secs")
                handle.cancel()
                return

            handle.wait(timeout=POLL_INTERVAL)

        if handle.error is not None:
            self.logger.error(f"{self.name} motion failed: {handle.error}")

    def stop(self):
        """Allow the agent to abort a motion that is already running."""
        self.agent.stop_requested.set()
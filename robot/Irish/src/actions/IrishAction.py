# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Base class for all actions of the Irish agent"""
import threading
import traceback
from abc import ABC, abstractmethod
from pathlib import Path
from typing import cast
from booster_agent_framework import (
    Component,
    DefaultStateIconComponent,
    LocaleString
)
from gtts import gTTS

SPEECH_VOLUME = 0.1


class IrishAction(ABC):
    """Abstract base class for actions with the Irish agent"""
    def __init__(self, name, agent):
        self.name = name
        self.agent = agent
        self.logger = agent.logger
        self.robot = agent.robot
        self.worker: threading.Thread | None = None
        self.stop_requested = threading.Event()

    @abstractmethod
    def execute(self):
        # Must be implemented in every subclass
        pass
    
    # Run the click action in a background thread.
    def on_component_click(self, component: Component) -> LocaleString | None:
        """Handle click event by starting or stopping the associated action."""
        error_string = traceback.format_exc()
        self.logger.info("TRACEBACK:"+error_string)

        # Read the icon state to decide whether to start or stop the action.
        state_icon = cast(DefaultStateIconComponent, component)

        self.logger.info(
            f"Component clicked: {component.id}, "
            + f"action: {self.name}, running state = {state_icon.state}"
        )

        if state_icon.state:
            # Already running — stop it
            if self.worker is not None and self.worker.is_alive():
                self.stop_requested.set()
                self.worker.join(timeout=2.0)
                self.worker = None
                self.stop_requested.clear()
        else:
            # Not running — start it on a background thread
            state_icon.state = True
            self.agent.component_manager.update_component(state_icon)
            
            # Run in a worker thread   
            def _run():
                try:
                    self.stop_requested.clear()
                    self.execute()
                except Exception as e:
                    self.logger.warn(f"Exception executing {self.name}: "
                        + f"{e.__class__.__name__}: {e}")
                    error_string = traceback.format_exc()
                    self.logger.error(error_string)
                finally:
                    state_icon.state = False
                    self.agent.component_manager.update_component(state_icon)
                    self.worker = None
                    self.stop_requested.clear()

            self.worker = threading.Thread(target=_run, daemon=True)
            self.logger.warn("STARTING WORKER")
            self.worker.start()
            return None

        # Reset UI state when action finishes
        state_icon.state = False
        self.agent.component_manager.update_component(state_icon)
        return None


    # Speak the supplied text. Files are written to "cache/audio"
    def utter(self,text,file_string):
        smgr = self.agent.storage_manager
        root = smgr.node_config_path
        self.logger.info(f"Root directory = {root}")
        self.logger.info( f"Utter {text}")
        # Storage paths are relative to the agent storage root; the audio
        # player, however, needs a path that exists in this process' filesystem.
        path = Path("cache/audio").joinpath(file_string)
        fullPath = Path(root).joinpath(path)
        if not smgr.file_exists(path):
            #self.logger.info( f"Utter : generationg ...")
            tts = gTTS(text=text,lang="en",slow=False)
            #self.logger.info( f"Utter : saving to mp3 ...")
            fullPath.parent.mkdir(parents=True,exist_ok=True)
            tts.save(str(fullPath))
        if smgr.file_exists(path): 
            try: 
                self.logger.info( f"Utter : playing {fullPath}")
                self.robot.play_sound(str(fullPath)).wait()
                self.robot.play_sound(str(fullPath),volume=SPEECH_VOLUME).wait()
                speech = Speech(robot)
                for voice in speech.list_voices():
                    self.logger.info( f"Available Voice {voice['id']}, {voice['name']} {voice['gender']}")
            except Exception as e:
                self.logger.warn(
                          f"Exception playing: {text} "
                        + f"{e.__class__.__name__}: {e}"
                    )
        else:
           self.logger.info( f"Failed to generate file for: {text}") 
           

    def wait(self, duration):
        """Sleep for the given duration, but return early if the action is stopped."""
        self.logger.info(f"WAIT: {duration} secs")
        # Poll the stop event in small increments so we can abort quickly
        if self.stop_requested.wait(timeout=duration):
            self.logger.info(f"Wait interrupted by stop request")

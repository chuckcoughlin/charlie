# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Base class for all actions of the Irish agent"""
import threading
import traceback
from abc import ABC, abstractmethod
from pathlib import Path
from typing import cast
from boosteros.brain import Speech
from booster_agent_framework import (
    Component,
    DefaultStateIconComponent,
    LocaleString
)

# The voice for play_sound is incorporated when the text is synthesized, 
# via Speech.synthesize(voice=...). 
# Valid ids are the ones returned by Speech.list_voices()
# SPEECH_VOICE = "warm_ahu"  # Apparently not availble on our hardware
SPEECH_VOICE = "ruya_yichen"
SPEECH_SPEED = 1.2
SPEECH_VOLUME = 0.1
SPEECH_MAX_CHARS = 300 # Speech.synthesize() rejects text longer than this (SDK limit).


class IrishAction(ABC):
    """Abstract base class for actions within the Irish agent.
       Actions run on a worker thread; the execution lock guarantees that only
       one action drives the robot at a time. """
    def __init__(self, name, agent,robot):
        self.name = name
        self.agent = agent
        self.logger = agent.logger
        self.robot = robot
        self.worker: threading.Thread | None = None
        self.speech: Speech | None = None

    def get_speech(self) -> Speech:
        """Lazily create and cache the TTS client."""
        if self.speech is None:
            self.speech = Speech(self.robot)
        return self.speech

    # Must be implemented in every subclass
    @abstractmethod
    def execute(self):
        pass
    
    @abstractmethod
    def prepare(self):
        pass
    
    # Handle the click without blocking: the framework runs every user callback
    # on a single serial thread and warns when one exceeds 2 s. Driving the robot
    # and waiting on Speech.synthesize().result() both take longer than that, so
    # all of it is handed to a worker thread.
    def on_component_click(self, component: Component) -> LocaleString | None:
        """Handle click event by starting or stopping the associated action."""
        #error_string = traceback.format_exc()
        #self.logger.info("TRACEBACK:"+error_string)

        # Read the icon state to decide whether to start or stop the action.
        state_icon = cast(DefaultStateIconComponent, component)

        self.logger.info(
            f"Component clicked: {component.id}, "
            + f"action: {self.name}, running state = {state_icon.state}"
        )

        if not state_icon.state:
            # Not running — start it on a worker thread
            state_icon.state = True
            self.agent.component_manager.update_component(state_icon)
            self.logger.info(f"Starting {self.name} ...")
            self.worker = threading.Thread(target=self.run, args=(state_icon,),
                                           daemon=True)
            self.worker.start()
        else:
            # Already running — ask it to stop and reflect that in the UI. The worker
            # clears the state again when execute() actually returns.
            self.logger.info(f"Stop requested for {self.name}")
            self.agent.stop_requested.set()
        return None

    def run(self, state_icon: DefaultStateIconComponent) -> None:
        """Body of the worker thread: own the lock, run the action, reset the UI."""
        locked = False
        try:
            locked = self.agent.execution_lock.acquire(blocking=False)
            if not locked:
                self.logger.info(f"No lock - {self.name} skipped, another action runs")
                return
            self.agent.stop_requested.clear()
            self.execute()
        except Exception as e:
            self.logger.warn(f"Exception executing {self.name}: "
                    + f"{e.__class__.__name__}: {e}")
            self.logger.error(traceback.format_exc())
        finally:
            if locked:
                self.agent.execution_lock.release()
            self.agent.stop_requested.clear()
            state_icon.state = False
            self.agent.component_manager.update_component(state_icon)
            self.worker = None


    # Speak the supplied text. Speech attributes may be customized each call.
    def utter(self, text, voice=None, speed=None, volume=None):
        """Speak `text` using the configured TTS voice.

        Speech.synthesize() needs api level 10800 (BoosterOS 1.8.0). That is the
        minimum declared in agent.toml, so no firmware check is needed here.
        """
        voice = voice or SPEECH_VOICE
        speed = speed or SPEECH_SPEED
        volume= volume or SPEECH_VOLUME
        if len(text) > SPEECH_MAX_CHARS:
            self.logger.warn(
                f"Utter : truncating {len(text)} chars to {SPEECH_MAX_CHARS}"
            )
            text = text[:SPEECH_MAX_CHARS]
        self.logger.info(f"Utter {text} (voice={voice}, speed={speed})")

        try:
            audio = self.get_speech().synthesize(
                text, voice=voice, speed=speed
            ).result()
            self.logger.info(f"Utter {text}  ... created audio")
            if self.agent.stop_requested.is_set():
                self.logger.info("Utter : stop requested, skipping playback")
                return

            self.robot.play_sound(audio, volume=volume).wait()
            self.logger.info(f"Utter {text}  speech completed")
        except Exception as e:
            self.logger.warn(
                      f"Exception playing: {text} "
                    + f"{e.__class__.__name__}: {e}"
                )
    # Not prewently called
    def log_available_voices(self):
        """Log the TTS voice ids usable with Speech.synthesize()."""
        try:
            for voice in self.get_speech().list_voices():
                self.logger.info(
                          f"Voice {voice['id']} {voice.get('name')} "
                        + f"{voice.get('gender')} {voice.get('capabilities')}"
                    )
        except Exception as e:
            self.logger.warn(
                      f"Exception listing voices "
                    + f"{e.__class__.__name__}: {e}"
                )
           

    def wait(self, duration):
        """Sleep for the given duration, but return early if the action is stopped.
           Check every 0.1 second.
        """
        self.logger.info(f"WAIT: {duration} secs")

        if self.agent.stop_requested.wait(timeout=duration):
            self.logger.info("Wait interrupted by stop request")

# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Base class for all actions of the Irish agent"""
import traceback
from abc import ABC, abstractmethod
from pathlib import Path
from typing import cast
from boosteros.brain import Speech
from booster_agent_framework import (
    Component,
    DefaultStateIconComponent,
    LocaleString,
    get_sys_api_level
)

SPEECH_VOLUME = 0.1
# play_sound() has no voice parameter - it only plays audio. The voice is
# selected when the text is synthesized, via Speech.synthesize(voice=...);
# valid ids come from Speech.list_voices().
SPEECH_VOICE = "ruya_yichen"
SPEECH_SPEED = 1.0
AUDIO_CACHE = Path("cache/audio")
SPEECH_MAX_CHARS = 300


class IrishActionForeground(ABC):
    """Abstract base class for actions with the Irish agent"""
    def __init__(self, name, agent,robot):
        self.name = name
        self.agent = agent
        self.logger = agent.logger
        self.robot = robot

    @abstractmethod
    def execute(self):
        # Must be implemented in every subclass
        pass
    
    # Run the click action in the foreground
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

        if not state_icon.state:
            # Not running — start it on a background thread
            state_icon.state = True
            self.agent.component_manager.update_component(state_icon)
            
            
            try:
                self.execute()
            except Exception as e:
                self.logger.warn(f"Exception executing {self.name}: "
                        + f"{e.__class__.__name__}: {e}")
                error_string = traceback.format_exc()
                self.logger.error(error_string)
            finally:
                state_icon.state = False
                self.agent.component_manager.update_component(state_icon)

            return None

        # Reset UI state when action finishes
        state_icon.state = False
        self.agent.component_manager.update_component(state_icon)
        return None


    # Speak the supplied text. Audio is cached under "cache/audio".
    def utter(self, text, file_string=None, voice=None, speed=None):
        """Speak `text` using the selected TTS voice.

        The voice is chosen at synthesis time (Speech.synthesize(voice=...));
        play_sound() itself only plays audio and has no voice parameter.
        """
        voice = voice or SPEECH_VOICE
        speed = speed or SPEECH_SPEED
        if len(text) > SPEECH_MAX_CHARS:
            self.logger.warn(
                f"Utter : truncating {len(text)} chars to {SPEECH_MAX_CHARS}"
            )
            text = text[:SPEECH_MAX_CHARS]
        self.logger.info(f"Utter {text} (voice={voice}, speed={speed})")

        smgr = self.agent.storage_manager
        root = Path(smgr.node_config_path)
        # Storage paths are relative to the agent storage root; the audio
        # player, however, needs a path that exists in this process' filesystem.
        path = AUDIO_CACHE.joinpath(f"{voice}_{Path(file_string).stem if file_string else 'speech'}_{speed:g}.wav")
        fullPath = root.joinpath(path)
        try:
            if smgr.file_exists(path):
                self.logger.info(f"Utter : playing cached {fullPath}")
                self.robot.play_sound(str(fullPath), volume=SPEECH_VOLUME).wait()
                return

            if get_sys_api_level() >= 10800:
                speech = Speech(self.robot)
                audio = speech.synthesize(text, voice=voice, speed=speed).result()
                try:
                    fullPath.parent.mkdir(parents=True, exist_ok=True)
                    audio.save(str(fullPath))
                    self.logger.info(f"Utter : cached {fullPath}")
                except Exception as e:
                    self.logger.info(
                        f"Utter : could not cache {fullPath} "
                        + f"{e.__class__.__name__}: {e}"
                    )
                self.logger.info("Utter : playing synthesized audio")
                self.robot.play_sound(audio, volume=SPEECH_VOLUME).wait()
            else:
                self.logger.warn(
                          f"Utter : Speech.synthesize needs api level 10800"
                        + f", running {get_sys_api_level()} - no voice selection"
                    )
        except Exception as e:
            self.logger.warn(
                      f"Exception playing: {text} "
                    + f"{e.__class__.__name__}: {e}"
                )

    def log_available_voices(self):
        """Log the TTS voice ids usable with Speech.synthesize()."""
        try:
            speech = Speech(self.robot)
            for voice in speech.list_voices():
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
        """Sleep for the given duration, but return early if the action is stopped."""
        self.logger.info(f"WAIT: {duration} secs")

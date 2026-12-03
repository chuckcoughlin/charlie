# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
"""Base class for all actions of the Irish agent"""
import hashlib
import threading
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

SPEECH_VOLUME = 1.0
# play_sound() has no voice parameter - it only plays audio. The voice is
# selected when the text is synthesized, via Speech.synthesize(voice=...).
# Valid ids are the ones returned by Speech.list_voices() with "synthesize"
# in voice["capabilities"]; call log_available_voices() to list them.
SPEECH_VOICE = "warm_ahu"
#SPEECH_VOICE = "ruya_yichen"
SPEECH_SPEED = 1.0
AUDIO_CACHE = Path("cache/audio")
# Speech.synthesize() rejects text longer than this (SDK limit).
SPEECH_MAX_CHARS = 300


class IrishAction(ABC):
    """Abstract base class for actions with the Irish agent"""
    def __init__(self, name, agent):
        self.name = name
        self.agent = agent
        self.logger = agent.logger
        self.robot = agent.robot
        self.worker: threading.Thread | None = None
        self.stop_requested = threading.Event()
        # Speech() initializes a service client; build it once and reuse it.
        self.speech: Speech | None = None

    def _get_speech(self) -> Speech:
        """Lazily create and cache the TTS client."""
        if self.speech is None:
            self.speech = Speech(self.robot)
        return self.speech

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


    # Speak the supplied text. Audio is cached under "cache/audio".
    def utter(self, text, file_string=None, voice=None, speed=None):
        """Speak `text` using the selected TTS voice.

        The voice is chosen at synthesis time (Speech.synthesize(voice=...));
        play_sound() itself only plays audio and has no voice parameter.
        Audio is cached per (voice, speed) so repeats are instant and changing
        the voice never replays audio generated with an older voice.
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
        path = AUDIO_CACHE.joinpath(self._utter_cache_name(text, file_string, voice, speed))
        fullPath = root.joinpath(path)
        try:
            if smgr.file_exists(path):
                self.logger.info(f"Utter : playing cached {fullPath}")
                self.robot.play_sound(str(fullPath), volume=SPEECH_VOLUME).wait()
                return

            if get_sys_api_level() >= 10800:
                audio = self._get_speech().synthesize(
                    text, voice=voice, speed=speed
                ).result()
                if self.stop_requested.is_set():
                    self.logger.info("Utter : stop requested, skipping playback")
                    return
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

    @staticmethod
    def _utter_cache_name(text, file_string, voice, speed):
        """Cache file name keyed by voice and speed so voices don't collide."""
        stem = Path(file_string).stem if file_string else hashlib.sha1(text.encode()).hexdigest()[:12]
        return f"{voice}_{stem}_{speed:g}.wav"

    def log_available_voices(self):
        """Log the TTS voice ids usable with Speech.synthesize()."""
        try:
            for voice in self._get_speech().list_voices():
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
        # Poll the stop event in small increments so we can abort quickly
        if self.stop_requested.wait(timeout=duration):
            self.logger.info(f"Wait interrupted by stop request")

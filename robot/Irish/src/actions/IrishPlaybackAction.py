# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.

"""Reconstruct upper body motions recorded by Easy Teach"""
from .IrishAction import IrishAction
from ..utils.initializeJoints import initializeJoints
from ..utils.jsonToTrajectory import jsonToTrajectory
from ..utils.playTrajectory import playTrajectory
from ..utils.playTrajectory import to_radian
from abc import abstractmethod
from pathlib import Path
import traceback
from boosteros.types import TrajectoryData

class IrishPlaybackAction(IrishAction):
    """Abstract class for actions with the Irish agent that play back recorded movements"""
    def __init__(self, name, agent):
        super().__init__(name,agent)
        self.trajectory_file: str:None = None
        self.trajectory : TrajectoryData|None = None
        self.display_joint = "None"    # For debugging

    #abstractmethod
    def execute(self):
        # Must be implemented in every subclass
        # Call super() to initialize
        self.agent.checkUpperBodyControl()
        self.prepare()
        self.playback_trajectory()
        
    def prepare(self):
        if self.trajectory is None:
            self.load_trajectory(self.trajectory_file)
        
    def load_trajectory(self,file_string):
        """Load an Easy Teach trajectory from the supplied path."""
        path = Path("data/"+file_string)
        try:
            self.logger.info(f"Root directory = {self.agent.storage_manager.node_config_path}") 
            content = self.agent.storage_manager.read_text_file(path)
            self.logger.info(f"Loading {self.name} trajectory from {path}")
            #self.logger.info(f"Content= {''.join(content.split())}")

            self.trajectory = jsonToTrajectory(self.robot,content,self.logger)
            self.logger.info(f"Display joint is {self.display_joint}")
            for point in self.trajectory.points:
                #self.logger.info(f"Trajectory point at {point.time_from_start}")
                for joint in point.joints:
                    if self.display_joint in joint.name:
                        self.logger.info(f"  {joint.name} at {joint.position:.2f}, {to_radian(joint.position):.2f} ")

            self.logger.info(f"Loaded {self.name} trajectory: {type(self.trajectory)}, {len(self.trajectory.points)} frames")

        except Exception as e:
            self.logger.error(f"Failed to load {self.name} trajectory: {e}. Make sure trajectory data in storage")
            error_string = traceback.format_exc()
            self.logger.error(error_string)
            self.trajectory = None
    

    def playback_trajectory(self):
        if self.trajectory is None:
            self.logger.error(f"No trajectory data available for {self.name} action")
            return

        try:
            # Pass the stop event so a UI "stop" click aborts mid-motion
            # instead of waiting for the whole trajectory to finish.
            playTrajectory(self.robot,self.trajectory,self.logger,
                           stop_event=self.stop_requested)
            self.logger.info(f"{self.name} trajectory completed")
        except Exception as e:
            self.logger.error(f"Failed to play {self.name} trajectory: {e}. ")
            error_string = traceback.format_exc()
            self.logger.error(error_string)
   
# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
#  -- AI generated

"""
Call this before explicitly controlloing joints.
Currrently we deal with only the upper joints.
"walk" mode is assumed
"""

import time
from boosteros.robots.booster import BoosterRobot
from boosteros.types import JointCommand

from .jointParameters import kd_upper, kp_upper, joint_minima, joint_maxima

def initializeJoints(robot:BoosterRobot):

    joint_names = [joint.name for joint in robot.list_joints()]
    upper_names = joint_names[:10]
    if len(upper_names) != len(kp_upper):
        raise RuntimeError(f"Unsupported joint count: {len(joint_names)}")

    states = robot.get_joint_states()
    state_map = {state.name: state.position for state in states.joints}

    commands = []
    for i, name in enumerate(upper_names):
        position = state_map.get(name)
        if position is None:
            raise RuntimeError(f"Joint state is not ready: {name}")
        elif position>joint_maxima[i]:
            position = joint_maxima[i]
        elif position<joint_minima[i]:
            position = joint_minima[i]

        commands.append(
                JointCommand(
                    name=name,
                    position=position,
                    kp=kp_upper[i],
                    kd=kd_upper[i]
                )
        )

    robot.set_joints(commands)
    time.sleep(2.0)
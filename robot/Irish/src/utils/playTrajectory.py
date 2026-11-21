# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
#  -- AI generated

"""
Utility to convert Easy Teach JSON trajectory files into Booster SDK TrajectoryData objects.

Easy Teach JSON format:
    Array of frames, each with:
    - "a": array of joint position values (integers, in millidegrees)
    - "ts": timestamp in milliseconds

Output: List of TrajectoryData objects suitable for robot.execute_trajectory()
"""
import math
import time
from boosteros.robots.booster import BoosterRobot
from boosteros.types import JointCommand,TrajectoryData
from boosteros.types import time as nanoTime

# Conversion factor: Easy Teach stores joint positions in degrees x 10
# Booster SDK expects positions in radians
def to_radian( degree: float|None) :
    rad = 0.0
    if degree is not None:
        rad = degree * math.pi / 1800.0
    return rad

# JSON is the result of an EasyTeach session
def playTrajectory(robot:BoosterRobot,trajectory:TrajectoryData,logger):
    """
    Iterate through trajectopry frames, moving robot extremeties accordingly

    Args:
        trajectory: TrajectoryData

    Raises:
        ValueError: If the JSON string is malformed or has inconsistent frame lengths.
    """
    joint_names = [joint.name for joint in robot.list_joints()]
    upper_names = joint_names[:10]

    current_state = robot.get_joint_states()
    state_map = {js.name: js.position for js in current_state.joints}
    upper_body_enabled = False 
    # TODO: Replace these example gains with firmware-provided recommended
    # Booster K1/T1 gain tables once the lower-level control team publishes
    # validated per-joint kp/kd values.
    kp_upper = [40.0, 40.0, 20.0, 30.0, 10.0, 10.0, 20.0, 30.0, 10.0, 10.0]
    kd_upper = [2.0, 2.0, 1.5, 2.0, 0.5, 0.5, 1.5, 2.0, 0.5, 0.5]

    logger.info(f"Playing trajectory ....")
    try:
        # point is a JointTrajectoryPoint
        # ts is time-from-start in milliseconds
        upper_body_enabled = True
        robot.upper_body_control(upper_body_enabled)
        time.sleep(5)
        priorTime = nanoTime.Duration(0)
        for point in trajectory.points:
            # startTime = point.time_from_Start
            commandList: dict[str, JointCommand] = {}
            for i, name in enumerate(point.joint_names):
                joint = point.get_joint(name)
                if joint is not None and joint.position is not None:
                    pos = joint.position
                    commandList[name] = JointCommand(
                        name=name, position=to_radian(pos))

            commands = list(commandList.values())
            count = len(commands)
            jointTime = point.time_from_start
            delay = jointTime.seconds - priorTime.seconds
            # logger.info(f"Trajectory delay = {delay:.1f} secs, {count} commands")
            time.sleep(delay) # ms
            priorTime = jointTime
            robot.set_joints(commands)

    except KeyboardInterrupt:
        logger.info("\nAction playback interrupted by keystroke")
    except Exception as e:
        logger.error(f"Exception during action playback: {e}")
    finally:
        if upper_body_enabled:
            logger.info("Disabling upper body ...")
            try:
                robot.upper_body_control(False)  # No longer controlling
            except Exception as e:
                logger.error(f"Exception setting upper body control off: {e}")

        logger.info("Action complete")


# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
#  -- AI generated

"""
Play a TrajectoryData object back on the robot's upper body.

Easy Teach JSON format (source of the trajectory):
    Array of frames, each with:
    - "a": array of joint position values (integers, in millidegrees)
    - "ts": timestamp in milliseconds

Smoothness note: set_joints applies a position step, so advancing setpoints
too coarsely (a 10 Hz recording played straight back) reads as faceting, and
pacing the frames with an accumulating sleep drifts and stutters.  This module
therefore streams the (already resampled) points against a monotonic clock and
eases the robot from its current pose into the first setpoint.
"""
import math
import time
from boosteros.robots.booster import BoosterRobot
from boosteros.types import JointCommand,TrajectoryData
from boosteros.types import time as nanoTime
from .jointParameters import kd_upper, kp_upper

# Conversion factor: Easy Teach stores joint positions in degrees x 10
# Booster SDK expects positions in radians
def to_radian( degree: float|None) :
    rad = 0.0
    if degree is not None:
        rad = degree * math.pi / 1800.0
    return rad


# Ease-in-out so the approach into the first frame has zero velocity at both
# ends; a linear ramp is what causes the visible "kick" at the start.
def _ease(t: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def _build_commands(names, positions):
    commands = []
    for i, name in enumerate(names):
        commands.append(JointCommand(
            name=name,
            position=to_radian(positions[i]),
            kd=kd_upper[i] if i < len(kd_upper) else 1.0,
            kp=kp_upper[i] if i < len(kp_upper) else 20.0,
        ))
    return commands


def _current_positions(robot: BoosterRobot, names, fallback):
    """Read the present joint positions in millidegrees, keyed by name."""
    current = dict(fallback)
    try:
        states = robot.get_joint_states()
        for state in states.joints:
            if state.name in current and state.position is not None:
                # states are radians; trajectory is millidegrees
                current[state.name] = state.position * 1800.0 / math.pi
    except Exception:
        pass
    return [current[name] for name in names]


# JSON is the result of an EasyTeach session
def playTrajectory(robot:BoosterRobot,trajectory:TrajectoryData,logger,
                   stop_event=None, approach_seconds: float = 0.6):
    """
    Iterate through trajectory frames, moving robot extremeties accordingly.
    Robot must be in walk mode, upper body control enabled.

    Args:
        trajectory: TrajectoryData
        stop_event: optional threading.Event; playback aborts when it is set.
        approach_seconds: time spent easing from the present pose into the
            first recorded pose.  0 jumps straight to the first frame.

    Raises:
        ValueError: If the JSON string is malformed or has inconsistent frame lengths.
    """

    logger.info(f"Playing trajectory ....")
    if not trajectory.points:
        logger.warn("Trajectory has no points, nothing to play")
        return

    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    try:
        first = trajectory.points[0]
        names = list(first.joint_names)
        start_report = [joint.position or 0.0 for joint in first.joints]

        # 1. Ease from wherever the robot is into the recorded start pose.
        if approach_seconds and approach_seconds > 0:
            start = _current_positions(robot, names, dict(zip(names, start_report)))
            steps = max(2, int(approach_seconds / 0.04))
            began = time.monotonic()
            for step in range(1, steps + 1):
                if stopped():
                    logger.info("Playback stopped during approach")
                    return
                target = time.monotonic() + 0.04
                weight = _ease(step / steps)
                blended = [s + (e - s) * weight for s, e in zip(start, start_report)]
                robot.set_joints(_build_commands(names, blended))
                remaining = target - time.monotonic()
                if remaining > 0:
                    time.sleep(remaining)
            logger.info(f"Approached start pose in {time.monotonic() - began:.2f} secs")

        # 2. Stream the trajectory against an absolute clock.  Using an
        #    absolute schedule (instead of sleeping the per-frame delta)
        #    stops tiny oversleeps from accumulating into a stutter.
        began = time.monotonic()
        count = 0
        for point in trajectory.points:
            if stopped():
                logger.info(f"Playback stopped after {count} points")
                return
            target = began + point.time_from_start.seconds
            remaining = target - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            positions = [joint.position or 0.0 for joint in point.joints]
            robot.set_joints(_build_commands(point.joint_names, positions))
            count += 1

        logger.info(f"Streamed {count} setpoints in {time.monotonic() - began:.2f} secs")

    except KeyboardInterrupt:
        logger.info("\nAction playback interrupted by keystroke")
    except Exception as e:
        logger.error(f"Exception during action playback: {e}")

    logger.info("Trajectory complete")
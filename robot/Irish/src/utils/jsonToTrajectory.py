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

The recording is smoothed and resampled on the way in (see smoothTrajectory);
pass smooth=False to get the raw 10 Hz recording.
"""

import json
from typing import List
from boosteros.robots.booster import BoosterRobot
from boosteros.types import TrajectoryData, TrajectoryMeta, JointTrajectoryPoint, JointState
from boosteros.types import time as nanoTime
from .smoothTrajectory import smooth_frames

# Smoothing defaults.  Tune these if a motion looks sluggish (lower window,
# lower passes) or still twitchy (raise window to 7, passes to 2).
SMOOTH_WINDOW = 5          # Savitzky-Golay window, 5 or 7 at 10 Hz
SMOOTH_PASSES = 1          # filter passes
RESAMPLE_HZ = 50.0         # output setpoint rate; 0 keeps the recorded 10 Hz
MAX_STEP_MD = 200.0        # per-joint limit per output frame (~400 deg/s at 50 Hz)


# JSON is the result of an EasyTeach session
def jsonToTrajectory(robot:BoosterRobot,json_string: str,logger,
                     smooth: bool = True,
                     window: int = SMOOTH_WINDOW,
                     passes: int = SMOOTH_PASSES,
                     resample_hz: float = RESAMPLE_HZ,
                     max_step: float = MAX_STEP_MD) -> TrajectoryData:
    """
    Convert an Easy Teach JSON string into a list of TrajectoryData objects.

    Args:
        json_string: JSON string containing the Easy Teach trajectory data.
        logger: logger for a one line smoothing summary.
        smooth: run the noise filter / spline resampling stage.
        window: Savitzky-Golay window (5 or 7); 0 disables denoising.
        passes: Savitzky-Golay passes.
        resample_hz: output setpoint rate; 0 keeps the recorded rate.
        max_step: per-joint limit per output frame in millidegrees; None disables.

    Returns:
        A list containing a single TrajectoryData object representing the full trajectory.

    Raises:
        ValueError: If the JSON string is malformed or has inconsistent frame lengths.
    """
    joint_names = [joint.name for joint in robot.list_joints()]
    upper_names = joint_names[:10]
    frames = json.loads(json_string)

    if not frames:
        raise ValueError("Easy Teach JSON contains no frames")

    # Validate frame structure
    num_joints = len(upper_names)
    for i, frame in enumerate(frames):
        if "a" not in frame or "ts" not in frame:
            raise ValueError(f"Frame {i} missing required fields 'a' and 'ts'")
        if len(frame["a"]) != num_joints:
            raise ValueError(
                f"Frame {i} has {len(frame['a'])} joint values, expected {num_joints}"
            )

    positions = [[float(v) for v in frame["a"]] for frame in frames]
    timestamps = [float(frame["ts"]) for frame in frames]

    # Rebase to zero AFTER smoothing so the first setpoint is applied
    # immediately and the animation starts the moment playback begins.
    if smooth:
        positions, timestamps = smooth_frames(
            positions, timestamps, logger=logger,
            window=window, passes=passes,
            resample_hz=resample_hz, max_step=max_step,
        )

    origin = timestamps[0]
    timestamps = [t - origin for t in timestamps]

    # Build trajectory points
    trajectory_points: List[JointTrajectoryPoint] = []
    duration_seconds = 0.0
    for framePositions, ts in zip(positions, timestamps):
        joints : list[JointState] = []
        for i, position in enumerate(framePositions):
            # Time-domain Savitzky-Golay already applies the position-to-time
            # consistency; velocity is left to the controller's kp/kd loop.
            js = JointState(
                name = upper_names[i],
                position = position
            )
            joints.append(js)

        timeFromStart = nanoTime.Duration(int(round(ts*1000000)))
        duration_seconds = ts / 1000.0
        point = JointTrajectoryPoint(
            time_from_start=timeFromStart,
            joints = joints,
        )
        trajectory_points.append(point)

    
    # Create TrajectoryMreta 
    tmeta = TrajectoryMeta(
        manufacturer = robot.robot_info.manufacturer,
        model = robot.robot_info.model,
        boosteros_version = robot.robot_info.firmware_version,
        id = robot.robot_info.serial_number,
        sample_interval = (resample_hz and smooth and 1.0/resample_hz) or 0.0,
        duration = duration_seconds 
    )
    # Create TrajectoryData object with meta and points
    trajectory_data = TrajectoryData(
        meta = tmeta,
        points=trajectory_points
    )
    logger.info(f"Trajectory built: {len(trajectory_points)} points, "
                + f"{duration_seconds:.2f} secs, {num_joints} joints")
    return trajectory_data
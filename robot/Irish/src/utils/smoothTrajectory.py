# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
#  -- AI generated

"""
Utilities to make Easy Teach trajectories smoother.

Easy Teach records the upper body at 10 Hz (ts step = 100 ms) as integer
decidegrees (degrees x 10).  Playing that back "as recorded" produces three
separate kinds of jerkiness:

1. Recording noise / hand jitter.  Small frame-to-frame wobble (a few
   decidegrees, isolated spikes of 20-35 md) that the servos faithfully
   reproduce as visible vibration.  Fixed with a Savitzky-Golay low pass: it
   fits a low-order polynomial over a short window, so it removes noise
   *without* the phase lag / amplitude loss of a plain moving average.

2. Coarse 10 Hz setpoints ("faceting").  Each setpoint is held for a whole
   frame and then the next is applied, so the joint velocity changes
   abruptly 10 times a second.  Fixed by resampling the recorded key frames
   with a Catmull-Rom spline onto a finer grid (e.g. 50 Hz).  Catmull-Rom is
   C1 continuous (position and velocity), passes exactly through every
   original frame, and never overshoots as badly as a global cubic spline.

3. Impossible steps.  A single frame that jumps further than the joint can
   physically travel in 100 ms asks the controller for infinite velocity.
   Fixed with an optional per-joint step clamp.

All values stay in the file's native units (millidegrees) so this module is a
drop-in stage between reading the JSON and building TrajectoryData.
"""

from bisect import bisect_right


# Savitzky-Golay smoothing coefficients (smoothing only, no derivative) for
# window 5 and 7 with the default quadratic (polyorder 2) fit.  These are the
# exact standard tables, so no numpy/scipy dependency is needed on the robot.
_SG_COEFFICIENTS = {
    5: [-3, 12, 17, 12, -3],
    7: [-2, 3, 6, 7, 6, 3, -2],
}


def _reflect(index: int, size: int) -> int:
    """Mirror an out-of-range index back inside the sequence.

    Mirroring the ends (instead of dropping them) keeps the first and last
    frames smoothed too, which matters because those are the poses the robot
    moves to/from.
    """
    if size == 1:
        return 0
    while index < 0 or index >= size:
        if index < 0:
            index = -index
        if index >= size:
            index = 2 * (size - 1) - index
    return index


def savgol_smooth(frames: list[list[float]], window: int = 5, passes: int = 1):
    """Apply a Savitzky-Golay low pass to each joint independently.

    Args:
        frames: frame-major list, each frame is a list of joint positions.
        window: 5 or 7 (must be odd).  Larger = smoother but flattens fast
            motions; at 10 Hz a window of 5 covers 0.5 s.
        passes: number of times to run the filter.  Two passes roughly
            doubles the attenuation; keep at 1 for expressive motions.

    Returns:
        A new frame-major list; the input is not modified.
    """
    if window not in _SG_COEFFICIENTS:
        raise ValueError(f"Unsupported Savitzky-Golay window {window}, use 5 or 7")
    if passes < 1:
        return [list(frame) for frame in frames]

    count = len(frames)
    if count < window:
        # Too short to filter; leave it alone rather than distorting it.
        return [list(frame) for frame in frames]

    coefficients = _SG_COEFFICIENTS[window]
    denominator = float(sum(coefficients))
    half = window // 2
    joint_count = len(frames[0])

    result = [list(frame) for frame in frames]
    for _ in range(passes):
        source = result
        result = [list(frame) for frame in source]
        for i in range(count):
            for j in range(joint_count):
                total = 0.0
                for k, coefficient in enumerate(coefficients):
                    total += coefficient * source[_reflect(i - half + k, count)][j]
                result[i][j] = total / denominator
    return result


def limit_step(frames: list[list[float]], max_step: float, max_step_final=None):
    """Clamp how far any joint may move in a single frame.

    Runs forward from the first frame, so the trajectory still starts at the
    recorded pose; if a later frame cannot be reached in time it is pulled
    toward the previous one (the motion becomes a maximum-speed ramp instead
    of a snap).

    Args:
        frames: frame-major list of joint positions (millidegrees).
        max_step: largest allowed change per joint per frame.  Derive it as
            `degrees_per_second * 10 * frame_seconds`, e.g. 90 deg/s at
            10 Hz -> 90.
        max_step_final: optional tighter limit applied to the last frames so
            the motion settles gently.  Defaults to max_step.
    """
    if max_step is None or max_step <= 0:
        return [list(frame) for frame in frames]

    result = [list(frames[0])]
    count = len(frames)
    for i in range(1, count):
        limit = max_step if max_step_final is None else max_step_final
        previous = result[-1]
        frame = []
        for j, value in enumerate(frames[i]):
            delta = value - previous[j]
            if delta > limit:
                value = previous[j] + limit
            elif delta < -limit:
                value = previous[j] - limit
            frame.append(value)
        result.append(frame)
    return result


def catmull_rom_resample(
    frames: list[list[float]],
    timestamps: list[float],
    step_ms: float,
):
    """Resample key frames onto a finer, evenly spaced time grid.

    Args:
        frames: frame-major list of joint positions (millidegrees).
        timestamps: matching timestamps in milliseconds (unused gaps are
            honoured - the curve is parameterised by real time, not index).
        step_ms: output period in milliseconds, e.g. 20 for 50 Hz.  Pass 0 or
            None to return the input unchanged.

    Returns:
        (frames, timestamps) on the new grid, including the original start and
        end times exactly.
    """
    count = len(frames)
    if not step_ms or step_ms <= 0 or count < 3:
        return [list(frame) for frame in frames], list(timestamps)

    def point(index: int):
        return frames[min(max(index, 0), count - 1)]

    start = float(timestamps[0])
    end = float(timestamps[-1])
    if end <= start:
        return [list(frame) for frame in frames], list(timestamps)

    joint_count = len(frames[0])
    out_frames: list[list[float]] = []
    out_times: list[float] = []

    time = start
    while time < end:
        segment = min(max(bisect_right(timestamps, time) - 1, 0), count - 2)
        span = float(timestamps[segment + 1]) - float(timestamps[segment])
        u = 0.0 if span <= 0 else (time - float(timestamps[segment])) / span

        p0 = point(segment - 1)
        p1 = point(segment)
        p2 = point(segment + 1)
        p3 = point(segment + 2)

        frame = []
        for j in range(joint_count):
            a, b, c, d = p0[j], p1[j], p2[j], p3[j]
            value = 0.5 * (
                2.0 * b
                + (-a + c) * u
                + (2.0 * a - 5.0 * b + 4.0 * c - d) * u * u
                + (-a + 3.0 * b - 3.0 * c + d) * u * u * u
            )
            frame.append(value)
        out_frames.append(frame)
        out_times.append(time)
        time += step_ms

    # Always land exactly on the recorded final pose.
    out_frames.append(list(frames[-1]))
    out_times.append(end)
    return out_frames, out_times


def smooth_frames(
    frames: list[list[float]],
    timestamps: list[float],
    logger=None,
    window: int = 5,
    passes: int = 1,
    resample_hz: float = 50.0,
    max_step: float = None,
):
    """Full smoothing chain: denoise -> clamp -> resample.

    Args:
        frames: frame-major list of joint positions (millidegrees).
        timestamps: matching timestamps in milliseconds.
        logger: optional logger for a one-line summary.
        window: Savitzky-Golay window, 5 or 7.  Pass 0 to skip denoising.
        passes: Savitzky-Golay passes.
        resample_hz: output setpoint rate.  The recorder captures 10 Hz, so
            anything above that removes the faceting; 0 disables resampling.
        max_step: largest allowed per-joint change between output frames
            (millidegrees).  None disables the clamp.

    Returns:
        (frames, timestamps)
    """
    if not frames:
        return frames, timestamps

    result = [list(frame) for frame in frames]
    times = [float(t) for t in timestamps]

    if window and window > 0:
        result = savgol_smooth(result, window=window, passes=passes)

    if resample_hz and resample_hz > 0:
        step_ms = 1000.0 / float(resample_hz)
        result, times = catmull_rom_resample(result, times, step_ms)

    if max_step is not None and max_step > 0:
        result = limit_step(result, max_step)

    if logger is not None:
        logger.info(
            f"Trajectory smoothing: {len(frames)} recorded frames -> "
            + f"{len(result)} setpoints, window={window}, passes={passes}, "
            + f"resample={resample_hz} Hz, max_step={max_step}"
        )
    return result, times
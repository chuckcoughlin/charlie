# Copyright 2026. Charles Coughlin. All Rights Reserved.
#     MIT License.
#  -- AI generated

"""
Store arrays of joint parameters
"""

# TODO: Replace these example gains with firmware-provided recommended
# Booster K1/T1 gain tables once the lower-level control team publishes
 # validated per-joint kp/kd values.
 # Arrays are ordered as joints are returned from the robot.
kp_upper = [40.0, 40.0, 20.0, 30.0, 10.0, 10.0, 20.0, 30.0, 10.0, 10.0]
kd_upper = [2.0, 2.0, 1.5, 2.0, 0.5, 0.5, 1.5, 2.0, 0.5, 0.5]
joint_velocities = [20.0,20.0,20.0,20.0,20.0,20.0,20.0,20.0,20.0,20.0]
joint_torques = [6.0,6.0,14.0,14.0,14.0,14.0,14.0,14.0,14.0,14.0]

# Empherical ~ radians
joint_minima = [-1.03, 0.30,-2.95,-1.73,-1.90,-2.25,-2.95,-1.73,-1.90,-0.68]
joint_maxima = [1.03,0.75,1.20,1.55,1.90,0.68,1.20,1.55,1.90,2.25]
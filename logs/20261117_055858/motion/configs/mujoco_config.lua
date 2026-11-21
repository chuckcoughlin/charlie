package.path = package.path .. ";../../booster_config/robot_config/utils/?.lua"

local mujoco_default = require('mujoco_default')

local booster_assets_path = "/home/booster/booster_assets"

local joint_names = {
    "aahead_yaw_joint", "aahead_pitch_joint",
    "aaleft_shoulder_pitch_joint", "left_shoulder_roll_joint", "left_elbow_pitch_joint", "left_elbow_yaw_joint",
    "aaright_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_elbow_pitch_joint", "right_elbow_yaw_joint",
    "left_hip_pitch_joint", "left_hip_roll_joint", "left_hip_yaw_joint", "left_knee_pitch_joint", "left_ankle_drive_a_joint", "left_ankle_drive_b_joint",
    "right_hip_pitch_joint", "right_hip_roll_joint", "right_hip_yaw_joint", "right_knee_pitch_joint", "right_ankle_drive_a_joint", "right_ankle_drive_b_joint",
}

local function make()
    return mujoco_default.make({
        xml_path = booster_assets_path .. "/robots/K1/K1_22dof_parallel.xml",
        joint_names = joint_names,
        initial_qpos = {0.0, 0.0, 0.59, 1.0, 0.0, 0.0, 0.0},
        torso_body = "trunk",
        imu_site = "imu",
        imu_position_sensor = "position",
        imu_orientation_sensor = "orientation",
        imu_linear_velocity_sensor = "linear-velocity",
        imu_gyro_sensor = "angular-velocity",
        imu_accelerometer_sensor = "linear-acceleration",
    })
end

return {
    make = make,
}

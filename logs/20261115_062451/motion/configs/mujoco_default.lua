local mujoco_default = {}

local function copy_table(value)
    if type(value) ~= "table" then
        return value
    end
    local result = {}
    for key, item in pairs(value) do
        result[key] = copy_table(item)
    end
    return result
end

local function merge_table(base, override)
    local result = copy_table(base)
    if override == nil then
        return result
    end
    for key, value in pairs(override) do
        if type(value) == "table" and type(result[key]) == "table" then
            result[key] = merge_table(result[key], value)
        else
            result[key] = copy_table(value)
        end
    end
    return result
end

function mujoco_default.repeat_value(count, value)
    local result = {}
    for i = 1, count do
        result[i] = value
    end
    return result
end

function mujoco_default.make(override)
    override = override or {}
    local base = {
        xml_path = "",
        joint_names = {},
        initial_qpos = {},
        torso_body = "trunk",
        imu_site = "imu",
        viewer = {
            fps = 60.0,
            camera_lookat = {0.0, 0.0, 0.4},
            camera_distance = 2.5,
            camera_azimuth = 135.0,
            camera_elevation = -20.0,
            show_contacts = true,
            show_contact_forces = true,
        },
    }
    return merge_table(base, override)
end

return mujoco_default

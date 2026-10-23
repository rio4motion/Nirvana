"""M3 helpers extend the dependency graph without altering frozen M1/M2 guards."""
from .roblox_runtime import Helper

HELPERS = {
    '_nv_stats': Helper('local _nv_stats = {}\nlocal _nv_stats_started = false'),
    '_nv_child': Helper(r'''
local function _nv_child(parent, name, class, line)
    local result
    for _, child in ipairs(parent:GetChildren()) do
        if child.Name == name then
            if result or child.ClassName ~= class then
                _nv_error(line, "Duplicate name or incompatible class: " .. name, "Nume duplicat sau clasă incompatibilă: " .. name)
            end
            result = child
        end
    end
    return result
end
'''.strip(), ('_nv_error',)),
    '_nv_stat_init': Helper(r'''
local function _nv_stat_init(player, ctx, line)
    if player.Parent ~= _nv_players then return end
    local folder = _nv_child(player, "leaderstats", "Folder", line)
    if not folder then
        folder = _nv_create(ctx, "Folder", line); folder.Name = "leaderstats"; folder.Parent = player
    end
    for name, spec in pairs(_nv_stats) do
        local stat = _nv_child(folder, name, spec.class, line)
        if not stat then
            stat = _nv_create(ctx, spec.class, line); stat.Name = name; stat.Value = spec.initial; stat.Parent = folder
        end
    end
end
'''.strip(), ('_nv_child','_nv_create','_nv_players','_nv_stats')),
    '_nv_stat_define': Helper(r'''
local function _nv_stat_define(name, initial, integer, line)
    if _nv_stats[name] then return end
    _nv_stats[name] = {initial = initial, integer = integer, class = integer and "IntValue" or "NumberValue"}
    if not _nv_stats_started then
        _nv_stats_started = true
        _nv_connect(_nv_players, "PlayerAdded", function(player)
            local ok, message = xpcall(function() _nv_stat_init(player, {steps = 0}, line) end, debug.traceback)
            if not ok then warn(message) end
        end, line)
        _nv_connect(_nv_players, "PlayerRemoving", function(player)
            local folder = player:FindFirstChild("leaderstats")
            if not folder then return end
            if _nv_owned[folder] then _nv_destroy(folder, line)
            else for _, stat in ipairs(folder:GetChildren()) do if _nv_owned[stat] then _nv_destroy(stat, line) end end end
        end, line)
    end
    for _, player in ipairs(_nv_players:GetPlayers()) do _nv_stat_init(player, _nv_ctx, line) end
end
'''.strip(), ('_nv_stats','_nv_connect','_nv_players','_nv_stat_init','_nv_owned','_nv_destroy','_nv_ctx')),
    '_nv_stat_slot': Helper(r'''
local function _nv_stat_slot(ctx, name, line)
    if not _nv_live(ctx) then return nil end
    if ctx.source and not _nv_prompt_context(ctx.source, ctx.player) then return nil end
    local spec = _nv_stats[name]
    local folder = _nv_child(ctx.player, "leaderstats", "Folder", line)
    local stat = folder and _nv_child(folder, name, spec.class, line)
    if not stat then _nv_error(line, "Stat is unavailable: " .. name, "Statistica lipsește: " .. name) end
    return stat, spec
end
'''.strip(), ('_nv_live','_nv_stats','_nv_child','_nv_prompt_context','_nv_error')),
    '_nv_stat_read': Helper(r'''
local function _nv_stat_read(ctx, name, line)
    local stat, spec = _nv_stat_slot(ctx, name, line)
    if not stat then _nv_error(line, "The player context is no longer valid.", "Contextul jucătorului nu mai este valid.") end
    return spec.integer and _nv_integer(stat.Value, line, -1000000, 1000000) or _nv_number(stat.Value, line, -1000000, 1000000)
end
'''.strip(), ('_nv_stat_slot','_nv_error','_nv_integer','_nv_number')),
    '_nv_stat_write': Helper(r'''
local function _nv_stat_write(ctx, name, operation, amount, line)
    local stat, spec = _nv_stat_slot(ctx, name, line)
    if not stat then return end
    local value = spec.initial
    if operation ~= "reset" then
        local lower = operation == "set" and -1000000 or 0
        amount = spec.integer and _nv_integer(amount, line, lower, 1000000) or _nv_number(amount, line, lower, 1000000)
        if operation == "set" then value = amount
        else
            local before = _nv_number(stat.Value, line, -1000000, 1000000)
            value = before + (operation == "increase" and amount or -amount)
        end
    end
    value = spec.integer and _nv_integer(value, line, -1000000, 1000000) or _nv_number(value, line, -1000000, 1000000)
    _nv_write(stat, "Value", value, line)
end
'''.strip(), ('_nv_stat_slot','_nv_integer','_nv_number','_nv_write')),
    '_nv_connections': Helper('local _nv_connections = setmetatable({}, {__mode = "k"})\nlocal _nv_connection_count = 0'),
    '_nv_watch': Helper(r'''
local function _nv_watch(object, line)
    local record = _nv_connections[object]
    if record then return record end
    if _nv_connection_count >= 256 then
        _nv_error(line, "Exceeded 256 M3 event/observer connections. Reuse objects and handlers.", "Ai depășit 256 de conexiuni M3. Reutilizează obiectele și blocurile.")
    end
    record = {count = 1, signals = {}}
    _nv_connections[object] = record; _nv_connection_count += 1
    record.watcher = object.Destroying:Connect(function()
        _nv_destroyed[object] = true
        for _, connection in pairs(record.signals) do connection:Disconnect() end
        record.watcher:Disconnect()
        _nv_connection_count -= record.count
        _nv_connections[object] = nil
    end)
    return record
end
'''.strip(), ('_nv_connections','_nv_destroyed','_nv_error')),
    '_nv_connect': Helper(r'''
local function _nv_connect(object, signal, callback, line)
    if not object or _nv_destroyed[object] then return end
    local record = _nv_watch(object, line)
    if record.signals[signal] then
        _nv_error(line, "This object already has this event handler. Use one interaction block.", "Obiectul are deja acest eveniment. Folosește un singur bloc de interacțiune.")
    end
    if _nv_connection_count >= 256 then
        _nv_error(line, "Exceeded 256 M3 event/observer connections.", "Ai depășit 256 de conexiuni M3.")
    end
    record.signals[signal] = object[signal]:Connect(callback)
    record.count += 1; _nv_connection_count += 1
end
'''.strip(), ('_nv_watch','_nv_connections','_nv_destroyed','_nv_error')),
    '_nv_prompt_context': Helper(r'''
local function _nv_prompt_context(prompt, player)
    if not prompt or _nv_destroyed[prompt] or not prompt.Enabled then return nil end
    local part = prompt.Parent
    if not part or _nv_destroyed[part] or not part:IsA("BasePart") or not part:IsDescendantOf(workspace) then return nil end
    if typeof(player) ~= "Instance" or not player:IsA("Player") or player.Parent ~= _nv_players then return nil end
    local character = player.Character
    if not character or not character:IsDescendantOf(workspace) then return nil end
    local humanoid = character:FindFirstChildOfClass("Humanoid")
    local root = character:FindFirstChild("HumanoidRootPart")
    if not humanoid or humanoid.Health <= 0 or not root or not root:IsA("BasePart") then return nil end
    if (root.Position - part.Position).Magnitude > prompt.MaxActivationDistance then return nil end
    return {player = player, character = character, humanoid = humanoid, source = prompt, steps = 0}
end
'''.strip(), ('_nv_destroyed','_nv_players')),
    '_nv_effect_allowed': Helper(r'''
local function _nv_effect_allowed(ctx)
    return _nv_live(ctx) and (not ctx.source or _nv_prompt_context(ctx.source, ctx.player) ~= nil)
end
'''.strip(), ('_nv_live','_nv_prompt_context')),
    '_nv_typed_property': Helper(r'''
local function _nv_typed_property(object, class, property, value, kind, lower, upper, integer, line)
    if not object or _nv_destroyed[object] then return end
    if typeof(object) ~= "Instance" or object.ClassName ~= class then
        _nv_error(line, "The object has an incompatible class.", "Obiectul are o clasă incompatibilă.")
    end
    if kind == "number" then
        value = integer and _nv_integer(value, line, lower, upper) or _nv_number(value, line, lower, upper)
    else value = _nv_check(value, kind, line) end
    _nv_write(object, property, value, line)
end
'''.strip(), ('_nv_destroyed', '_nv_error', '_nv_integer', '_nv_number', '_nv_check', '_nv_write')),
    '_nv_parent': Helper(r'''
local function _nv_parent(object, parent, line)
    if not object or _nv_destroyed[object] then return end
    if not parent or _nv_destroyed[parent] then
        _nv_error(line, "The parent is unavailable or destroyed.", "Părintele lipsește sau a fost distrus.")
    end
    if object == parent or parent:IsDescendantOf(object) then
        _nv_error(line, "An object cannot contain itself or its ancestor.", "Un obiect nu poate conține propriul strămoș sau pe sine.")
    end
    if object:IsA("ProximityPrompt") and not parent:IsA("BasePart") then
        _nv_error(line, "Put a prompt inside a Part.", "Pune interacțiunea într-o piesă.")
    end
    _nv_write(object, "Parent", parent, line)
end
'''.strip(), ('_nv_destroyed', '_nv_error', '_nv_write')),
    '_nv_find': Helper(r'''
local function _nv_find(parent, name, class, line)
    if not parent or _nv_destroyed[parent] then
        _nv_error(line, "The search container is unavailable.", "Containerul căutării lipsește.")
    end
    local result
    for _, child in ipairs(parent:GetChildren()) do
        if child.Name == name then
            if result or child.ClassName ~= class then
                _nv_error(line, "The name is duplicated or has the wrong class: " .. name, "Numele este duplicat sau are clasa greșită: " .. name)
            end
            result = child
        end
    end
    if not result then _nv_error(line, "Object not found: " .. name, "Obiect negăsit: " .. name) end
    _nv_watch(result, line)
    return result
end
'''.strip(), ('_nv_error', '_nv_destroyed', '_nv_watch')),
}

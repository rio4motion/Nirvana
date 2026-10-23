-- Simulated APIs and coroutine scheduler for host tests. This is not Roblox Studio.
local objects, warnings, queue = {}, {}, {}
local clock = 0
local os = {clock = function() return clock end}
local function warn(message) table.insert(warnings, message) end
local function typeof(value)
    if type(value)=='table' and getmetatable(value) and getmetatable(value).__kind then return getmetatable(value).__kind end
    return type(value) == "table" and value.instance and "Instance" or type(value)
end
local function schedule(co)
    local ok, wait = coroutine.resume(co)
    assert(ok, tostring(wait))
    if coroutine.status(co) ~= "dead" then table.insert(queue, {at = clock + wait, co = co}) end
end
local task = {}
function task.wait(seconds) return coroutine.yield(seconds) end
function task.delay(seconds, callback) table.insert(queue, {at = clock + seconds, callback = callback}) end
local function advance(seconds)
    local target = clock + seconds
    while true do
        table.sort(queue, function(a, b) return a.at < b.at end)
        if not queue[1] or queue[1].at > target then break end
        local item = table.remove(queue, 1)
        clock = item.at
        schedule(item.co or coroutine.create(item.callback))
    end
    clock = target
end
local function signal()
    local handlers = {}
    return {
        Connect = function(_, handler)
            local connection = {Connected = true}
            function connection:Disconnect() self.Connected = false end
            table.insert(handlers, {handler = handler, connection = connection})
            return connection
        end,
        Fire = function(_, hit)
            for _, entry in ipairs(handlers) do
                if entry.connection.Connected then schedule(coroutine.create(function() entry.handler(hit) end)) end
            end
        end,
        Count = function() local n = 0; for _, entry in ipairs(handlers) do if entry.connection.Connected then n += 1 end end; return n end,
    }
end
local all = {}
local function newInstance(class)
    local values = {instance = true, ClassName = class, Name = class}
    local object
    values.IsA = function(_, expected) return class == expected or class == "Part" and expected == "BasePart" end
    values.FindFirstChildOfClass = function(_, expected)
        for _, child in ipairs(all) do
            if child.Parent == object and child.ClassName == expected then return child end
        end
        return nil
    end
    values.GetChildren = function()
        local result = {}
        for _, child in ipairs(all) do if child.Parent == object then table.insert(result,child) end end
        return result
    end
    values.FindFirstChild = function(_, name)
        for _, child in ipairs(all) do if child.Parent == object and child.Name == name then return child end end
    end
    values.GetFullName = function()
        return values.Parent and values.Parent:GetFullName() .. "." .. values.Name or values.Name
    end
    values.IsDescendantOf = function(_, ancestor)
        local node = values.Parent
        while node do if node == ancestor then return true end; node = node.Parent end
        return false
    end
    values.Destroying = signal()
    values.Destroy = function()
        if values.destroyed then return end
        values.Destroying:Fire()
        for _, child in ipairs(values.GetChildren()) do child:Destroy() end
        values.Parent = nil; values.destroyed = true
    end
    if class == "Part" then values.Touched = signal(); values.TouchEnded = signal() end
    if class == "ProximityPrompt" then
        values.Triggered = signal(); values.PromptButtonHoldBegan=signal();values.PromptButtonHoldEnded=signal();values.Enabled = true
        values.HoldDuration = 0; values.MaxActivationDistance = 10
    end
    if class == "Humanoid" then
        values.Health, values.MaxHealth = 100, 100
        values.TakeDamage = function(_, amount)
            if not (values.Parent and values.Parent.shield) then values.Health = math.max(0, values.Health - amount) end
        end
    end
    object = setmetatable({}, {
        __index = values,
        __newindex = function(_, key, value)
            if values.destroyed and key == "Parent" then error("Parent locked after destruction") end
            values[key] = value
        end,
    })
    table.insert(all, object)
    return object
end
local workspace = newInstance("Workspace")
local players = newInstance("Players")
players.PlayerAdded, players.PlayerRemoving = signal(), signal()
function players:GetPlayers()
    local result={}
    for _,child in ipairs(self:GetChildren()) do if child:IsA("Player") then table.insert(result,child) end end
    return result
end
local replicatedStorage, serverStorage = newInstance("ReplicatedStorage"), newInstance("ServerStorage")
local characters = {}
function players:GetPlayerFromCharacter(character) return characters[character] end
local game = {}
function game:GetService(name)
    if name == "Players" then return players elseif name == "ReplicatedStorage" then return replicatedStorage
    elseif name == "ServerStorage" then return serverStorage elseif name == "Workspace" then return workspace end
    error("Unsupported service " .. name)
end
local Instance, Color3, Vector3 = {}, {}, {}
local vectorMeta = {
    __kind = 'Vector3',
    __sub = function(a,b)
        local x,y,z=a[1]-b[1],a[2]-b[2],a[3]-b[3]
        return {Magnitude=math.sqrt(x*x+y*y+z*z)}
    end,
}
local Enum = {KeyCode = setmetatable({}, {__index=function(_,key) return key end}),Material=setmetatable({}, {__index=function(_,key) return key end})}
function Instance.new(class)
    local object = newInstance(class)
    if class=='ProximityPrompt' then object.KeyboardKeyCode=Enum.KeyCode.E end
    if class=='Part' then object.Anchored=false;object.Position=Vector3.new(0,0,0);object.Size=Vector3.new(4,1.2,2);object.Color=Color3.fromRGB(163,162,165);object.Material=Enum.Material.Plastic end
    table.insert(objects, object)
    return object
end
function Color3.fromRGB(r, g, b) return setmetatable({r, g, b},{__kind='Color3'}) end
function Vector3.new(x, y, z) return setmetatable({x, y, z, X=x, Y=y, Z=z},vectorMeta) end
local function makePlayer(registered)
    local player, character = newInstance("Player"), newInstance("Model")
    local humanoid, hit = newInstance("Humanoid"), newInstance("Part")
    player.Parent, player.Character, character.Parent = players, character, workspace
    humanoid.Parent, hit.Parent = character, character
    hit.Name = "HumanoidRootPart"; hit.Position = Vector3.new(0,0,0)
    if registered ~= false then characters[character] = player end
    if registered ~= false then players.PlayerAdded:Fire(player) end
    return player, character, humanoid, hit
end
local function leavePlayer(player)
    players.PlayerRemoving:Fire(player); player.Parent=nil
end
local function respawnPlayer(player)
    local previous=player.Character
    local character,humanoid,root=newInstance("Model"),newInstance("Humanoid"),newInstance("Part")
    player.Character=character;character.Parent=workspace;humanoid.Parent=character;root.Parent=character
    root.Name="HumanoidRootPart";root.Position=Vector3.new(0,0,0);characters[character]=player
    previous:Destroy()
    return character,humanoid,root
end

"""Dependency-ordered server runtime fragments. Never remove guards inside a helper."""
from dataclasses import dataclass, asdict
from ..resource_config import resource_limits

@dataclass(frozen=True)
class Helper:
    source: str
    dependencies: tuple[str, ...] = ()


HELPERS = {
    '_nv_objects': Helper('local _nv_objects = {}', ()),
    '_nv_actions': Helper('local _nv_actions = {}', ()),
    '_nv_ctx': Helper('local _nv_ctx = {steps = 0}', ()),
    '_nv_owned': Helper('local _nv_owned = setmetatable({}, {__mode = "k"})', ()),
    '_nv_destroyed': Helper('local _nv_destroyed = setmetatable({}, {__mode = "k"})', ()),
    '_nv_live_count': Helper('local _nv_live_count = 0', ()),
    '_nv_rate': Helper('local _nv_tokens, _nv_clock = _nv_limits.creation_burst, os.clock()', ('_nv_limits',)),
    '_nv_players': Helper('local _nv_players = game:GetService("Players")', ()),
    '_nv_error': Helper(r'''
local function _nv_error(line, english, romanian)
    error((_nv_ro and "Nirvana linia " or "Nirvana line ") .. line .. ": " .. (_nv_ro and romanian or english), 0)
end
'''.strip(), ('_nv_ro',)),
    '_nv_number': Helper(r'''
local function _nv_number(value, line, lower, upper)
    if type(value) ~= "number" or value ~= value or value < lower or value > upper then
        _nv_error(line, "Use a finite number between " .. lower .. " and " .. upper .. ".", "Folosește un număr finit între " .. lower .. " și " .. upper .. ".")
    end
    return value
end
'''.strip(), ('_nv_error',)),
    '_nv_check': Helper(r'''
local function _nv_check(value, kind, line)
    if type(value) ~= kind then
        _nv_error(line, "This value must be " .. kind .. "; check the variable and expression.", "Valoarea are tipul greșit; verifică variabila și expresia.")
    end
    if kind == "number" then return _nv_number(value, line, -1000000, 1000000) end
    if kind == "string" and #value > 4096 then
        _nv_error(line, "Text is longer than 4096 bytes. Use shorter text.", "Textul depășește 4096 de octeți. Folosește un text mai scurt.")
    end
    return value
end
'''.strip(), ('_nv_error', '_nv_number')),
    '_nv_integer': Helper(r'''
local function _nv_integer(value, line, lower, upper)
    value = _nv_number(value, line, lower, upper)
    if value % 1 ~= 0 then _nv_error(line, "Use a whole number here.", "Folosește un număr întreg aici.") end
    return value
end
'''.strip(), ('_nv_number', '_nv_error')),
    '_nv_stop': Helper(r'''
local function _nv_stop(first, last, line)
    _nv_integer(first, line, -1000000, 1000000)
    _nv_integer(last, line, -1000000, 1000000)
    if last - first >= 1000 then _nv_error(line, "Count through at most 1000 numbers.", "Numără cel mult 1000 de numere.") end
    return last
end
'''.strip(), ('_nv_integer', '_nv_error')),
    '_nv_calc': Helper(r'''
local function _nv_calc(op, a, b, line)
    if op == ".." then return _nv_check(_nv_check(a, "string", line) .. _nv_check(b, "string", line), "string", line) end
    _nv_number(a, line, -1000000, 1000000); _nv_number(b, line, -1000000, 1000000)
    if (op == "/" or op == "//" or op == "%") and b == 0 then
        _nv_error(line, "Cannot divide by zero. Change the value after the operator.", "Nu poți împărți la zero. Schimbă valoarea de după operator.")
    end
    local value
    if op == "+" then value = a + b elseif op == "-" then value = a - b
    elseif op == "*" then value = a * b elseif op == "/" then value = a / b
    elseif op == "//" then value = a // b elseif op == "%" then value = a % b
    elseif op == "^" then value = a ^ b else _nv_error(line, "Unsupported operator.", "Operator neacceptat.") end
    return _nv_number(value, line, -1000000, 1000000)
end
'''.strip(), ('_nv_check', '_nv_number', '_nv_error')),
    '_nv_budget_error': Helper(r'''
local function _nv_budget_error(line, english, romanian, maximum, setting, tip, sfat)
    _nv_error(line, english .. " (maximum " .. maximum .. "). " .. tip .. " Adjust " .. setting .. " only intentionally in resource configuration.",
        romanian .. " (maxim " .. maximum .. "). " .. sfat .. " Ajustează " .. setting .. " numai intenționat în configurația resurselor.")
end
'''.strip(), ('_nv_error',)),
    '_nv_step': Helper(r'''
local function _nv_step(ctx, line)
    ctx.steps += 1
    if ctx.steps > _nv_limits.loop_iterations then
        _nv_budget_error(line, "This run exceeded its loop iterations", "Execuția a depășit bugetul de repetări", _nv_limits.loop_iterations, "loop_iterations", "Make the condition become false or reduce repetitions.", "Fă condiția falsă sau redu repetările.")
    end
end
'''.strip(), ('_nv_limits', '_nv_budget_error')),
    '_nv_call': Helper(r'''
local function _nv_call(ctx, line)
    ctx.calls = (ctx.calls or 0) + 1
    if ctx.calls > _nv_limits.action_calls then
        _nv_budget_error(line, "This run exceeded " .. _nv_limits.action_calls .. " action calls", "Execuția a depășit bugetul de apeluri de acțiuni", _nv_limits.action_calls, "action_calls", "Reduce calls or repetitions.", "Redu apelurile sau repetările.")
    end
end
'''.strip(), ('_nv_limits', '_nv_budget_error')),
    '_nv_release': Helper(r'''
local function _nv_release(object)
    if _nv_owned[object] then _nv_owned[object] = nil; _nv_live_count -= 1 end
end
'''.strip(), ('_nv_owned', '_nv_live_count')),
    '_nv_create': Helper(r'''
local function _nv_create(ctx, class, line)
    if (ctx.created or 0) >= _nv_limits.creations then
        _nv_budget_error(line, "This run tried to create too many parts", "Execuția a încercat să creeze prea multe piese", _nv_limits.creations, "creations", "Reuse or create fewer parts.", "Reutilizează sau creează mai puține piese.")
    end
    local now = os.clock()
    _nv_tokens = math.min(_nv_limits.creation_burst, _nv_tokens + math.max(0, now - _nv_clock) * _nv_limits.creation_rate); _nv_clock = now
    if _nv_tokens < 1 then
        _nv_budget_error(line, "Parts are being created too quickly", "Piesele sunt create prea repede", _nv_limits.creation_rate, "creation_rate / creation_burst", "Add a wait or reuse parts; the script-wide burst is " .. _nv_limits.creation_burst .. ".", "Adaugă o așteptare sau reutilizează piesele; rezerva scriptului este " .. _nv_limits.creation_burst .. ".")
    end
    if _nv_live_count >= _nv_limits.live_parts then
        _nv_budget_error(line, "This script already owns too many live parts", "Scriptul are deja prea multe piese active", _nv_limits.live_parts, "live_parts", "Destroy unused parts before creating more.", "Distruge piesele nefolosite înainte de a crea altele.")
    end
    local object = Instance.new(class)
    _nv_tokens -= 1
    ctx.created = (ctx.created or 0) + 1
    _nv_owned[object] = true; _nv_live_count += 1
    if object.Destroying then object.Destroying:Connect(function() _nv_destroyed[object] = true; _nv_release(object) end) end
    return object
end
'''.strip(), ('_nv_limits', '_nv_budget_error', '_nv_rate', '_nv_owned', '_nv_live_count', '_nv_destroyed', '_nv_release')),
    '_nv_write': Helper(r'''
local function _nv_write(object, property, value, line)
    if not object then return end
    if typeof(object) ~= "Instance" then _nv_error(line, "The target is not a Roblox object.", "Ținta nu este un obiect Roblox.") end
    if _nv_destroyed[object] then
        warn((_nv_ro and "Nirvana linia " or "Nirvana line ") .. line .. (_nv_ro and ": obiectul a fost distrus; nu pot modifica " or ": the object was destroyed; cannot set ") .. property)
        return
    end
    local ok, message = pcall(function() object[property] = value end)
    if not ok then warn((_nv_ro and "Nirvana linia " or "Nirvana line ") .. line .. (_nv_ro and ": nu am putut modifica " or ": could not set ") .. property .. (_nv_ro and "; obiectul poate fi distrus sau valoarea respinsă: " or "; the object may be destroyed or the value rejected: ") .. tostring(message)) end
end
'''.strip(), ('_nv_error', '_nv_destroyed', '_nv_ro')),
    '_nv_property': Helper(r'''
local function _nv_property(object, property, value, line)
    if property == "Transparency" or property == "Reflectance" then value = _nv_number(value, line, 0, 1)
    elseif property == "CanCollide" or property == "CanTouch" or property == "CanQuery" or property == "CastShadow" or property == "Massless" then value = _nv_check(value, "boolean", line)
    elseif property ~= "Material" and property ~= "Size" and property ~= "Position" and property ~= "Color" then
        _nv_error(line, "Unsupported property: " .. property, "Proprietate neacceptată: " .. property)
    end
    _nv_write(object, property, value, line)
end
'''.strip(), ('_nv_number', '_nv_check', '_nv_error', '_nv_write')),
    '_nv_destroy': Helper(r'''
local function _nv_destroy(object, line)
    if not object then return end
    local ok, message = pcall(function() object:Destroy() end)
    if ok then _nv_destroyed[object] = true; _nv_release(object) end
    if not ok then warn((_nv_ro and "Nirvana linia " or "Nirvana line ") .. line .. (_nv_ro and ": nu am putut distruge obiectul: " or ": cannot destroy object: ") .. tostring(message)) end
end
'''.strip(), ('_nv_destroyed', '_nv_release', '_nv_ro')),
    '_nv_player_from_hit': Helper(r'''
local function _nv_player_from_hit(hit)
    if typeof(hit) ~= "Instance" or not hit:IsA("BasePart") then return nil end
    local node = hit.Parent
    while node and node ~= workspace do
        if node:IsA("Model") then
            local player = _nv_players:GetPlayerFromCharacter(node)
            if player and player.Parent == _nv_players and player.Character == node then
                local humanoid = node:FindFirstChildOfClass("Humanoid")
                if humanoid and humanoid.Health > 0 then return player, node, humanoid end
            end
        end
        node = node.Parent
    end
    return nil
end
'''.strip(), ('_nv_players',)),
    '_nv_live': Helper(r'''
local function _nv_live(ctx)
    return ctx.player and ctx.player.Parent == _nv_players
        and ctx.player.Character == ctx.character and ctx.character.Parent ~= nil
        and ctx.humanoid.Parent == ctx.character
        and ctx.character:FindFirstChildOfClass("Humanoid") == ctx.humanoid
        and ctx.humanoid.Health > 0
end
'''.strip(), ('_nv_players',)),
    '_nv_damage': Helper(r'''
local function _nv_damage(ctx, amount, line)
    amount = _nv_number(amount, line, 0, 1000000)
    if _nv_live(ctx) then ctx.humanoid:TakeDamage(amount) end
end
'''.strip(), ('_nv_number', '_nv_live')),
    '_nv_heal': Helper(r'''
local function _nv_heal(ctx, amount, line)
    amount = _nv_number(amount, line, 0, 1000000)
    if _nv_live(ctx) then ctx.humanoid.Health = math.min(ctx.humanoid.MaxHealth, ctx.humanoid.Health + amount) end
end
'''.strip(), ('_nv_number', '_nv_live')),
}


def select_helpers(roots, *, language="en", limits=None, helpers=None):
    """Return the transitive closure in dependency order; reject broken registries.

    Roots are recorded by the IR emitter, never inferred from user strings.
    Dynamic language/limit declarations participate in the same graph.
    """
    settings = resource_limits(limits)
    registry = dict(HELPERS if helpers is None else helpers)
    if helpers is None:
        from .m3_runtime import HELPERS as M3_HELPERS
        registry.update(M3_HELPERS)
        from .collection_runtime import HELPERS as COLLECTION_HELPERS
        registry.update(COLLECTION_HELPERS)
    registry["_nv_ro"] = Helper("local _nv_ro = " + ("true" if language == "ro" else "false"))
    registry["_nv_limits"] = Helper("local _nv_limits = {" + ", ".join(f"{k} = {v}" for k, v in asdict(settings).items()) + "}")
    selected, visiting, ordered = set(), set(), []

    def visit(name):
        if name in selected:
            return
        if name in visiting:
            raise ValueError(f"Runtime helper dependency cycle: {name}")
        if name not in registry:
            raise ValueError(f"Unknown runtime helper: {name}")
        visiting.add(name)
        helper = registry[name]
        for dependency in helper.dependencies:
            visit(dependency)
        visiting.remove(name)
        selected.add(name)
        ordered.append((name, helper.source))

    for name in sorted(roots):
        visit(name)
    return tuple(ordered)

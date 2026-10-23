"""Bounded native Luau tables and calls, selected through the helper graph."""
from .roblox_runtime import Helper

HELPERS={
 '_nv_finalize':Helper('local function _nv_finalize(object, line)\n    if object and not _nv_destroyed[object] then _nv_write(object, "Parent", workspace, line) end\nend',('_nv_destroyed','_nv_write')),
 '_nv_refs':Helper('local _nv_refs = setmetatable({}, {__mode = "k"})'),
 '_nv_ref':Helper(r'''
local function _nv_ref(object, class, line)
    if typeof(object) ~= "Instance" or _nv_destroyed[object] or object.ClassName ~= class then _nv_error(line, "Object reference is unavailable.", "Referința obiectului nu este disponibilă.") end
    _nv_refs[object] = true
    return object
end
'''.strip(),('_nv_refs','_nv_destroyed','_nv_error')),
 '_nv_method':Helper(r'''
local function _nv_method(ctx, object, name, arguments, line)
    _nv_call(ctx, line)
    if not _nv_refs[object] or _nv_destroyed[object] then _nv_error(line, "Method target is unavailable.", "Ținta metodei nu este disponibilă.") end
    if name == "Destroy" then
        if object:IsA("Workspace") or object:IsA("Players") or object:IsA("ReplicatedStorage") or object:IsA("ServerStorage") then _nv_error(line, "Cannot destroy a service.", "Nu poți distruge un serviciu.") end
        _nv_destroy(object, line); return nil
    elseif name == "IsA" then return object:IsA(_nv_check(arguments[1], "string", line))
    elseif name == "GetFullName" then return _nv_check(object:GetFullName(), "string", line) end
    _nv_error(line, "Unsupported method.", "Metodă neacceptată.")
end
'''.strip(),('_nv_call','_nv_refs','_nv_destroyed','_nv_error','_nv_destroy','_nv_check')),
 '_nv_native':Helper(r'''
local function _nv_native(ctx, name, args, line)
    _nv_call(ctx, line)
    if string.sub(name, 1, 5) == "math_" then
        for _, value in ipairs(args) do _nv_check(value, "number", line) end
        local value
        if name == "math_abs" then value = math.abs(args[1]) elseif name == "math_floor" then value = math.floor(args[1])
        elseif name == "math_min" then value = math.min(args[1], args[2]) elseif name == "math_max" then value = math.max(args[1], args[2])
        elseif name == "math_clamp" then
            if args[2] > args[3] then _nv_error(line, "Clamp lower bound exceeds upper bound.", "Limita inferioară depășește limita superioară.") end
            value = math.clamp(args[1], args[2], args[3])
        else _nv_error(line, "Unsupported math function.", "Funcție matematică neacceptată.") end
        return _nv_check(value, "number", line)
    elseif string.sub(name, 1, 7) == "string_" then
        local value = _nv_check(args[1], "string", line)
        if name == "string_upper" then return _nv_check(string.upper(value), "string", line)
        elseif name == "string_lower" then return _nv_check(string.lower(value), "string", line)
        elseif name == "string_length" then return #value
        elseif name == "string_sub" then return string.sub(value, _nv_integer(args[2], line, -4096, 4096), _nv_integer(args[3], line, -4096, 4096)) end
    elseif name == "vector3" then
        return Vector3.new(_nv_check(args[1], "number", line), _nv_check(args[2], "number", line), _nv_check(args[3], "number", line))
    elseif name == "rgb" then
        return Color3.fromRGB(_nv_integer(args[1], line, 0, 255), _nv_integer(args[2], line, 0, 255), _nv_integer(args[3], line, 0, 255))
    elseif name == "material" then
        local word = _nv_check(args[1], "string", line)
        for _, choice in ipairs({"Plastic","SmoothPlastic","Neon","Wood","Metal","Glass","Concrete","Brick","Grass","Ice","Slate","Sand"}) do if word == choice then return Enum.Material[choice] end end
    end
    _nv_error(line, "Unsupported library function or enum value.", "Funcție de bibliotecă sau valoare enum neacceptată.")
end
'''.strip(),('_nv_call','_nv_check','_nv_error','_nv_integer')),
 '_nv_vector_property':Helper(r'''
local function _nv_vector_property(object, property, value, line)
    if typeof(value) ~= "Vector3" then _nv_error(line, "Expected Vector3.", "Se aștepta Vector3.") end
    local lower, upper = -1000000, 1000000
    if property == "Size" then lower, upper = 0.001, 2048 end
    _nv_number(value.X, line, lower, upper); _nv_number(value.Y, line, lower, upper); _nv_number(value.Z, line, lower, upper)
    _nv_write(object, property, value, line)
end
'''.strip(),('_nv_error','_nv_number','_nv_write')),
 '_nv_material':Helper(r'''
local function _nv_material(value, line)
    for _, name in ipairs({"Plastic","SmoothPlastic","Neon","Wood","Metal","Glass","Concrete","Brick","Grass","Ice","Slate","Sand"}) do
        if value == Enum.Material[name] then return value end
    end
    _nv_error(line, "Use a supported Roblox Material, not a surface type.", "Folosește un material Roblox acceptat, nu un tip de suprafață.")
end
'''.strip(),('_nv_error',)),
 '_nv_read':Helper(r'''
local function _nv_read(object, class, property, kind, line)
    if not object or _nv_destroyed[object] or object.ClassName ~= class then _nv_error(line, "Cannot read this unavailable/incompatible object.", "Nu pot citi obiectul indisponibil sau incompatibil.") end
    local ok, value = pcall(function() return object[property] end)
    if not ok then _nv_error(line, "Property read failed: " .. property, "Citirea proprietății a eșuat: " .. property) end
    return _nv_guard(value, kind, line)
end
'''.strip(),('_nv_destroyed','_nv_error','_nv_guard')),
 '_nv_cooldowns':Helper('local _nv_cooldowns = setmetatable({}, {__mode = "k"})'),
 '_nv_cooldown':Helper(r'''
local function _nv_cooldown(prompt)
    local value = _nv_cooldowns[prompt]
    return value == nil and 1 or value
end
'''.strip(),('_nv_cooldowns',)),
 '_nv_set_cooldown':Helper(r'''
local function _nv_set_cooldown(prompt, seconds, line)
    seconds = _nv_number(seconds, line, 0, 3600)
    if prompt and not _nv_destroyed[prompt] then _nv_cooldowns[prompt] = seconds end
end
'''.strip(),('_nv_cooldowns','_nv_number','_nv_destroyed')),
 '_nv_pending':Helper('local _nv_pending = 0'),
 '_nv_delay':Helper(r'''
local function _nv_delay(ctx, seconds, callback, line)
    seconds = _nv_number(seconds, line, 0, 3600)
    ctx.scheduled = (ctx.scheduled or 0) + 1
    if ctx.scheduled > 128 or _nv_pending >= 256 then _nv_error(line, "Scheduling budget exceeded (128 per invocation, 256 pending).", "Bugetul de programări a fost depășit (128 pe execuție, 256 în așteptare).") end
    _nv_pending += 1
    task.delay(seconds, function()
        local ok, message = xpcall(callback, debug.traceback)
        _nv_pending -= 1
        if not ok then warn(message) end
    end)
end
'''.strip(),('_nv_pending','_nv_number','_nv_error')),
 '_nv_collections':Helper('local _nv_collections = setmetatable({}, {__mode = "k"})\nlocal _nv_collection_total = 0'),
 '_nv_functions':Helper('local _nv_functions = {}'),
 '_nv_guard':Helper(r'''
local function _nv_guard(value, kind, line)
    if string.sub(kind, 1, 9) == "instance:" then
        if not _nv_refs[value] or _nv_destroyed[value] or value.ClassName ~= string.sub(kind, 10) then _nv_error(line, "Expected a compatible object reference.", "Se aștepta o referință compatibilă.") end
        return value
    end
    if kind == "material" then return _nv_material(value, line) end
    if kind == "key" then
        for code = 65, 90 do if value == Enum.KeyCode[string.char(code)] then return value end end
        _nv_error(line, "Expected a keyboard key A to Z.", "Se aștepta o tastă de la A la Z.")
    end
    if kind == "color" or kind == "vector" then
        if typeof(value) ~= (kind == "color" and "Color3" or "Vector3") then _nv_error(line, "Expected a Roblox " .. kind .. " value.", "Valoarea Roblox are tipul greșit.") end
        return value
    end
    if kind == "nil" then
        if value ~= nil then _nv_error(line, "Expected nil.", "Se aștepta nil.") end
        return value
    end
    local meta = type(value) == "table" and _nv_collections[value]
    if kind == "list" or kind == "dictionary" then
        if not meta or meta.kind ~= kind then _nv_error(line, "Expected a " .. kind .. ".", "Colecția are tipul greșit.") end
    elseif kind == "value" then
        if meta then return value end
        if value == nil then return nil end
        if typeof(value) == "Color3" or typeof(value) == "Vector3" or _nv_refs[value] then return value end
        if typeof(value) == "EnumItem" then
            if value.EnumType == Enum.KeyCode then return _nv_guard(value, "key", line) end
            return _nv_material(value, line)
        end
        if type(value) ~= "number" and type(value) ~= "string" and type(value) ~= "boolean" then _nv_error(line, "Unsupported value type.", "Tip de valoare neacceptat.") end
        return _nv_check(value, type(value), line)
    else return _nv_check(value, kind, line) end
    return value
end
'''.strip(),('_nv_collections','_nv_error','_nv_check','_nv_material','_nv_refs','_nv_destroyed')),
 '_nv_collection_new':Helper(r'''
local function _nv_collection_new(ctx, kind, entries, line)
    _nv_step(ctx, line)
    ctx.collections = (ctx.collections or 0) + 1
    if ctx.collections > 128 or _nv_collection_total >= 4096 then
        _nv_error(line, "Collection allocation budget exceeded (128 per invocation, 4096 per script).", "Bugetul de colecții a fost depășit (128 pe execuție, 4096 pe script).")
    end
    local size = entries.n or #entries
    if size > 256 then _nv_error(line, "Use at most 256 entries.", "Folosește cel mult 256 de elemente.") end
    local result, count = {}, 0
    for i = 1, size do
        local entry = entries[i]
        local key, value = i, entry
        if kind == "dictionary" then key, value = _nv_check(entry[1], "string", line), entry[2] end
        if value == nil then _nv_error(line, "Collections cannot store nil; remove the entry explicitly.", "Colecțiile nu pot stoca nil; elimină explicit elementul.") end
        _nv_guard(value, "value", line)
        if result[key] ~= nil then _nv_error(line, "Duplicate dictionary key.", "Cheie duplicată în dicționar.") end
        result[key] = value; count += 1
    end
    _nv_collections[result] = {kind = kind, count = count, version = 0}
    _nv_collection_total += 1
    return result
end
'''.strip(),('_nv_step','_nv_collections','_nv_error','_nv_check','_nv_guard')),
 '_nv_index':Helper(r'''
local function _nv_index(ctx, collection, key, line)
    _nv_step(ctx, line)
    local meta = _nv_collections[collection]
    if not meta then _nv_error(line, "Index a list or dictionary.", "Indexează o listă sau un dicționar.") end
    if meta.kind == "list" then key = _nv_integer(key, line, 1, meta.count)
    else key = _nv_check(key, "string", line) end
    if collection[key] == nil then _nv_error(line, "Missing dictionary key.", "Cheia lipsește din dicționar.") end
    return collection[key]
end
'''.strip(),('_nv_step','_nv_collections','_nv_integer','_nv_check','_nv_error')),
 '_nv_length':Helper(r'''
local function _nv_length(ctx, collection, line)
    _nv_step(ctx, line)
    if type(collection) == "string" then return #_nv_check(collection, "string", line) end
    local meta = _nv_collections[collection]
    if not meta then _nv_error(line, "Read the length of a collection or text.", "Citește lungimea unei colecții sau a unui text.") end
    return meta.count
end
'''.strip(),('_nv_step','_nv_collections','_nv_check','_nv_error')),
 '_nv_no_cycle':Helper(r'''
local function _nv_no_cycle(ctx, value, target, line, depth, seen)
    if type(value) ~= "table" then return end
    _nv_step(ctx, line)
    if value == target or depth > 16 then _nv_error(line, "Cyclic or too deeply nested collection.", "Colecție ciclică sau prea adânc imbricată.") end
    if seen[value] then return end
    seen[value] = true
    for _, child in pairs(value) do _nv_no_cycle(ctx, child, target, line, depth + 1, seen) end
end
'''.strip(),('_nv_step','_nv_error')),
 '_nv_collection_edit':Helper(r'''
local function _nv_collection_edit(ctx, op, collection, key, value, line)
    _nv_step(ctx, line)
    local meta = _nv_collections[collection]
    if not meta then _nv_error(line, "Modify a list or dictionary.", "Modifică o listă sau un dicționar.") end
    if op == "append" then key = meta.count + 1 end
    if meta.kind == "list" then
        key = _nv_integer(key, line, 1, meta.count + ((op == "insert" or op == "append") and 1 or 0))
    else
        key = _nv_check(key, "string", line)
        if op == "insert" or op == "append" then _nv_error(line, "Append/insert require a list.", "Adăugarea și inserarea necesită o listă.") end
    end
    if op == "remove" then
        if collection[key] == nil then _nv_error(line, "Cannot remove a missing key.", "Nu poți elimina o cheie lipsă.") end
        if meta.kind == "list" then table.remove(collection, key) else collection[key] = nil end
        meta.count -= 1
    else
        if value == nil then _nv_error(line, "Use remove instead of storing nil.", "Folosește eliminarea în loc să stochezi nil.") end
        _nv_guard(value, "value", line)
        _nv_no_cycle(ctx, value, collection, line, 0, {})
        if op == "increase" or op == "decrease" then
            local before = _nv_check(_nv_index(ctx, collection, key, line), "number", line)
            local amount = _nv_number(value, line, 0, 1000000)
            value = _nv_number(before + (op == "increase" and amount or -amount), line, -1000000, 1000000)
        end
        local adding = collection[key] == nil or op == "insert" or op == "append"
        if adding and meta.count >= 256 then _nv_error(line, "Collection entry budget exceeded (256).", "Bugetul de elemente a fost depășit (256).") end
        if op == "insert" then table.insert(collection, key, value) else collection[key] = value end
        if adding then meta.count += 1 end
    end
    meta.version += 1
end
'''.strip(),('_nv_step','_nv_collections','_nv_integer','_nv_check','_nv_error','_nv_guard','_nv_no_cycle','_nv_index','_nv_number')),
 '_nv_snapshot':Helper(r'''
local function _nv_snapshot(ctx, collection, line)
    _nv_step(ctx, line)
    local meta = _nv_collections[collection]
    if not meta then _nv_error(line, "Iterate a list or dictionary.", "Parcurge o listă sau un dicționar.") end
    ctx.collections = (ctx.collections or 0) + 1
    if ctx.collections > 128 then _nv_error(line, "Snapshot allocation budget exceeded.", "Bugetul de copii pentru parcurgere a fost depășit.") end
    local entries = {}
    if meta.kind == "list" then
        for key = 1, meta.count do table.insert(entries, {key, collection[key]}) end
    else for key, value in pairs(collection) do table.insert(entries, {key, value}) end end
    return entries
end
'''.strip(),('_nv_step','_nv_collections','_nv_error')),
 '_nv_invoke':Helper(r'''
local function _nv_invoke(ctx, fn, line, ...)
    _nv_call(ctx, line)
    if (ctx.depth or 0) >= 32 then _nv_error(line, "Function recursion exceeds 32 calls.", "Recursivitatea depășește 32 de apeluri.") end
    ctx.depth = (ctx.depth or 0) + 1
    local ok, result = pcall(fn, ctx, ...)
    ctx.depth -= 1
    if not ok then error(result, 0) end
    return result
end
'''.strip(),('_nv_call','_nv_error')),
}

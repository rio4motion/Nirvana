"""Lexical block validation. No Luau or Roblox API code belongs here."""
from . import ir
from .diagnostics import Diagnostic, NirvanaError
from .language_pack import NUMBER, normalize
from .limits import MAX_PARTS
from .parser import Block
from .references import resolve, is_part_form
from .semantics import valid_name, property_problem
from .m2_pack import EVENTS
from .values import parse_value, kind
from .instances import CLASSES, CONTAINERS, can_parent


def needs_player(body):
    return any(isinstance(op, (ir.PlayerAction,ir.StatWrite)) or isinstance(op,ir.Remember) and isinstance(op.value,ir.StatRead) or isinstance(op, ir.Call) and op.requires_player or
               hasattr(op,'body') and (needs_player(op.body) or isinstance(op, ir.If) and needs_player(op.alternative)) for op in body)


class Validator:
    def __init__(self, pack, limits=None):
        self.pack = pack
        from .resource_config import resource_limits
        self.limits=resource_limits(limits)
        self.ids, self.names, self.variables, self.actions = [], {}, {}, {}
        self.object_count = self.variable_count = 0
        self.retired = set()
        self.classes = {}
        self.prompts, self.event_bindings = {}, set()
        self.stats = {}
        self.functions={}
        self.current_function=None

    def fail(self, key, instruction, **values):
        from .expansion_pack import MESSAGES as EXPANSION_MESSAGES
        if key in EXPANSION_MESSAGES and key not in self.pack.diagnostics:
            key,values='expression',{}
        if self.pack.id == "ro":
            types = {"number":"număr", "string":"text", "boolean":"adevărat/fals", "number or string":"număr sau text"}
            values = {k:types.get(v,v) if isinstance(v,str) else v for k,v in values.items()}
        hint = self.pack.message("reference_help", examples=self.pack.render["reference"].format(index=1)) if key in {"unknown_reference", "ambiguous_reference"} else ""
        message=self.pack.message(key,**values) if key in self.pack.diagnostics else None
        if key=='resource_limit' and message is None:
            message=(f"Această execuție depășește {values['limit']} de creări. Reutilizează piesele sau ajustează explicit creations." if self.pack.id=='ro' else f"This invocation exceeds {values['limit']} creations. Reuse parts or adjust creations explicitly.")
        if message is None: message=self.pack.message(key,**values)
        start=end=None
        if key in {'instance_class','prompt_target'}:
            tokens=instruction.values.get('class' if key=='instance_class' else 'reference',())
            if tokens: start,end=tokens[0].start,tokens[-1].end
        elif key in {'instance_property','property_name','property_value','prompt_key_value','stat_unknown'}:
            from .parser import words
            field='property' if 'property' in instruction.values else 'key' if key=='prompt_key_value' else 'name'
            text=instruction.values.get(field)
            expression=instruction.values.get('value',())
            boundary=expression[0].start if isinstance(expression,tuple) and expression else len(instruction.source)+1
            tokens=[w for w in words(instruction.source) if w.text==text and w.end<=boundary]
            if tokens: start,end=tokens[-1].start,tokens[-1].end
        raise NirvanaError(Diagnostic(key, instruction.line, instruction.source, message, self.pack.message("understood", text=self.pack.message("action_" + instruction.op)), hint,start=start,end=end))

    def name(self, name, instruction):
        reserved = {self.pack.key(word) for phrase in self.pack.logic["operators"] for word in phrase.split()} | {self.pack.key(word) for word in self.pack.logic.get("booleans",{})}
        nil_word=self.pack.logic.get('syntax',{}).get('nil')
        if nil_word:reserved.add(self.pack.key(nil_word))
        if not name.isidentifier() or len(name) > 64 or self.pack.key(name) in reserved:
            self.fail("variable_name", instruction)
        return normalize(name)

    def variable(self, name, instruction):
        key = normalize(name)
        if key not in self.variables:
            self.fail("unknown_variable", instruction, name=name)
        return self.variables[key]

    def new_variable(self, name, instruction, value_kind="number"):
        self.name(name, instruction)
        self.variable_count += 1
        if self.variable_count > 32:
            self.fail("declaration_limit", instruction)
        return ir.Variable(f"v{self.variable_count}", name, value_kind)

    def invoke(self, name, arguments, instruction, call_groups=None):
        """One signature/type check for expression and statement calls."""
        function=self.functions.get(normalize(name))
        if function is None:
            if call_groups is not None:
                from .function_calls import unknown
                unknown(self,instruction,arguments)
            from .interop import invoke as native_invoke
            native=native_invoke(self,name,arguments,instruction)
            if native is not None:return native
            self.fail('function_unknown',instruction,name=name)
        if len(arguments)!=len(function.parameters):
            if call_groups is not None:
                from .function_calls import arity
                arity(self,instruction,function,call_groups)
            self.fail('function_arguments',instruction,name=name)
        checked=[]
        for index,(argument,parameter) in enumerate(zip(arguments,function.parameters)):
            if kind(argument)=='value' and parameter.kind!='value':argument=ir.Checked(argument,parameter.kind)
            elif parameter.kind!='value' and kind(argument)!=parameter.kind:
                if call_groups is not None:
                    from .function_calls import fail,type_name
                    fail(self.pack,instruction,'function_call_type',call_groups[index],name=function.name,parameter=parameter.name,expected=type_name(self.pack,parameter.kind),actual=type_name(self.pack,kind(argument)))
                self.fail('type_mismatch',instruction,expected=parameter.kind,actual=kind(argument))
            checked.append(argument)
        return ir.Invoke(function.id,tuple(checked),function.kind)

    def value(self, tokens, instruction, expected=None, predicate=False):
        def fail(key, **values):
            self.fail("condition" if predicate and key == "expression" else key, instruction, **values)
        if expected=='color' and len(tokens)==1 and not tokens[0].quoted and normalize(tokens[0].text) not in self.variables:
            color=next((v for word,v in self.pack.vocabulary['colors'].items() if self.pack.key(word)==self.pack.key(tokens[0].text)),None)
            if color is not None:return ir.Literal(tuple(color),'color')
        if expected=='material' and len(tokens)==1 and not tokens[0].quoted and normalize(tokens[0].text) not in self.variables:
            material=next((v for word,v in self.pack.vocabulary.get('materials',{}).items() if self.pack.key(word)==self.pack.key(tokens[0].text)),None)
            if material is not None:return ir.Literal(material,'material')
        invoke=lambda name,arguments:self.invoke(name,arguments,instruction)
        def read_property(name,prop):
            from .parser import Word
            targets=self.targets({'reference':(Word(name,True),)},instruction)
            if len(targets)!=1:self.fail('property_read',instruction)
            self.supported(targets,prop,instruction)
            return ir.PropertyRead(targets[0],prop,CLASSES[self.classes[targets[0]]][prop].kind)
        result = parse_value(tokens, self.pack, lambda name:self.variable(name,instruction), fail,invoke,read_property)
        if expected and kind(result)=='value' and expected!='value':result=ir.Checked(result,expected)
        if expected and expected != "value" and kind(result) != expected:
            if predicate:
                self.fail("condition", instruction)
            self.fail("type_mismatch", instruction, expected=expected, actual=kind(result))
        return result

    def operand(self, tokens, instruction):
        return self.value(tokens, instruction, "number")

    def bounded(self, tokens, instruction, key, maximum):
        value = self.operand(tokens, instruction)
        if isinstance(value, ir.Number) and not 0 <= value.value <= maximum:
            self.fail(key, instruction)
        return value

    def targets(self, values, instruction):
        # Numbered/all/single Part forms keep their historical meaning.
        reference = values["reference"]
        ids = [id_ for id_ in self.ids if self.classes[id_] == 'Part'] if is_part_form(reference,self.pack) else self.ids
        return resolve(reference, ids, self.names, self.pack, instruction, self.fail, self.retired)

    def instance_class(self, tokens, instruction):
        text = ' '.join(w.text for w in tokens)
        aliases = self.pack.vocabulary.get('classes', {})
        result = next((v for k,v in aliases.items() if self.pack.key(k) == self.pack.key(text)), None)
        if result is None:
            result = next((c for c in CLASSES if c.casefold() == text.casefold()), None)
        if result is None: self.fail('instance_class', instruction, name=text)
        return result

    def supported(self, ids, prop, instruction):
        for id_ in ids:
            if prop != 'Parent' and prop not in CLASSES[self.classes[id_]]:
                self.fail('instance_property', instruction, name=prop, **{'class':self.classes[id_]})

    def container(self, tokens, instruction):
        text = ' '.join(w.text for w in tokens)
        if not any(w.quoted for w in tokens) and text.casefold() in CONTAINERS:
            return text.casefold(), CONTAINERS[text.casefold()]
        ids = self.targets({'reference':tokens},instruction)
        if len(ids) != 1: self.fail('instance_container',instruction)
        return ids[0], self.classes[ids[0]]

    def allocate(self, class_, instruction):
        self.object_count += 1
        if self.object_count > MAX_PARTS: self.fail('quantity', instruction)
        id_ = f'obj{self.object_count}'
        self.ids.append(id_)
        self.classes[id_] = class_
        return id_

    def validate(self, instructions):
        program = ir.Program(self.walk(instructions), self.pack.id, self.limits)
        from .resources import excessive_creation
        line = excessive_creation(program.operations,self.limits.creations)
        if line:
            def find(nodes):
                for node in nodes:
                    instruction = node.instruction if isinstance(node, Block) else node
                    if instruction.line == line:
                        return instruction
                    if isinstance(node, Block):
                        found = find(node.body) or find(node.alternative)
                        if found:
                            return found
            self.fail("resource_limit", find(instructions), limit=self.limits.creations)
        return program

    def walk(self, instructions, depth=0, context=None, parameter=None, loops=0):
        saved = self.ids, self.names, self.variables, self.retired, self.prompts
        self.ids, self.names, self.variables, self.retired = list(self.ids), dict(self.names), dict(self.variables), set(self.retired)
        self.prompts = dict(self.prompts)
        declared = set()
        if parameter:
            for param in parameter if isinstance(parameter,tuple) else (parameter,):
                self.variables[normalize(param.name)] = param
                declared.add(normalize(param.name))
        output, created, unparented, placed = [], [], set(), set()
        terminated = False
        for node in instructions:
            instruction = node.instruction if isinstance(node, Block) else node
            op, values, line = instruction.op, instruction.values, instruction.line
            if terminated:
                self.fail("unreachable",instruction)
            from .expansion_semantics import handle
            extension=handle(self,node,depth,context,loops,declared)
            if extension is not None:
                added,terminated=extension;output.extend(added);continue
            if isinstance(node, Block):
                if op == "if":
                    expr = self.value(values["condition"], instruction, "boolean", predicate=True)
                    output.append(ir.If(expr, self.walk(node.body, depth + 1, context, loops=loops), self.walk(node.alternative, depth + 1, context, loops=loops), line))
                elif op == "repeat":
                    count = self.operand(values["count"], instruction)
                    if isinstance(count,ir.Number) and (not 0 <= count.value <= 1000 or count.value != int(count.value)):
                        self.fail("repeat_limit", instruction)
                    output.append(ir.Repeat(int(count.value) if isinstance(count,ir.Number) else count, self.walk(node.body, depth + 1, context, loops=loops+1), line))
                elif op == "while":
                    expr = self.value(values["condition"], instruction, "boolean", predicate=True)
                    output.append(ir.While(expr,self.walk(node.body,depth+1,context,loops=loops+1),line))
                elif op == "count":
                    start, stop = self.operand(values["start"],instruction), self.operand(values["stop"],instruction)
                    for bound in (start,stop):
                        if isinstance(bound,ir.Number) and bound.value != int(bound.value):
                            self.fail("repeat_limit",instruction)
                    if isinstance(start,ir.Number) and isinstance(stop,ir.Number) and stop.value-start.value >= 1000:
                        self.fail("repeat_limit",instruction)
                    counter = self.new_variable(values["name"],instruction)
                    output.append(ir.Count(counter,start,stop,self.walk(node.body,depth+1,context,counter,loops+1),line))
                elif op in EVENTS:
                    if depth:
                        self.fail("scope", instruction)
                    event_kind, supplies_player = EVENTS[op]
                    targets = self.targets(values,instruction)
                    if op in {'interact','hold_start','hold_stop'}:
                        targets = self.prompt_targets(targets,instruction)
                        for id_ in targets:
                            if (id_,op) in self.event_bindings: self.fail('event_duplicate',instruction)
                            self.event_bindings.add((id_,op))
                    else: self.supported(targets,'Position',instruction)
                    output.append(ir.Event(event_kind, targets, self.walk(node.body, depth + 1, "event" if supplies_player else None), line))
                else:
                    if depth:
                        self.fail("scope", instruction)
                    key = self.name(values["name"], instruction)
                    if key in self.actions or len(self.actions) >= 16:
                        self.fail("declaration_limit", instruction)
                    param = self.new_variable(values["parameter"], instruction) if "parameter" in values else None
                    body = self.walk(node.body, depth + 1, "action", param)
                    action = ir.Action(f"a{len(self.actions) + 1}", values["name"], param, body, needs_player(body), line)
                    self.actions[key] = action
                    output.append(action)
                continue
            if op == "remember":
                key = self.name(values["name"], instruction)
                if key in declared:
                    self.fail("duplicate_variable", instruction, name=values["name"])
                value = self.value(values["value"], instruction)
                var = self.new_variable(values["name"], instruction, kind(value))
                self.variables[key] = var
                declared.add(key)
                output.append(ir.Remember(var, value, line))
            elif op in {"increase", "decrease"}:
                var = self.variable(values["name"], instruction)
                if op=='increase' and var.kind=='list':
                    value=self.value(values['amount'],instruction)
                    if kind(value)=='nil':self.fail('collection_nil',instruction)
                    output.append(ir.CollectionEdit('append',var,value=value,line=line));continue
                if var.kind != "number":
                    self.fail("type_mismatch",instruction,expected="number",actual=var.kind)
                output.append(ir.Change(var, self.bounded(values["amount"], instruction, "amount_limit", 1_000_000), 1 if op == "increase" else -1, line))
            elif op == "assign":
                var = self.variable(values["name"],instruction)
                output.append(ir.Assign(var,self.value(values["value"],instruction,var.kind),line))
            elif op == "show":
                output.append(ir.Show(self.value(values["value"],instruction),line))
            elif op in {"break","continue"}:
                if not loops:
                    self.fail("loop_scope",instruction)
                output.append(ir.LoopControl(op,line))
                terminated = True
            elif op in {"property","prompt_property"}:
                targets = self.targets(values,instruction)
                if op == 'prompt_property': targets = self.prompt_targets(targets,instruction)
                prop = next((v for k,v in self.pack.vocabulary.get("properties",{}).items() if self.pack.key(k)==self.pack.key(values["property"])),None)
                if prop is None:
                    self.fail("property_name",instruction,name=values["property"])
                self.supported(targets,prop,instruction)
                spec = CLASSES[self.classes[targets[0]]][prop]
                if any(CLASSES[self.classes[id_]][prop] != spec for id_ in targets):
                    self.fail('instance_value',instruction,name=prop)
                if prop == "Material":
                    words = values["value"]
                    material = next((v for k,v in self.pack.vocabulary.get("materials",{}).items() if self.pack.key(k)==self.pack.key(words[0].text)),None) if len(words)==1 and not words[0].quoted else None
                    if material is None:
                        if len(words)==1 and normalize(words[0].text) not in self.variables:self.fail("property_value",instruction,name=values["property"])
                        value=self.value(words,instruction,'material')
                    else:value = ir.Literal(material,"material")
                elif spec.kind == 'key':
                    key = values['value']
                    if len(key) != 1 or key[0].quoted or len(key[0].text.upper())!=1 or not 'A'<=key[0].text.upper()<='Z': self.fail('prompt_key_value',instruction)
                    value = ir.Literal(key[0].text.upper(),'key')
                else:
                    value = self.value(values["value"],instruction,spec.kind)
                    if isinstance(value,ir.Number) and (not spec.lower <= value.value <= spec.upper or spec.integer and value.value % 1 != 0):
                        self.fail("property_value",instruction,name=values["property"])
                    if prop == 'Name' and isinstance(value,ir.Literal) and not valid_name(value.value): self.fail('name',instruction)
                output.append(ir.DynamicProperty(targets,prop,value,line))
                if prop == 'Name':
                    if not isinstance(value,ir.Literal): self.fail('instance_value',instruction,name=prop)
                    self.names.update(dict.fromkeys(targets,value.value))
            elif op == "wait":
                output.append(ir.Wait(self.bounded(values["seconds"], instruction, "wait_limit", 3600), line))
            elif op in {"damage", "heal"}:
                if not context:
                    self.fail("player_scope", instruction)
                output.append(ir.PlayerAction(op, self.bounded(values["amount"], instruction, "amount_limit", 1_000_000), line))
            elif op == "call":
                action = self.actions.get(normalize(values["name"]))
                if action is None:
                    self.fail("unknown_action", instruction, name=values["name"])
                if bool(action.parameter) != ("amount" in values):
                    self.fail("arguments", instruction, name=values["name"])
                if action.requires_player and not context:
                    self.fail("player_scope", instruction)
                amount = self.operand(values["amount"], instruction) if "amount" in values else None
                output.append(ir.Call(action.id, amount, action.requires_player, line))
            elif op == "destroy":
                targets = self.targets(values,instruction)
                output.append(ir.Destroy(targets, line))
                self.retired.update(targets)
            elif op in {'stat','number_stat'}:
                initial = self.value(values['value'],instruction,'number')
                if depth or not valid_name(values['name']) or values['name'] in self.stats or len(self.stats)>=16 or not isinstance(initial,ir.Number): self.fail('stat_definition',instruction)
                if op == 'stat' and initial.value % 1 != 0: self.fail('stat_definition',instruction)
                stat = ir.StatDefinition(values['name'],initial.value,op == 'stat',line)
                self.stats[stat.name] = stat
                output.append(stat)
            elif op in {'stat_set','stat_increase','stat_decrease','stat_reset','stat_read'}:
                if not context: self.fail('player_scope',instruction)
                stat = self.stats.get(values['name'])
                if stat is None: self.fail('stat_unknown',instruction,name=values['name'])
                if op == 'stat_read':
                    key=self.name(values['alias'],instruction)
                    if key in declared: self.fail('duplicate_variable',instruction,name=values['alias'])
                    var=self.new_variable(values['alias'],instruction)
                    self.variables[key]=var;declared.add(key)
                    output.append(ir.Remember(var,ir.StatRead(stat.name),line))
                else:
                    value = self.value(values.get('value',values.get('amount',())),instruction,'number') if op!='stat_reset' else None
                    if isinstance(value,ir.Number) and (stat.integer and value.value%1!=0 or op in {'stat_increase','stat_decrease'} and value.value<0): self.fail('stat_definition',instruction)
                    output.append(ir.StatWrite(stat.name,op[5:],value,line))
            elif op == 'instance':
                class_ = self.instance_class(values['class'],instruction)
                if not valid_name(values['name']): self.fail('name',instruction)
                id_ = self.allocate(class_,instruction)
                self.names[id_] = values['name']
                output.extend((ir.Create(id_,class_,line),ir.SetProperty((id_,),'Name',values['name'],line)))
                if class_ != 'ProximityPrompt': created.append((id_,line))
            elif op == 'prompt':
                targets = self.targets(values,instruction)
                for target in targets:
                    if self.classes[target] != 'Part': self.fail('prompt_target',instruction)
                    if target in self.prompts: self.fail('prompt_duplicate',instruction)
                    id_ = self.allocate('ProximityPrompt',instruction)
                    self.prompts[target] = id_
                    output.extend((ir.Create(id_,'ProximityPrompt',line),ir.SetProperty((id_,),'Name','Interaction',line),ir.SetProperty((id_,),'Parent',target,line)))
            elif op == 'prompt_key':
                targets = self.prompt_targets(self.targets(values,instruction),instruction)
                key = values['key'].upper()
                from .parser import words
                if words(instruction.source)[-1].quoted or len(key)!=1 or not 'A'<=key<='Z': self.fail('prompt_key_value',instruction)
                output.append(ir.DynamicProperty(targets,'KeyboardKeyCode',ir.Literal(key,'key'),line))
            elif op == 'find':
                class_ = self.instance_class(values['class'],instruction)
                if not valid_name(values['name']) or not valid_name(values['alias']): self.fail('name',instruction)
                container, parent_class = self.container(values['container'],instruction)
                if parent_class not in {'Part','Folder','Model',*CONTAINERS.values()}: self.fail('instance_container',instruction)
                id_ = self.allocate(class_,instruction)
                self.names[id_] = values['alias']
                output.append(ir.Find(id_,class_,values['name'],container,line))
            elif op == 'parent_object':
                targets = self.targets(values,instruction)
                container, parent_class = self.container(values['container'],instruction)
                if container in targets or any(not can_parent(self.classes[id_],parent_class) for id_ in targets): self.fail('instance_parent',instruction)
                output.append(ir.SetProperty(targets,'Parent',container,line))
                placed.update(targets)
            elif op == "create":
                count = values["count"]
                if not 1 <= count <= MAX_PARTS or self.object_count + count > MAX_PARTS:
                    self.fail("quantity", instruction)
                if "name" in values and not valid_name(values["name"]):
                    self.fail("name", instruction)
                for _ in range(count):
                    id_ = self.allocate('Part',instruction)
                    created.append((id_, line))
                    output.append(ir.Create(id_, line=line))
                    if values.get("unparented"):
                        unparented.add(id_)
                    if "name" in values:
                        self.names[id_] = values["name"]
                        output.append(ir.SetProperty((id_,), "Name", values["name"], line))
            else:
                targets = self.targets(values, instruction)
                if op in {"size", "position"}:
                    prop, value = ("Size" if op == "size" else "Position"), tuple(values[c] for c in "xyz")
                elif op in {"color", "rgb"}:
                    prop, value = "Color", values["color"] if op == "color" else tuple(values[c] for c in "rgb")
                elif op == "parent":
                    prop, value = "Parent", values["container"]
                    if any(not can_parent(self.classes[id_],'Workspace') for id_ in targets): self.fail('instance_parent',instruction)
                    placed.update(targets)
                elif op == "name":
                    prop, value = "Name", values["name"]
                else:
                    prop, value = "Anchored", values["value"]
                self.supported(targets,prop,instruction)
                if prop in {"Size","Position","Color"} and any(isinstance(v,tuple) for v in value):
                    exprs = tuple(self.operand(v,instruction) if isinstance(v,tuple) else ir.Number(v) for v in value)
                    # Literal axes still fail at compile time even when another axis is dynamic.
                    for expr in exprs:
                        if isinstance(expr,ir.Number):
                            lo,hi = (0.001,2048) if prop=="Size" else (0,255) if prop=="Color" else (-1_000_000,1_000_000)
                            if not lo<=expr.value<=hi or prop=="Color" and expr.value!=int(expr.value):
                                self.fail("size" if prop=="Size" else "rgb" if prop=="Color" else "number",instruction)
                    output.append(ir.DynamicProperty(targets,prop,exprs,line))
                    continue
                problem = property_problem(prop, value)
                if problem:
                    self.fail(problem, instruction)
                output.append(ir.SetProperty(targets, prop, value, line))
                if prop == "Name":
                    self.names.update(dict.fromkeys(targets, value))
        for id_, line in created:
            if id_ not in placed and id_ not in unparented:
                output.append(ir.SetProperty((id_,), "Parent", "workspace", line, True))
        self.ids, self.names, self.variables, self.retired, self.prompts = saved
        return tuple(output)

    def prompt_targets(self, targets, instruction):
        result=[]
        for id_ in targets:
            prompt = id_ if self.classes[id_] == 'ProximityPrompt' else self.prompts.get(id_)
            if not prompt: self.fail('prompt_target',instruction)
            result.append(prompt)
        return tuple(result)

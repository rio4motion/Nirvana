"""Data-only command definitions shared by recognition, help and editor clients.

Canonical pack rules remain stable for old pack/render clients. Additional forms
are expanded only within their operation; no source-wide synonym substitution.
"""
from dataclasses import dataclass
from itertools import product
import re


@dataclass(frozen=True)
class CommandDefinition:
    operation: str
    semantic_id: str
    primary: str
    description: str
    category: str
    contexts: tuple
    arguments: dict
    forms: tuple
    prefixes: tuple
    examples: tuple
    concept: str
    mistakes: tuple
    argument_labels: dict

    def guide(self, rule=None, key=str.casefold):
        rule=rule or self.forms[0]
        def prefix(form):
            return next((p for p in sorted(self.prefixes,key=lambda p:-len(p.split())) if list(map(key,form.tokens[:len(p.split())]))==list(map(key,p.split()))),None)
        actual=prefix(rule)
        tail=rule.tokens[len(actual.split()):] if actual else rule.tokens
        equivalent=[]
        for form in self.forms:
            p=prefix(form)
            if p and form.defaults==rule.defaults and tuple(map(key,form.tokens[len(p.split()):]))==tuple(map(key,tail)):
                equivalent.append(p)
        phrase=self.primary if self.primary in equivalent else actual or self.primary
        return dict(operation=self.operation,semantic_id=self.semantic_id,phrase=phrase,
                    description=self.description,category=self.category,contexts=list(self.contexts),
                    arguments=self.arguments,patterns=[r.pattern for r in self.forms],
                    expected_arguments=[self.argument_labels[t[1:-1]] for t in rule.tokens if t.startswith('{')],
                    alternatives=list(dict.fromkeys(p for p in equivalent if p!=phrase)),
                    example=self.examples[0],concept=self.concept)


def build_definitions(rules, metadata, schemas, rule_type, key, require):
    """Validate declarative metadata and derive all recognized forms."""
    from .m2_pack import CONTEXTS
    definitions={}; recognition=list(rules)
    require(isinstance(metadata,dict),"Command metadata must be an object.")
    require(set(metadata)<=set(schemas),"Unknown command metadata operation.")
    semantic_ids=set()
    for op in dict.fromkeys(r.op for r in rules):
        base=[r for r in rules if r.op==op]
        data=metadata.get(op)
        if data is None:
            continue  # Legacy packs use canonical grammar and their diagnostics.
        required={'semantic_id','primary','description','category','contexts','prefixes','words','forms','examples','concept','mistakes','argument_labels'}
        require(isinstance(data,dict) and set(data)==required,"Invalid command definition fields.")
        require(isinstance(data['semantic_id'],str) and re.fullmatch(r'[a-z]+(?:\.[a-z]+)+',data['semantic_id']),"Invalid semantic operation ID.")
        require(data['semantic_id'] not in semantic_ids,"Duplicate semantic operation ID.")
        semantic_ids.add(data['semantic_id'])
        for field in ('primary','description','category','concept'):
            require(isinstance(data[field],str) and 0<len(data[field])<=300,"Invalid command description.")
        require(isinstance(data['contexts'],list) and set(data['contexts'])<= {'top','loop','if_branch','block','player','function'},"Invalid command context.")
        require(set(data['contexts'])==set(CONTEXTS.get(op,())),"Command context must match its supported semantic operation.")
        fields=schemas[op][1]
        public_fields=set(fields)-({'natural','procedure'} if op=='function' else set())
        require(isinstance(data['argument_labels'],dict) and public_fields<=set(data['argument_labels'])<=set(fields) and all(isinstance(s,str) and 0<len(s)<=80 for s in data['argument_labels'].values()),"Invalid argument descriptions.")
        for field in ('examples','mistakes'):
            require(isinstance(data[field],list) and 0<len(data[field])<=12 and all(isinstance(s,str) and 0<len(s)<=4096 for s in data[field]),"Invalid command example/advice.")
        require(isinstance(data['prefixes'],list) and len(data['prefixes'])<=8,"Invalid command prefix groups.")
        require(isinstance(data['words'],dict) and len(data['words'])<=8,"Invalid command word alternatives.")
        substitutions=[]
        for group in data['prefixes']:
            require(isinstance(group,dict) and set(group)=={'from','alternatives'},"Invalid prefix group.")
            substitutions.append((group['from'],group['alternatives'],True))
        substitutions.extend((word,options,False) for word,options in data['words'].items())
        for word,options,_ in substitutions:
            require(isinstance(word,str) and 0<len(word)<=80 and not any(c in word for c in '{}"#'),"Invalid alternative source.")
            require(isinstance(options,list) and 1<=len(options)<=8 and all(isinstance(s,str) and len(s)<=80 and not any(c in s for c in '{}"#') for s in options),"Invalid command alternatives.")
        forms=list(base)
        require(isinstance(data['forms'],list) and len(data['forms'])<=24,"Too many extra command forms.")
        for form in data['forms']:
            require(isinstance(form,dict) and set(form)=={'pattern','defaults'},"Invalid extra form.")
            pattern=form['pattern']; defaults=form['defaults']
            require(isinstance(pattern,str) and 0<len(pattern)<=200 and pattern==' '.join(pattern.split()),"Invalid form pattern.")
            slots=re.findall(r'\{([a-z]+)\}',pattern)
            require(len(slots)==len(set(slots)) and set(slots)<=set(schemas[op][1]),"Invalid form arguments.")
            require(isinstance(defaults,dict) and not set(slots)&set(defaults) and schemas[op][0]<=set(slots)|set(defaults),"Missing form arguments.")
            if op=='function': validate_function_form(slots,defaults,require)
            # Extra forms use only defaults already validated by a base rule.
            require(any(defaults==r.defaults for r in base),"Extra form has unsupported defaults.")
            require(all(t.startswith('{') and t.endswith('}') or not any(c in t for c in '{}"#') for t in pattern.split()),"Invalid form token.")
            forms.append(rule_type(op,pattern,tuple(pattern.split()),defaults))
        expanded=[]
        for rule in forms:
            variants=[rule.pattern]
            for word,options,prefix in substitutions:
                updated=[]
                for pattern in variants:
                    if prefix:
                        terms=pattern.split(); leading=word.split()
                        if list(map(key,terms[:len(leading)]))==list(map(key,leading)):
                            updated.extend(' '.join([*alternative.split(),*terms[len(leading):]]) for alternative in options)
                        else: updated.append(pattern)
                    else:
                        terms=pattern.split(); positions=[i for i,t in enumerate(terms) if key(t)==key(word)]
                        if positions:
                            require(len(positions)<=3,"Too many optional words in a form.")
                            for replacements in product(options,repeat=len(positions)):
                                changed=list(terms)
                                for index,replacement in zip(positions,replacements): changed[index]=replacement
                                updated.append(' '.join(' '.join(changed).split()))
                        else: updated.append(pattern)
                variants=list(dict.fromkeys(updated))
                require(len(variants)<=256,"Command expansion is too large.")
            expanded.extend(rule_type(op,p,tuple(p.split()),dict(rule.defaults)) for p in variants)
        seen=set(); unique=[]
        for rule in [*base,*expanded]:
            signature=(tuple(map(key,rule.tokens)),tuple(sorted(rule.defaults.items())))
            if signature not in seen:
                seen.add(signature);unique.append(rule)
        require(len(unique)<=512,"Too many recognized command forms.")
        prefixes=list(dict.fromkeys([data['primary'],*[p for g in data['prefixes'] for p in g['alternatives'] if p]]))
        prefixes=[p for p in prefixes if any(list(map(key,r.tokens[:len(p.split())]))==list(map(key,p.split())) for r in unique)]
        definitions[op]=CommandDefinition(op,data['semantic_id'],data['primary'],data['description'],data['category'],
             tuple(data['contexts']),dict(schemas[op][1]),tuple(unique),tuple(prefixes),tuple(data['examples']),data['concept'],tuple(data['mistakes']),data['argument_labels'])
        recognition.extend(r for r in unique if r not in base)
    return definitions,tuple(recognition)


def validate_function_form(slots,defaults,require):
    """Old compact forms keep their required inputs and result fields."""
    if defaults.get('natural'):
        require('name' in slots and (('type' in slots) != bool(defaults.get('procedure'))), 'A natural function form needs a result type or an explicit no-result default.')
    else:
        require({'name','parameters','type'}<=set(slots) and not defaults.get('procedure'), 'Compact function forms need parameters and a result type.')

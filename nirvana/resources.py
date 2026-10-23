"""Conservative guaranteed allocation counts; uncertain paths use runtime budgets."""
from . import ir


def excessive_creation(operations,limit=1024):
    actions={}
    action_costs={}
    bad=0
    def interrupted(body):
        return any(isinstance(op,ir.LoopControl) or isinstance(op,ir.If) and (interrupted(op.body) or interrupted(op.alternative)) for op in body)
    def cost(body):
        nonlocal bad
        total=0
        for op in body:
            amount=0
            if isinstance(op,ir.Create): amount=1
            elif isinstance(op,ir.Action): actions[op.id]=op.body
            elif isinstance(op,ir.Call):
                if op.id not in action_costs:
                    action_costs[op.id]=cost_without_report(actions[op.id])
                amount=action_costs[op.id]
            elif isinstance(op,ir.If): amount=min(cost_without_report(op.body),cost_without_report(op.alternative))
            elif isinstance(op,ir.Repeat) and isinstance(op.count,int) and not interrupted(op.body): amount=op.count*cost_without_report(op.body)
            elif isinstance(op,ir.Count) and isinstance(op.start,ir.Number) and isinstance(op.stop,ir.Number) and not interrupted(op.body): amount=max(0,op.stop.value-op.start.value+1)*cost_without_report(op.body)
            elif isinstance(op,ir.Event):
                event_cost=cost(op.body)
                if event_cost>limit: bad=op.line
            total=min(limit+1,total+amount)
            if total>limit and not bad: bad=op.line
        return total
    def cost_without_report(body):
        nonlocal bad
        prior=bad
        value=cost(body)
        bad=prior
        return value
    cost(operations)
    return bad

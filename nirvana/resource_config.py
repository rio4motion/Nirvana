"""Explicit bounded resource profiles shared by compiler and generated runtime."""
from dataclasses import dataclass, asdict

HARD_MAXIMUMS=dict(creations=32768,live_parts=65536,creation_rate=4096,creation_burst=32768,loop_iterations=200000,action_calls=200000)


@dataclass(frozen=True)
class ResourceLimits:
    creations: int = 1024
    live_parts: int = 2048
    creation_rate: int = 128
    creation_burst: int = 1024
    loop_iterations: int = 10000
    action_calls: int = 10000

    def __post_init__(self):
        for name,value in asdict(self).items():
            if type(value) is not int or not 1<=value<=HARD_MAXIMUMS[name]:
                raise ValueError(f'{name} must be a whole number from 1 to {HARD_MAXIMUMS[name]}. Resource protection cannot be disabled.')


PROFILES={'beginner':ResourceLimits(),'advanced':ResourceLimits(8192,16384,1024,8192,100000,50000)}


def resource_limits(value=None):
    if value is None: return PROFILES['beginner']
    if isinstance(value,ResourceLimits): return value
    if isinstance(value,str) and value in PROFILES: return PROFILES[value]
    if isinstance(value,dict):
        if set(value)-set(HARD_MAXIMUMS): raise ValueError('Unknown resource configuration field.')
        return ResourceLimits(**value)
    raise ValueError('Use beginner, advanced, or a bounded resource configuration.')

"""Target registry: adding a backend does not change the parser or shared IR."""
from .luau import generate

GENERATORS = {"luau": generate}

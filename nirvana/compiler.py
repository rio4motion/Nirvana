"""Public front end and source-to-source entry points."""
from .backends import GENERATORS
from .human_writer import write_nirvana
from .language_pack import load_pack
from .luau_reader import read_luau
from .parser import parse
from .semantics import validate


def compile_ir(source, language="en", *, pack=None, limits=None):
    pack = pack or load_pack(language)
    from .resource_config import resource_limits
    return validate(parse(source, pack), pack, resource_limits(limits) if limits is not None else None)


def compile_source(source, language="en", target="luau", *, pack=None, limits=None):
    if target not in GENERATORS:
        raise ValueError(f"Unsupported target: {target}")
    return GENERATORS[target](compile_ir(source, language, pack=pack, limits=limits))


def translate_luau(source, language="en", *, pack=None):
    return write_nirvana(read_luau(source), pack or load_pack(language))

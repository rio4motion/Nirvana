import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from . import __version__
from .backends import GENERATORS
from .compiler import compile_ir, compile_source, translate_luau
from .diagnostics import NirvanaError
from .language_pack import PackError, load_pack


def read_source(path):
    if path.stat().st_size > 1_048_576:
        raise ValueError("Source files must be at most 1 MiB.")
    return path.read_text(encoding="utf-8-sig")


def write_output(path, text, source_path):
    if path.resolve() == source_path.resolve():
        raise ValueError("The output path is the input file. Choose a different output path.")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(text)
        os.replace(temp, path)
    finally:
        if temp and temp.exists():
            temp.unlink()


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="nirvana", description="Compile controlled natural language into Roblox Luau, offline.")
    parser.add_argument("--version", action="version", version=f"Nirvana {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    editor_parser = commands.add_parser("editor", help="Start the local offline editor demonstration.")
    editor_parser.add_argument("--port", type=int, default=8765)
    explain_parser = commands.add_parser("explain", help="Explain an instruction or the comparisons/logic topics.")
    explain_parser.add_argument("instruction", nargs="+")
    explain_parser.add_argument("--language", choices=["en", "ro"], default="en")
    for command in ("build", "check", "translate"):
        sub = commands.add_parser(command)
        sub.add_argument("file", type=Path)
        sub.add_argument("--language", default="en", help="Source language for build/check; output language for translate (en or ro).")
        sub.add_argument("--pack", type=Path, help="Use a validated community JSON pack instead of --language.")
        if command in {"build","check"}:
            sub.add_argument("--resource-profile",choices=["beginner","advanced"],default=None)
            sub.add_argument("--limits",type=Path,help="JSON resource limit overrides; hard safeguards remain enabled.")
        if command == "build":
            sub.add_argument("--target", choices=GENERATORS, default="luau")
        if command == "translate":
            sub.add_argument("--to", choices=["nirvana"], required=True)
        if command != "check":
            sub.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "editor":
            from .editor_server import serve
            return serve(args.port)
        pack = load_pack(args.language, getattr(args, "pack", None))
        if args.command == "explain":
            from .catalog import explain
            print(explain(" ".join(args.instruction), pack))
            return 0
        limits=None
        if args.command in {'build','check'}:
            from .resource_config import resource_limits
            from dataclasses import asdict
            if args.resource_profile: limits=resource_limits(args.resource_profile)
            if args.limits:
                overrides=json.loads(read_source(args.limits))
                if not isinstance(overrides,dict): raise ValueError('Resource limits file must contain an object.')
                limits=resource_limits({**asdict(resource_limits(limits)),**overrides})
        source = read_source(args.file)
        if args.command == "check":
            program = compile_ir(source, pack=pack,limits=limits)
            print(f"OK: {args.file} ({len(program.operations)} operations)")
            return 0
        if args.command == "build":
            result = compile_source(source, target=args.target, pack=pack,limits=limits)
            out = args.out or args.file.with_suffix(".luau")
        else:
            result = translate_luau(source, pack=pack)
            out = args.out or args.file.with_suffix(".nir")
        write_output(out, result, args.file)
        print(f"Generated {out}")
        return 0
    except NirvanaError as exc:
        print(exc.diagnostic.format(str(getattr(args, "file", "<instruction>"))), file=sys.stderr)
    except (OSError, UnicodeError, PackError, ValueError) as exc:
        print(f"nirvana: {exc}", file=sys.stderr)
    return 1

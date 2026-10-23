from dataclasses import dataclass


@dataclass(frozen=True)
class Diagnostic:
    code: str
    line: int
    source: str
    message: str
    understood: str = ""
    suggestion: str = ""
    start: int | None = None
    end: int | None = None
    corrections: tuple = ()

    def format(self, filename: str = "<input>") -> str:
        location = f"{filename}:{self.line}" if self.line else filename
        details = [f"{location}: {self.message}"]
        if self.source:
            details.append(f"  {self.line} | {self.source}")
        if self.understood:
            details.append(f"  {self.understood}")
        if self.suggestion:
            details.append(f"  {self.suggestion}")
        return "\n".join(details)


class NirvanaError(Exception):
    def __init__(self, diagnostic: Diagnostic):
        self.diagnostic = diagnostic
        super().__init__(diagnostic.message)

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class SFTSample:
    instruction: str
    input: Dict[str, Any]
    output: Dict[str, Any]
    meta: Dict[str, Any]

    @property
    def answer_text(self) -> str:
        answer = self.output.get("answer", "")
        if not isinstance(answer, str):
            raise ValueError("SFTSample output must contain a string 'answer' field.")
        return answer

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instruction": self.instruction,
            "input": dict(self.input),
            "output": dict(self.output),
            "meta": dict(self.meta),
        }

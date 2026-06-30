"""
FingguLoopForge — FingguLoopRecorder
Records successful loop runs and replays them on new inputs.

Why? Once a loop solves a problem perfectly (e.g. "add JWT auth to FastAPI"),
you can replay that exact loop pattern on a new project instantly —
without re-running 10 iterations from scratch.

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import json
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from ..core.engine import FingguLoopResult

FINGGU_RECORDER_DIR = Path.home() / ".finggu-loopforge" / "recordings"
FINGGU_RECORDER_INDEX = Path.home() / ".finggu-loopforge" / "recordings_index.json"


@dataclass
class FingguLoopRecording:
    """A saved recording of a successful loop run."""
    recording_id: str
    loop_type: str
    goal_template: str          # Original goal (may contain placeholders)
    final_quality_score: float
    total_iterations: int
    prompt_chain: list          # The sequence of prompts that led to success
    key_improvements: list      # What each iteration improved
    tags: list = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    use_count: int = 0

    def finggu_to_dict(self) -> dict:
        return {
            "recording_id": self.recording_id,
            "loop_type": self.loop_type,
            "goal_template": self.goal_template,
            "final_quality_score": self.final_quality_score,
            "total_iterations": self.total_iterations,
            "prompt_chain": self.prompt_chain,
            "key_improvements": self.key_improvements,
            "tags": self.tags,
            "created_at": self.created_at,
            "use_count": self.use_count,
        }

    @classmethod
    def finggu_from_dict(cls, d: dict) -> "FingguLoopRecording":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


class FingguLoopRecorder:
    """
    Records and replays successful FingguLoopForge runs.

    Usage:
        recorder = FingguLoopRecorder()

        # After a successful loop:
        recording = recorder.finggu_record(result, tags=["fastapi", "auth"])

        # Later — replay on a new goal:
        prompt_chain = recorder.finggu_get_prompt_chain("recording_id")
        # Feed prompt_chain into engine to skip warm-up iterations
    """

    def __init__(self):
        FINGGU_RECORDER_DIR.mkdir(parents=True, exist_ok=True)
        self._fingguVar_index: dict = self._finggu_load_index()

    def _finggu_load_index(self) -> dict:
        if FINGGU_RECORDER_INDEX.exists():
            try:
                return json.loads(FINGGU_RECORDER_INDEX.read_text())
            except Exception:
                return {}
        return {}

    def _finggu_save_index(self) -> None:
        FINGGU_RECORDER_INDEX.write_text(json.dumps(self._fingguVar_index, indent=2))

    def finggu_record(
        self,
        result: FingguLoopResult,
        tags: list = None,
        min_quality: float = 0.80,
    ) -> Optional[FingguLoopRecording]:
        """
        Record a loop result if quality meets threshold.
        Returns the recording or None if quality too low.
        """
        if result.final_quality_score < min_quality:
            return None

        fingguVar_id = hashlib.sha256(
            f"{result.loop_type}:{result.goal}:{result.loop_id}".encode()
        ).hexdigest()[:16]

        # Extract prompt chain from iterations
        fingguVar_chain = [
            {
                "iteration": it.iteration_number,
                "prompt": it.prompt_used[:500],
                "quality_score": it.quality_score,
                "improvements": it.improvements_made,
            }
            for it in result.iterations
        ]

        fingguVar_key_improvements = []
        for it in result.iterations:
            fingguVar_key_improvements.extend(it.improvements_made[:2])

        recording = FingguLoopRecording(
            recording_id=fingguVar_id,
            loop_type=result.loop_type,
            goal_template=result.goal,
            final_quality_score=result.final_quality_score,
            total_iterations=result.total_iterations,
            prompt_chain=fingguVar_chain,
            key_improvements=list(set(fingguVar_key_improvements))[:10],
            tags=tags or [],
        )

        fingguVar_path = FINGGU_RECORDER_DIR / f"{fingguVar_id}.json"
        fingguVar_path.write_text(json.dumps(recording.finggu_to_dict(), indent=2))

        self._fingguVar_index[fingguVar_id] = {
            "loop_type": result.loop_type,
            "goal_template": result.goal[:80],
            "quality": result.final_quality_score,
            "iterations": result.total_iterations,
            "tags": tags or [],
            "created_at": time.time(),
        }
        self._finggu_save_index()
        return recording

    def finggu_list(self, loop_type: str = "", tag: str = "") -> list[dict]:
        """List all recordings, optionally filtered."""
        fingguVar_results = []
        for fingguVar_id, fingguVar_meta in self._fingguVar_index.items():
            if loop_type and fingguVar_meta.get("loop_type") != loop_type:
                continue
            if tag and tag not in fingguVar_meta.get("tags", []):
                continue
            fingguVar_results.append({"id": fingguVar_id, **fingguVar_meta})
        return sorted(fingguVar_results, key=lambda x: x.get("quality", 0), reverse=True)

    def finggu_get(self, recording_id: str) -> Optional[FingguLoopRecording]:
        """Load a recording by ID."""
        fingguVar_path = FINGGU_RECORDER_DIR / f"{recording_id}.json"
        if not fingguVar_path.exists():
            return None
        try:
            return FingguLoopRecording.finggu_from_dict(
                json.loads(fingguVar_path.read_text())
            )
        except Exception:
            return None

    def finggu_get_prompt_chain(self, recording_id: str) -> list[str]:
        """Get just the prompt sequence from a recording for replay."""
        recording = self.finggu_get(recording_id)
        if not recording:
            return []
        return [item["prompt"] for item in recording.prompt_chain]

    def finggu_delete(self, recording_id: str) -> bool:
        fingguVar_path = FINGGU_RECORDER_DIR / f"{recording_id}.json"
        if fingguVar_path.exists():
            fingguVar_path.unlink()
        if recording_id in self._fingguVar_index:
            del self._fingguVar_index[recording_id]
            self._finggu_save_index()
            return True
        return False

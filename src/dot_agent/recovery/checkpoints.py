import json
from pathlib import Path

class CheckpointStore:
    def __init__(self, directory="data/checkpoints"):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def save(self, task_id, state):
        target = self.directory / f"{task_id}.json"
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temporary.replace(target)
        return target

    def load(self, task_id):
        target = self.directory / f"{task_id}.json"
        if not target.exists():
            return None
        return json.loads(target.read_text(encoding="utf-8"))

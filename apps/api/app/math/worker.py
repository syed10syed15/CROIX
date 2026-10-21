"""Disposable verification process. stdin/stdout contain only a bounded JSON job."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

if __name__ == "__main__":
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    except ImportError:
        pass  # Windows still gets the parent wall-clock deadline and grammar bounds.
    from app.math.verifier import _verify_math
    request = json.loads(sys.stdin.read(24001))
    print(json.dumps(_verify_math(**request).to_dict()))

from .curious import CuriousEngine
from .exam import ExamEngine
from .rescue import RescueEngine

ENGINES = {
    "curious": CuriousEngine(),
    "exam": ExamEngine(),
    "rescue": RescueEngine(),
}

__all__ = ["CuriousEngine", "ExamEngine", "RescueEngine", "ENGINES"]

"""
aican_dev - [A]iCan Dev Scientific Method

Drop-in module implementing the [A]iCan Dev Scientific Method loop.
"""

__version__ = "0.1.0"

from aican_dev.dev_scientific_method import (
    Experiment,
    ExperimentRegistry,
    LossFunction,
    DevTask,
    DevAgeSubagentScheduler,
    submit_experiment_and_task,
    recompute_losses,
)

__all__ = [
    "Experiment",
    "ExperimentRegistry",
    "LossFunction",
    "DevTask",
    "DevAgeSubagentScheduler",
    "submit_experiment_and_task",
    "recompute_losses",
]


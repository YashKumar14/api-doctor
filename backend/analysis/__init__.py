"""Independent U1.5 analysis. The caller supplies authorized, detached snapshots."""

from storage.history import Run
from storage.repositories import Revision

from .evidence import project
from .models import Diagnosis, Signal
from .provider import GUIDANCE, DiagnosisProvider, MockProvider, select_signals


async def diagnose(
    run: Run, revision: Revision, provider: DiagnosisProvider | None = None
) -> Diagnosis:
    contract, failures = project(run, revision)
    signals = tuple(Signal(index=f.index, issue=f.issue) for f in failures)
    source, selected = await select_signals(provider or MockProvider(), signals)
    return Diagnosis(
        runId=run.id,
        source=source,
        observations=failures,
        contractExcerpt=contract,
        hypotheses=tuple(
            f"Check {s.index}: {GUIDANCE[s.issue][0]}" for s in selected
        ),
        nextSteps=tuple(
            f"Check {s.index}: {GUIDANCE[s.issue][1]}" for s in selected
        ),
    )

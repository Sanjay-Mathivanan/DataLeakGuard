import pandas as pd
import pytest

from app.services.remediation_service import _assign_groups_at_chronological_cutoff


def assign(frame):
    return _assign_groups_at_chronological_cutoff(
        frame,
        entity_columns=["subject_key"],
        time_column="event_time",
        cutoff_value="2026-01-03T00:00:00",
        train_label="train",
        test_label="test",
    )


def test_joint_group_and_chronological_assignments_preserve_both_constraints_in_either_order():
    frame = pd.DataFrame({
        "subject_key": ["alpha", "alpha", "beta", "gamma"],
        "event_time": ["2026-01-01", "2026-01-02", "2026-01-04", "2026-01-03"],
    })
    assignments, test_groups, metadata = assign(frame)
    reverse_assignments, reverse_test_groups, _ = assign(frame.copy())

    assert assignments == {0: "train", 1: "train", 2: "test", 3: "train"}
    assert reverse_assignments == assignments
    assert reverse_test_groups == test_groups == {
        '["beta"]'
    }
    assert metadata["entity_group_count"] == 3
    assert metadata["actual_test_row_ratio"] == 0.25


def test_joint_constraints_reject_group_spanning_the_chronological_cutoff():
    frame = pd.DataFrame({
        "subject_key": ["alpha", "alpha", "beta", "gamma"],
        "event_time": ["2026-01-01", "2026-01-04", "2026-01-02", "2026-01-05"],
    })
    with pytest.raises(ValueError, match="No feasible joint split"):
        assign(frame)


@pytest.mark.parametrize(
    "frame",
    [
        pd.DataFrame({"subject_key": ["a", None], "event_time": ["2026-01-01", "2026-01-04"]}),
        pd.DataFrame({"subject_key": ["a", "b"], "event_time": ["2026-01-01", None]}),
    ],
)
def test_joint_constraints_reject_missing_group_or_timestamp_values(frame):
    with pytest.raises(ValueError):
        assign(frame)

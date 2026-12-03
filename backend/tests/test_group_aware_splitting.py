import pandas as pd
import pytest

from app.services.remediation_service import (
    _canonical_json,
    _choose_group_test_entities,
)


def _canonical_key(row, columns: list[str]) -> str:
    return _canonical_json([str(row[column]).strip() for column in columns])


def test_group_assignment_is_deterministic_for_unequal_group_sizes():
    frame = pd.DataFrame(
        {
            "organization_ref": (
                ["north"] * 7 + ["south"] * 4 + ["east"] * 3 + ["west"] * 2
            ),
            "outcome_code": ["same"] * 16,
        }
    )
    columns = ["organization_ref"]

    selected, summary = _choose_group_test_entities(
        frame,
        entity_columns=columns,
        target_column="outcome_code",
        test_ratio=0.25,
        random_seed=1207,
    )
    repeated, repeated_summary = _choose_group_test_entities(
        frame,
        entity_columns=columns,
        target_column="outcome_code",
        test_ratio=0.25,
        random_seed=1207,
    )

    assert selected == repeated
    assert summary == repeated_summary
    assert 0 < summary["test_group_count"] < summary["entity_group_count"]
    assignments = {}
    for _, row in frame.iterrows():
        key = _canonical_key(row, columns)
        assignments.setdefault(key, set()).add("test" if key in selected else "train")
    assert all(len(partitions) == 1 for partitions in assignments.values())
    actual_ratio = summary["test_row_count"] / len(frame)
    assert summary["actual_test_row_ratio"] == actual_ratio
    # Whole-group allocation can differ from the requested ratio by at most
    # one largest group when the greedy target-balancing pass considers groups.
    largest_group_ratio = frame.groupby(columns, dropna=False).size().max() / len(frame)
    assert abs(actual_ratio - 0.25) <= largest_group_ratio


def test_composite_group_keys_are_canonical_and_collision_safe():
    frame = pd.DataFrame(
        {
            "region_code": ["a|b", "a|b", "a", "a", "c", "c"],
            "member_ref": ["c", "c", "b|c", "b|c", "d", "d"],
        }
    )
    columns = ["region_code", "member_ref"]

    selected, summary = _choose_group_test_entities(
        frame,
        entity_columns=columns,
        target_column=None,
        test_ratio=0.34,
        random_seed=71,
    )

    keys = [_canonical_key(row, columns) for _, row in frame.iterrows()]
    assert len(set(keys)) == 3
    assert summary["entity_columns"] == columns
    assert summary["entity_group_count"] == 3
    assert all(
        len({key in selected for key in keys if key == group_key}) == 1
        for group_key in set(keys)
    )


def test_two_entity_groups_form_nonempty_train_and_test_partitions():
    frame = pd.DataFrame(
        {
            "arbitrary_group": ["alpha", "alpha", "beta"],
        }
    )

    selected, summary = _choose_group_test_entities(
        frame,
        entity_columns=["arbitrary_group"],
        target_column=None,
        test_ratio=0.5,
        random_seed=3,
    )

    assert summary["entity_group_count"] == 2
    assert summary["test_group_count"] == 1
    assert summary["test_row_count"] in {1, 2}
    assert summary["test_group_count"] < summary["entity_group_count"]
    assert selected


@pytest.mark.parametrize(
    ("csv_content", "entity_column", "expected_detail"),
    [
        (
            "group_ref,fold_marker,value\n"
            "g1,train,a\n"
            "g1,test,b\n"
            ",train,c\n",
            "group_ref",
            "non-missing values",
        ),
        (
            "group_ref,fold_marker,value\n"
            "g1,train,a\n"
            "g1,test,b\n"
            "g2,train,c\n",
            "missing_group_ref",
            "entity or split columns",
        ),
        (
            "group_ref,fold_marker,value\n"
            "g1,train,a\n"
            "g1,test,b\n",
            "group_ref",
            "At least two distinct entities",
        ),
    ],
)
def test_group_split_preview_rejects_missing_or_unusable_group_configuration(
    client, test_db, csv_content, entity_column, expected_detail
):
    upload = client.post(
        "/api/v1/datasets",
        data={
            "name": "group validation fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable group split validation fixture",
        },
        files={
            "file": ("groups.csv", csv_content.encode("utf-8"), "text/csv")
        },
    )
    assert upload.status_code == 201, upload.text
    dataset_id = upload.json()["id"]

    from app.db import leakage_models, models, session

    db = session.TestingSessionLocal()
    try:
        dataset = db.query(models.Dataset).filter_by(id=dataset_id).one()
        profile = dict(dataset.profile or {})
        profile["analysis_columns"] = {
            "target_column": None,
            "entity_column": "group_ref",
            "entity_columns": ["group_ref"],
            "time_column": None,
            "split_column": "fold_marker",
        }
        profile["split_strategy"] = {
            "strategy": "existing",
            "source": "user_confirmed_dataset_column",
            "test_ratio": 0.5,
            "random_seed": 3,
        }
        dataset.profile = profile
        db.add(dataset)
        db.add(
            leakage_models.LeakageFinding(
                id="group-validation-finding",
                dataset_id=dataset_id,
                finding_type="entity_overlap",
                severity="high",
                status="open",
                description="Synthetic group crossing",
                evidence={
                    "entity_column": "group_ref",
                    "split_column": "fold_marker",
                    "entity_value": "g1",
                    "splits": ["train", "test"],
                    "row_indices": {"train": [0], "test": [1]},
                },
            )
        )
        db.commit()
    finally:
        db.close()

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/remediation-plans/preview",
        json={
            "actions": [
                {
                    "action": "rebuild_group_split",
                    "finding_ids": ["group-validation-finding"],
                    "entity_column": entity_column,
                    "split_column": "fold_marker",
                    "test_ratio": 0.5,
                    "random_seed": 3,
                }
            ]
        },
    )

    assert response.status_code in {409, 422}, response.text
    assert expected_detail.lower() in response.json()["detail"].lower()

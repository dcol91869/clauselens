import numpy as np
import pytest

from clauselens.data import Chunk, label_chunks, label_matrix, segment
from clauselens.labels import LABEL2ID, LABELS, METADATA, REVIEW_TIER

TEXT = (
    "1. DEFINITIONS\n\nIn this Agreement the following terms apply.\n\n"
    "2. Each party shall keep the other's Confidential Information secret. It may disclose it only to its advisers. "
    "This obligation survives termination.\n\n3. Short.\n\n" + "4. " + "word " * 400
)


def test_labels_exclude_metadata():
    assert len(LABELS) == 37 and not set(METADATA) & set(LABELS)
    assert set(REVIEW_TIER) == set(LABELS) and set(REVIEW_TIER.values()) <= {"high", "medium", "info"}


def test_segment_offsets_are_exact_ordered_and_bounded():
    chunks = segment(TEXT, max_chars=300)
    assert chunks
    for a, b in zip(chunks, chunks[1:], strict=False):
        assert a.end <= b.start
    for c in chunks:
        piece = TEXT[c.start : c.end]
        assert piece == piece.strip() and piece
        assert c.end - c.start <= 300


def test_short_fragments_are_merged():
    chunks = segment("1.\n\nThe Supplier shall deliver the goods on the delivery date.", min_chars=40)
    assert len(chunks) == 1


def test_label_overlap_rule():
    chunks = [Chunk(0, 100), Chunk(100, 200), Chunk(200, 1000)]
    # span mostly in chunk 2; marginally touches chunk 1; tiny slice of the long chunk 3
    labels = label_chunks(chunks, [(95, 190, "Governing Law"), (900, 960, "Audit Rights")])
    assert labels == [[], ["Governing Law"], ["Audit Rights"]]


def test_build_splits_by_contract(mini_df):
    owners = mini_df.groupby("contract").split.nunique()
    assert (owners == 1).all()
    assert set(mini_df.split) == {"train", "val", "test"}
    assert mini_df[mini_df.split == "test"].contract.nunique() == 12


def test_build_labels_match_keyword_clauses(mini_df):
    gl = mini_df[mini_df.labels.map(lambda ls: "Governing Law" in ls)]
    assert len(gl) > 0 and gl.text.str.contains("governed by the laws").all()
    neg = mini_df[mini_df.n_labels == 0]
    assert not neg.text.str.contains("governed by the laws").any()


def test_label_matrix(mini_df):
    y = label_matrix(mini_df.labels)
    assert y.shape == (len(mini_df), 37)
    assert np.array_equal(y.sum(1), mini_df.n_labels.to_numpy())
    assert y[:, LABEL2ID["Change Of Control"]].sum() > 0


@pytest.mark.parametrize("ratio", [0.5])
def test_no_label_for_disjoint_span(ratio):
    assert label_chunks([Chunk(0, 50)], [(60, 90, "Audit Rights")], ratio) == [[]]

import io
import json

import pytest

import issuepilot as ip


@pytest.mark.parametrize(
    "value", ["", "    ", "!!!", "a" * 1501, "valid\x00ticket", "\x1b[31m help"]
)
def test_rejects_invalid_input(value):
    with pytest.raises(ValueError):
        ip.normalize(value)


def test_normalization():
    assert ip.normalize("  ＩＮＶＯＩＣＥ \t\n   Error ") == "invoice error"


def test_validation_split():
    train, valid, test = ip.splits()
    assert (len(train), len(valid), len(test)) == (70, 26, 48)
    assert {y for _, y in train} == set(ip.KEYWORDS)
    assert ip.REVIEW not in {y for _, y in train}
    assert sum(y == ip.REVIEW for _, y in valid) == 6
    assert sum(y == ip.REVIEW for _, y in test) == 8
    assert all(ip.normalize(x) for group in (train, valid, test) for x, _ in group)


def test_reject_duplicate_and_missing_classes(monkeypatch):
    train, _, _ = ip.splits()
    model = ip.Router()
    with pytest.raises(ValueError):
        model.fit(train + [train[0]])
    with pytest.raises(ValueError):
        model.fit(train[:2])
    monkeypatch.setattr(ip, "TEST", ip.TRAIN)
    with pytest.raises(ValueError):
        ip.splits()


def test_model_and_policy():
    model, policy = ip.fit_policy()
    messages = [
        "my invoice amount is wrong",
        "refunding an unwanted item",
        "zqxv jkmw",
        "upload error",
    ]
    candidates = model.candidates(messages)
    assert len(candidates) == len(messages)
    assert all(
        0 <= v <= 1 + 1e-12
        for c in candidates
        for v in (c.confidence, c.margin, c.similarity)
    )
    assert policy.route(candidates[0]) == "billing"
    assert policy.route(candidates[2]) == ip.REVIEW
    assert policy.route(candidates[3]) == "technical"
    with pytest.raises(ValueError):
        ip.Router().candidates(["invoice"])


def test_policy_thresholds():
    policy = ip.Policy(0.5, 0.2, 0.1)
    assert policy.route(ip.Candidate("billing", 0.5, 0.2, 0.1)) == "billing"
    assert policy.route(ip.Candidate("billing", 0.49, 0.3, 0.5)) == ip.REVIEW
    assert policy.route(ip.Candidate("billing", 0.8, 0.19, 0.5)) == ip.REVIEW
    assert policy.route(ip.Candidate("billing", 0.8, 0.4, 0.09)) == ip.REVIEW


def test_metrics():
    r = ip.metrics(
        ["billing", "technical", ip.REVIEW], ["billing", ip.REVIEW, "access"]
    )
    assert r["precision"] == 0.5 and r["recall"] == 0.5 and r["f1"] == 0.5
    assert r["unknown_misroutes"] == 1
    assert ip.metrics(["billing"], [ip.REVIEW])["f1"] == 0
    with pytest.raises(ValueError):
        ip.metrics([], [])


def test_keyword_baseline():
    assert ip.keyword_route("charged for the invoice") == "billing"
    assert ip.keyword_route("upload payment") == ip.REVIEW


def test_reproduction_and_test_isolation(monkeypatch):
    report = ip.benchmark()
    assert report == ip.benchmark()
    assert report["hybrid"]["f1"] > report["word_only"]["f1"]
    assert report["hybrid"]["f1"] > report["keywords"]["f1"]
    model, policy = ip.fit_policy()
    monkeypatch.setattr(ip, "TEST", {"review": "entirely different test set"})
    other, other_policy = ip.fit_policy()
    assert policy == other_policy
    assert model.candidates(["invoice problem"]) == other.candidates(
        ["invoice problem"]
    )


def test_cli_no_raw_input(monkeypatch, capsys):
    text = "invoice wrong confidential sample ZX123"
    monkeypatch.setattr(ip.sys, "stdin", io.StringIO(text))
    assert ip.main(["--ticket"]) == 0
    out = capsys.readouterr()
    assert text not in out.out and "ZX123" not in out.out and not out.err
    assert set(json.loads(out.out)) == {"queue", "score", "margin", "overlap"}


def test_cli_bad_input(monkeypatch, capsys):
    monkeypatch.setattr(ip.sys, "stdin", io.StringIO("a" * 1501))
    assert ip.main(["--ticket"]) == 2
    out = capsys.readouterr()
    assert not out.out and "aaa" not in out.err


def test_cli_benchmark(capsys):
    assert ip.main([]) == 0
    assert json.loads(capsys.readouterr().out)["test_tickets"] == 48


@pytest.mark.parametrize("ending", ["", "\n", "\r\n"])
def test_full_length_ticket(monkeypatch, capsys, ending):
    text = "invoice " * 187 + "bill"
    assert len(text) == ip.MAX_LENGTH
    monkeypatch.setattr(ip.sys, "stdin", io.StringIO(text + ending))
    assert ip.main(["--ticket"]) == 0
    assert json.loads(capsys.readouterr().out)["queue"] == "billing"


@pytest.mark.parametrize("tail", ["x\n", "x\r\n", "\n\n", "\r\nmore", "\nmore"])
def test_ticket_overflow(monkeypatch, capsys, tail):
    stream = io.StringIO("a" * ip.MAX_LENGTH + tail)
    monkeypatch.setattr(ip.sys, "stdin", stream)
    assert ip.main(["--ticket"]) == 2
    assert stream.tell() <= ip.MAX_LENGTH + 3
    assert not capsys.readouterr().out

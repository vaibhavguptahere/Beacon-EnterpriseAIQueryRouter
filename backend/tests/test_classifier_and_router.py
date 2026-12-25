import json
from unittest.mock import MagicMock, AsyncMock, patch

import numpy as np
import pytest
from pydantic import ValidationError

from app.schemas.routing import Intent, RoutingResult
from app.orchestration.router import route_classification
from app.orchestration import classifier
from app.services.zero_shot_classifier import ZeroShotResult


def test_routing_result_schema_invariants():
    single = RoutingResult.make_single("HR", "leave_balance", "How many leaves?")
    assert single.status == "single_intent"
    assert single.needs_clarification is False
    assert len(single.intents) == 1

    multi = RoutingResult.make_multi([
        Intent(domain="IT", intent="vpn_troubleshooting", query="VPN broken"),
        Intent(domain="HR", intent="work_from_home", query="WFH policy"),
    ])
    assert multi.status == "multi_intent"
    assert len(multi.intents) == 2

    clarify = RoutingResult(
        status="clarification_required",
        clarification_question="Which system?",
    )
    assert clarify.needs_clarification is True
    assert clarify.intents == []

    with pytest.raises(ValidationError):
        RoutingResult(status="single_intent", intents=[])

    with pytest.raises(ValidationError):
        RoutingResult(status="clarification_required")


def test_route_classification_all_actions():
    oos = route_classification(RoutingResult.make_out_of_scope())
    assert oos["action"] == "out_of_scope"
    assert oos["routes"] == []

    clarify = route_classification(
        RoutingResult(status="clarification_required", clarification_question="Which team?")
    )
    assert clarify["action"] == "ask_clarification"
    assert clarify["message"] == "Which team?"

    multi = route_classification(
        RoutingResult.make_multi([
            Intent(domain="IT", intent="laptop_request", query="Need laptop"),
            Intent(domain="FINANCE", intent="travel_reimbursement", query="Travel claim"),
        ])
    )
    assert multi["action"] == "route_to_domains"
    assert len(multi["routes"]) == 2
    assert multi["routes"][0]["domain"] == "IT"
    assert multi["routes"][1]["domain"] == "FINANCE"


async def test_classify_query_local_model_single_multi_and_oos(monkeypatch):
    fake_encoder = MagicMock()
    fake_encoder.encode.return_value = [[0.1, 0.2]]
    fake_clf = MagicMock()
    fake_mlb = MagicMock()

    monkeypatch.setattr(classifier, "_get_local_model", lambda: True)
    monkeypatch.setattr(classifier, "_encoder", fake_encoder)
    monkeypatch.setattr(classifier, "_local_clf", fake_clf)
    monkeypatch.setattr(classifier, "_local_mlb", fake_mlb)

    fake_clf.predict_proba.return_value = np.array([[0.85, 0.05]])
    fake_mlb.inverse_transform.return_value = [("HR/leave_balance",)]
    res_single = await classifier.classify_query("How many leaves do I have?")
    assert res_single.status == "single_intent"
    assert res_single.intents[0].domain == "HR"
    assert res_single.intents[0].intent == "leave_balance"

    fake_clf.predict_proba.return_value = np.array([[0.60, 0.55]])
    fake_mlb.inverse_transform.return_value = [("IT/vpn_troubleshooting", "HR/work_from_home")]
    res_multi = await classifier.classify_query("My VPN is broken and can I WFH?")
    assert res_multi.status == "multi_intent"
    assert {i.domain for i in res_multi.intents} == {"IT", "HR"}

    fake_clf.predict_proba.return_value = np.array([[0.05, 0.05]])
    fake_mlb.inverse_transform.return_value = [()]
    res_oos = await classifier.classify_query("What is the weather today?")
    assert res_oos.status == "out_of_scope"


async def test_classify_query_fallback_to_zero_shot_and_ollama(monkeypatch):
    monkeypatch.setattr(classifier, "_get_local_model", lambda: False)

    with patch(
        "app.orchestration.classifier.classify_zero_shot",
        return_value=ZeroShotResult(domain_scores=[("HR", 0.1)], decision="out_of_scope"),
    ):
        res = await classifier.classify_query("Tell me a joke")
        assert res.status == "out_of_scope"

    with patch(
        "app.orchestration.classifier.classify_zero_shot",
        return_value=ZeroShotResult(
            domain_scores=[("IT", 0.9), ("HR", 0.1)],
            decision="single_intent",
            primary_domain="IT",
        ),
    ):
        res = await classifier.classify_query("I forgot my VPN password")
        assert res.status == "single_intent"
        assert res.intents[0].domain == "IT"

    ollama_payload = json.dumps({
        "status": "multi_intent",
        "intents": [
            {"domain": "HR", "intent": "work_from_home", "query": "work from home"},
            {"domain": "FINANCE", "intent": "travel_reimbursement", "query": "travel claim"},
        ],
        "clarification_question": "",
    })
    with patch(
        "app.orchestration.classifier.classify_zero_shot",
        return_value=ZeroShotResult(domain_scores=[("HR", 0.4)], decision="defer_to_llm"),
    ), patch.object(
        classifier.llm_service,
        "generate_structured",
        new_callable=AsyncMock,
        return_value=ollama_payload,
    ):
        res = await classifier.classify_query("Can I work from home and claim travel?")
        assert res.status == "multi_intent"
        assert len(res.intents) == 2


async def test_ollama_malformed_json_raises_runtime_error():
    with patch.object(
        classifier.llm_service,
        "generate_structured",
        new_callable=AsyncMock,
        return_value="not-valid-json",
    ):
        with pytest.raises(RuntimeError, match="invalid JSON"):
            await classifier._classify_via_ollama("ambiguous query")

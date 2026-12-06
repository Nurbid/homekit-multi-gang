"""Offline tests for validation and state semantics."""

import pytest

from mg_under_test.model import (
    members_from_labels, state_to_bool, validate_address, validate_entities, validate_name,
)


def test_names_and_order():
    entities = ["switch.north", "switch.east", "switch.south", "switch.west"]
    assert members_from_labels(entities, "NORTH\nEAST\nSOUTH\nWEST") == [
        {"entity_id": entity, "name": label}
        for entity, label in zip(entities, ["NORTH", "EAST", "SOUTH", "WEST"], strict=True)
    ]


def test_allow_helpers_and_switches():
    assert validate_entities(["switch.one", "input_boolean.two"]) == ["switch.one", "input_boolean.two"]


@pytest.mark.parametrize("entities", [
    ["switch.one"],
    [f"switch.gang_{n}" for n in range(9)],
    ["switch.one", "switch.one"],
    ["switch.one", "light.two"],
    ["switch.one", "switch.two.more"],
])
def test_reject_invalid_members(entities):
    with pytest.raises(ValueError):
        validate_entities(entities)


@pytest.mark.parametrize("labels", ["Living", "North\nnorth", "Living\n ", "Living\n" + "x" * 65])
def test_reject_invalid_labels(labels):
    with pytest.raises(ValueError):
        members_from_labels(["switch.one", "switch.two"], labels)


@pytest.mark.parametrize("state, result", [("on", True), ("off", False), ("unknown", None), ("unavailable", None), (None, None)])
def test_states(state, result):
    assert state_to_bool(state) is result


@pytest.mark.parametrize("ip", ["127.0.0.1", "0.0.0.0", "224.0.0.251", "::1", "169.254.1.1", "not-an-ip"])
def test_reject_bad_addresses(ip):
    with pytest.raises(ValueError):
        validate_address(ip)


def test_valid_address():
    assert validate_address(" 192.168.1.10 ") == "192.168.1.10"


def test_valid_name():
    assert validate_name(" Zones ") == "Zones"


@pytest.mark.parametrize("name", ["A", "- -", "abc\nxyz", "x" * 26])
def test_bad_name(name):
    with pytest.raises(ValueError):
        validate_name(name)

"""Tests for VNC console port allocation and pre-flight."""

import socket
from types import SimpleNamespace

import pytest

from vmocs.error import HypervisorError
from vmocs.hypervisor import ALLOC_TOKEN, VNC_BASE_PORT, resolve_vnc_console


PORT_RANGE = [5950, 6010]
NETWORK = {'vnc-port-range': PORT_RANGE}


def _template(**overrides):
    settings = dict(display='vnc', vnc_port=None, vnc_bind='127.0.0.1')
    settings.update(overrides)
    return SimpleNamespace(**settings)


def test_no_console_without_a_vnc_display():
    assert resolve_vnc_console(_template(display='none'), NETWORK) is None


def test_unset_port_is_allocated_rather_than_derived_from_the_pid():
    console = resolve_vnc_console(_template(), NETWORK)

    assert PORT_RANGE[0] <= console['port'] < PORT_RANGE[1]
    assert console['display'] == console['port'] - VNC_BASE_PORT


def test_alloc_token_is_accepted():
    console = resolve_vnc_console(_template(vnc_port=ALLOC_TOKEN), NETWORK)

    assert PORT_RANGE[0] <= console['port'] < PORT_RANGE[1]


def test_allocation_avoids_reserved_ports():
    console = resolve_vnc_console(
        _template(), NETWORK, reserved={PORT_RANGE[0]})

    assert console['port'] != PORT_RANGE[0]


def test_fixed_port_is_passed_through():
    console = resolve_vnc_console(_template(vnc_port=5912), NETWORK)

    assert console == {'port': 5912, 'bind': '127.0.0.1', 'display': 12}


def test_fixed_port_already_bound_is_named_instead_of_timing_out():
    """Previously this surfaced only as a 30s QMP socket timeout."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as held:
        held.bind(('127.0.0.1', 0))
        held.listen(1)
        port = held.getsockname()[1]

        with pytest.raises(HypervisorError, match=f'vnc-port {port} is already in use'):
            resolve_vnc_console(_template(vnc_port=port), NETWORK)


def test_conflict_message_points_at_the_alloc_token():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as held:
        held.bind(('127.0.0.1', 0))
        held.listen(1)
        port = held.getsockname()[1]

        with pytest.raises(HypervisorError, match=r'\{alloc\}'):
            resolve_vnc_console(_template(vnc_port=port), NETWORK)


def test_fixed_port_colliding_with_a_reserved_port_is_rejected():
    with pytest.raises(HypervisorError, match='already in use'):
        resolve_vnc_console(
            _template(vnc_port=5912), NETWORK, reserved={5912})


def test_port_below_the_vnc_base_is_rejected():
    with pytest.raises(HypervisorError, match='below the VNC base port'):
        resolve_vnc_console(_template(vnc_port=22), NETWORK)


def test_non_numeric_port_is_rejected():
    with pytest.raises(HypervisorError, match='must be a port number'):
        resolve_vnc_console(_template(vnc_port='nonsense'), NETWORK)


def test_bind_defaults_to_every_interface_and_warns(caplog):
    console = resolve_vnc_console(_template(vnc_bind=None), NETWORK)

    assert console['bind'] == '0.0.0.0'
    assert 'reachable from outside this node' in caplog.text


def test_loopback_bind_is_not_warned_about(caplog):
    resolve_vnc_console(_template(vnc_bind='127.0.0.1'), NETWORK)

    assert 'reachable from outside this node' not in caplog.text


def test_port_range_falls_back_to_the_conventional_vnc_span():
    console = resolve_vnc_console(_template(), {})

    assert 5910 <= console['port'] < 6010


def test_two_consecutive_launches_get_distinct_ports():
    """The probe socket closes before use, so the caller must reserve."""
    first = resolve_vnc_console(_template(), NETWORK)
    second = resolve_vnc_console(
        _template(), NETWORK, reserved={first['port']})

    assert first['port'] != second['port']

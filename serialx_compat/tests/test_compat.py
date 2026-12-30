"""Tests for the pyserial compatibility shim package."""

from __future__ import annotations

from collections.abc import Callable, Iterator
import os

import pytest
import serial
import serial.serialutil
import serial.tools
import serial.tools.list_ports
import serial.tools.list_ports_common
import serial_asyncio
import serial_asyncio_fast

import serialx

# `serial.Serial` is the platform's concrete class at runtime but abstract to mypy
SerialFactory: Callable[..., serialx.BaseSerial] = serial.Serial


def test_serial_exports_versions_and_core_symbols() -> None:
    """Serial module exposes expected symbols and version attributes."""
    assert serial.__version__ == serial.VERSION
    assert isinstance(serial.VERSION, str)
    assert hasattr(serial, "Serial")
    assert hasattr(serial, "serial_for_url")


def test_serial_submodules_are_importable() -> None:
    """Serial package submodules expected by pyserial users import correctly."""
    assert hasattr(serial.tools.list_ports, "comports")


def test_serial_asyncio_exports_versions_and_core_symbols() -> None:
    """serial_asyncio module exposes expected symbols and version attributes."""
    assert serial_asyncio.__version__ == serial_asyncio.VERSION
    assert isinstance(serial_asyncio.VERSION, str)
    assert hasattr(serial_asyncio, "create_serial_connection")
    assert hasattr(serial_asyncio, "open_serial_connection")
    assert hasattr(serial_asyncio, "SerialTransport")


def test_serial_asyncio_fast_exports_versions_and_core_symbols() -> None:
    """serial_asyncio_fast module exposes expected symbols and version attributes."""
    assert serial_asyncio_fast.__version__ == serial_asyncio_fast.VERSION
    assert isinstance(serial_asyncio_fast.VERSION, str)
    assert hasattr(serial_asyncio_fast, "create_serial_connection")
    assert hasattr(serial_asyncio_fast, "open_serial_connection")
    assert hasattr(serial_asyncio_fast, "SerialTransport")


def test_compat_serial_from_url_wraps_exceptions() -> None:
    """`serial.Serial.from_url` wraps underlying exceptions as `SerialException`."""
    port = serial.Serial.from_url("/nonexistent/serialx-compat/path")

    with pytest.raises(serial.SerialException) as exc_info:
        port.open()

    assert isinstance(exc_info.value.__cause__, FileNotFoundError)


def test_compat_serial_for_url_wraps_exceptions() -> None:
    """`serial.serial_for_url` wraps underlying exceptions as `SerialException`."""
    port = serial.serial_for_url("/nonexistent/serialx-compat/path")

    with pytest.raises(serial.SerialException) as exc_info:
        port.open()

    assert isinstance(exc_info.value.__cause__, FileNotFoundError)


@pytest.fixture(name="pty_path")
def pty_path_fixture() -> Iterator[str]:
    """Path of a pseudoterminal that can be opened as a serial port."""
    controller, port = os.openpty()

    try:
        yield os.ttyname(port)
    finally:
        os.close(port)
        os.close(controller)


@pytest.mark.parametrize("keyword", [False, True])
def test_compat_constructor_opens_port(pty_path: str, keyword: bool) -> None:
    """`serial.Serial(port)` opens the port immediately, like pyserial."""
    port = SerialFactory(port=pty_path) if keyword else SerialFactory(pty_path)

    try:
        assert port.isOpen()
    finally:
        port.close()


def test_compat_constructor_context_manager(pty_path: str) -> None:
    """An already open port works as a context manager and can be re-entered."""
    with SerialFactory(pty_path) as port:
        assert port.isOpen()

    assert not port.isOpen()

    with port:
        assert port.isOpen()

    assert not port.isOpen()


def test_compat_constructor_without_port_stays_closed() -> None:
    """`serial.Serial()` without a port is not opened."""
    assert not SerialFactory().isOpen()


def test_compat_constructor_do_not_open(pty_path: str) -> None:
    """`do_not_open=True` leaves the port closed until `open()` is called."""
    port = SerialFactory(pty_path, do_not_open=True)
    assert not port.isOpen()

    port.open()
    assert port.isOpen()
    port.close()


def test_compat_constructor_wraps_exceptions() -> None:
    """Failing to open the port in the constructor raises `SerialException`."""
    with pytest.raises(serial.SerialException) as exc_info:
        SerialFactory("/nonexistent/serialx-compat/path")

    assert isinstance(exc_info.value.__cause__, FileNotFoundError)


def test_serialx_serial_does_not_wrap_exceptions() -> None:
    """The underlying `serialx.Serial` leaves the original exception untouched."""
    port = serialx.Serial.from_url("/nonexistent/serialx-compat/path")

    with pytest.raises(FileNotFoundError):
        port.open()

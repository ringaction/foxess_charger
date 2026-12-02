"""Minimal asyncio Modbus TCP client for the FoxESS EV Charger.

- one persistent TCP connection, re-established automatically after errors
- requests are serialized with a lock (the charger / evcc proxy handle one request at a time)
- proper MBAP framing (reads exactly the announced length, checks transaction id)
"""
from __future__ import annotations

import asyncio
import logging
import struct

_LOGGER = logging.getLogger(__name__)

FC_READ_HOLDING = 0x03
FC_WRITE_MULTIPLE = 0x10

EXCEPTION_TEXT = {
    0x01: "illegal function",
    0x02: "illegal data address",
    0x03: "illegal data value",
    0x04: "server device failure",
    0x06: "server device busy",
}


class FoxESSModbusError(Exception):
    """Communication or protocol error."""


class FoxESSModbusException(FoxESSModbusError):
    """The charger answered with a Modbus exception."""

    def __init__(self, function: int, code: int) -> None:
        self.code = code
        super().__init__(
            f"Modbus exception 0x{code:02X} ({EXCEPTION_TEXT.get(code, 'unknown')}) for FC 0x{function:02X}"
        )


class FoxESSModbusClient:
    """Async Modbus TCP client."""

    def __init__(self, host: str, port: int, unit_id: int, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self._timeout = timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._lock = asyncio.Lock()
        self._tid = 0

    async def _connect(self) -> None:
        if self._writer is not None and not self._writer.is_closing():
            return
        _LOGGER.debug("Connecting to %s:%s", self.host, self.port)
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), self._timeout
            )
        except (OSError, asyncio.TimeoutError) as err:
            raise FoxESSModbusError(f"Cannot connect to {self.host}:{self.port}: {err}") from err

    async def close(self) -> None:
        """Close the connection."""
        async with self._lock:
            await self._close_unlocked()

    async def _close_unlocked(self) -> None:
        writer, self._reader, self._writer = self._writer, None, None
        if writer is not None:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

    async def _request(self, pdu: bytes) -> bytes:
        """Send one PDU and return the response PDU. Retries once on a broken connection."""
        async with self._lock:
            for attempt in (1, 2):
                try:
                    await self._connect()
                    return await asyncio.wait_for(self._transact(pdu), self._timeout)
                except FoxESSModbusException:
                    raise
                except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, FoxESSModbusError) as err:
                    await self._close_unlocked()
                    if attempt == 2:
                        raise FoxESSModbusError(f"Request to {self.host}:{self.port} failed: {err!r}") from err
                    _LOGGER.debug("Request failed (%r), reconnecting", err)
        raise FoxESSModbusError("unreachable")

    async def _transact(self, pdu: bytes) -> bytes:
        assert self._reader is not None and self._writer is not None
        self._tid = (self._tid + 1) & 0xFFFF
        tid = self._tid
        self._writer.write(struct.pack(">HHHB", tid, 0, len(pdu) + 1, self.unit_id) + pdu)
        await self._writer.drain()
        while True:
            header = await self._reader.readexactly(7)
            r_tid, proto, length, _unit = struct.unpack(">HHHB", header)
            body = await self._reader.readexactly(length - 1)
            if proto != 0:
                raise FoxESSModbusError(f"Unexpected protocol id {proto}")
            if r_tid != tid:
                _LOGGER.debug("Discarding stale response tid=%s (expected %s)", r_tid, tid)
                continue
            if body[0] & 0x80:
                raise FoxESSModbusException(body[0] & 0x7F, body[1])
            return body

    async def read_registers(self, address: int, count: int) -> list[int]:
        """Read holding registers (FC 0x03)."""
        body = await self._request(struct.pack(">BHH", FC_READ_HOLDING, address, count))
        byte_count = body[1]
        if byte_count != 2 * count or len(body) < 2 + byte_count:
            raise FoxESSModbusError(f"Short response reading 0x{address:04X}: {body.hex()}")
        return list(struct.unpack(f">{count}H", body[2 : 2 + byte_count]))

    async def write_register(self, address: int, value: int) -> None:
        """Write one read/write register (FC 0x10, as required by the protocol for R/W registers)."""
        body = await self._request(struct.pack(">BHHBH", FC_WRITE_MULTIPLE, address, 1, 2, value))
        if len(body) < 5 or struct.unpack(">HH", body[1:5]) != (address, 1):
            raise FoxESSModbusError(f"Unexpected write response: {body.hex()}")

    async def read_ascii(self, address: int, count: int) -> str:
        """Read an ASCII string stored in `count` registers."""
        regs = await self.read_registers(address, count)
        raw = b"".join(struct.pack(">H", r) for r in regs)
        return raw.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()

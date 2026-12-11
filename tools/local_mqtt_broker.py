"""Lightweight zero-dependency local MQTT broker for Windows/offline lab runs.

Supports MQTT 3.1.1 (used by paho-mqtt default) CONNECT, SUBSCRIBE (+/# wildcards),
PUBLISH (QoS 0/1), PINGREQ, and DISCONNECT on 127.0.0.1:1883.
"""

import asyncio
import logging
import signal
import sys

logging.basicConfig(
    level=logging.INFO,
    format="[Broker] %(message)s",
)
log = logging.getLogger("local_mqtt_broker")


def topic_matches(pattern: str, topic: str) -> bool:
    """Match an MQTT subscription filter (+ and #) against a topic."""
    pat_parts = pattern.split("/")
    top_parts = topic.split("/")
    for i, pat in enumerate(pat_parts):
        if pat == "#":
            return True
        if i >= len(top_parts):
            return False
        if pat != "+" and pat != top_parts[i]:
            return False
    return len(pat_parts) == len(top_parts)


def encode_remaining_length(length: int) -> bytes:
    """Encode MQTT variable-length integer."""
    out = bytearray()
    while True:
        byte = length % 128
        length //= 128
        if length > 0:
            byte |= 0x80
        out.append(byte)
        if length == 0:
            break
    return bytes(out)


async def read_remaining_length(reader: asyncio.StreamReader) -> int:
    """Read MQTT variable-length integer from stream."""
    multiplier = 1
    value = 0
    while True:
        byte = (await reader.readexactly(1))[0]
        value += (byte & 127) * multiplier
        if (byte & 128) == 0:
            return value
        multiplier *= 128


def build_publish_packet(topic: str, payload: bytes) -> bytes:
    """Build a QoS 0 MQTT PUBLISH packet."""
    topic_bytes = topic.encode("utf-8")
    body = len(topic_bytes).to_bytes(2, "big") + topic_bytes + payload
    return b"\x30" + encode_remaining_length(len(body)) + body


class LocalMQTTBroker:
    """In-memory MQTT pub/sub broker."""

    def __init__(self) -> None:
        # client_id -> (writer, set of topic filters)
        self.clients: dict[str, tuple[asyncio.StreamWriter, set[str]]] = {}

    async def handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        client_id = None
        try:
            while True:
                header = await reader.read(1)
                if not header:
                    break
                pkt_type = header[0] >> 4
                flags = header[0] & 0x0F
                rem_len = await read_remaining_length(reader)
                body = await reader.readexactly(rem_len) if rem_len > 0 else b""

                if pkt_type == 1:  # CONNECT
                    # Protocol name length (2) + name + level (1) + flags (1) + keepalive (2)
                    proto_len = int.from_bytes(body[0:2], "big")
                    offset = 2 + proto_len + 4
                    cid_len = int.from_bytes(body[offset : offset + 2], "big")
                    offset += 2
                    client_id = body[offset : offset + cid_len].decode("utf-8", errors="replace") or f"anon-{id(writer)}"

                    # Kick previous connection with same client_id (standard MQTT behavior)
                    if client_id in self.clients:
                        old_writer, _ = self.clients[client_id]
                        if old_writer is not writer:
                            old_writer.close()

                    self.clients[client_id] = (writer, set())
                    log.info("Client connected: %s", client_id)
                    writer.write(b"\x20\x02\x00\x00")  # CONNACK: accepted
                    await writer.drain()

                elif pkt_type == 3:  # PUBLISH
                    qos = (flags >> 1) & 0x03
                    topic_len = int.from_bytes(body[0:2], "big")
                    topic = body[2 : 2 + topic_len].decode("utf-8", errors="replace")
                    pos = 2 + topic_len
                    packet_id = None
                    if qos > 0:
                        packet_id = body[pos : pos + 2]
                        pos += 2
                    payload = body[pos:]

                    if qos == 1 and packet_id is not None:
                        writer.write(b"\x40\x02" + packet_id)  # PUBACK
                        await writer.drain()

                    out_pkt = build_publish_packet(topic, payload)
                    for sub_writer, subs in list(self.clients.values()):
                        if any(topic_matches(pat, topic) for pat in subs):
                            try:
                                sub_writer.write(out_pkt)
                                await sub_writer.drain()
                            except Exception:
                                pass

                elif pkt_type == 8:  # SUBSCRIBE
                    packet_id = body[0:2]
                    pos = 2
                    return_codes = bytearray()
                    subs = self.clients.get(client_id, (writer, set()))[1]
                    while pos < len(body):
                        t_len = int.from_bytes(body[pos : pos + 2], "big")
                        pos += 2
                        topic_filter = body[pos : pos + t_len].decode("utf-8", errors="replace")
                        pos += t_len
                        req_qos = body[pos] & 0x03
                        pos += 1
                        subs.add(topic_filter)
                        return_codes.append(min(req_qos, 1))
                        log.info("%s subscribed to %s", client_id, topic_filter)

                    suback_body = packet_id + bytes(return_codes)
                    writer.write(b"\x90" + encode_remaining_length(len(suback_body)) + suback_body)
                    await writer.drain()

                elif pkt_type == 12:  # PINGREQ
                    writer.write(b"\xD0\x00")  # PINGRESP
                    await writer.drain()

                elif pkt_type == 14:  # DISCONNECT
                    break

        except (asyncio.IncompleteReadError, ConnectionResetError, BrokenPipeError):
            pass
        except Exception as exc:
            log.warning("Client %s error: %s", client_id, exc)
        finally:
            if client_id and client_id in self.clients and self.clients[client_id][0] is writer:
                del self.clients[client_id]
                log.info("Client disconnected: %s", client_id)
            writer.close()


async def main() -> None:
    broker = LocalMQTTBroker()
    server = await asyncio.start_server(broker.handle_client, "127.0.0.1", 1883)
    log.info("Local MQTT Broker listening on 127.0.0.1:1883")

    stop_event = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            asyncio.get_running_loop().add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    async with server:
        try:
            await server.serve_forever()
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Stopped.")
        sys.exit(0)

"""Remise en ordre des paquets et demandes de renvoi (firmware 0.7.0 et plus).

Chaque scan porte un numéro et sa séquence part de 0 : un trou, même au tout
début, se voit. Les paquets en avance attendent que le trou soit comblé, puis
tout ressort dans l'ordre. Les firmwares plus anciens n'ont pas de numéro de
scan : leurs paquets passent tels quels.
"""

from __future__ import annotations

import struct

from lidar_host import FLAG_SCAN_END, HEADER_SIZE, PACKET_MAGIC, PROTOCOL_VERSION

REQUEST_MAGIC = 0x5152444C  # "LDRQ"
MAX_RANGES = 32
REQUEST_EVERY_S = 0.25   # entre deux demandes pour un trou
TAIL_EVERY_S = 1.0       # silence avant de demander la suite
GIVE_UP_S = 5.0          # trou sans aucun progrès, alors que la liaison marche
MAX_HELD = 20_000        # paquets en attente, garde-fou mémoire

_HEAD = struct.Struct("<IHHIH")
_REQUEST = struct.Struct("<IHH")
_RANGE = struct.Struct("<II")


class Reassembler:
    def __init__(self) -> None:
        self.scan_id = 0
        self.expected = 0
        self.done = False        # paquet de fin livré, ou scan abandonné
        self.recovered = 0       # paquets obtenus après coup
        self._held: dict[int, bytes] = {}
        self._asked: set[int] = set()
        self._last_rx = 0.0
        self._last_request = 0.0
        self._progress = 0.0

    @property
    def active(self) -> bool:
        return self.scan_id != 0 and not self.done

    def feed(self, data: bytes, now: float) -> list[bytes]:
        """Ajoute un datagramme ; renvoie ceux à traiter, dans l'ordre."""
        if len(data) < HEADER_SIZE:
            return []
        magic, version, flags, seq, _ = _HEAD.unpack_from(data)
        if magic != PACKET_MAGIC or version != PROTOCOL_VERSION:
            return []
        scan_id = flags >> 8
        if scan_id == 0:
            return [data]

        out: list[bytes] = []
        if scan_id != self.scan_id:
            out = self.flush()
            self.__init__()
            self.scan_id = scan_id
            self._progress = now
        self._last_rx = now
        if self.done or seq < self.expected or seq in self._held:
            return out
        if not self._held and seq > self.expected:
            self._progress = now          # le trou vient d'apparaître
        if seq in self._asked:
            self._asked.discard(seq)
            self.recovered += 1
            self._progress = now
        self._held[seq] = data
        if len(self._held) > MAX_HELD:
            self.expected = min(self._held)
        return out + self._release()

    def _release(self) -> list[bytes]:
        out = []
        while not self.done and (data := self._held.pop(self.expected, None)) is not None:
            out.append(data)
            self.expected += 1
            if _HEAD.unpack_from(data)[2] & FLAG_SCAN_END:
                self.done = True
        if self.done:
            self._held.clear()
        return out

    def tick(self, now: float) -> tuple[list[bytes], bytes | None]:
        """À appeler souvent : paquets libérés par abandon d'un trou, et demande à envoyer."""
        if not self.active:
            return [], None
        if not self._held:
            # Rien ne manque, mais la fin a pu se perdre : demander la suite.
            if now - max(self._last_rx, self._last_request) < TAIL_EVERY_S:
                return [], None
            return [], self._request([(self.expected, 0)], now)

        out: list[bytes] = []
        # Le scanner répond mais ne fournit plus rien : il n'a plus ces paquets.
        if now - self._progress > GIVE_UP_S and now - self._last_rx < 1.0:
            self.expected = min(self._held)
            self._progress = now
            out = self._release()
            if not self._held:
                return out, None
        if now - self._last_request < REQUEST_EVERY_S:
            return out, None
        # Le dernier paquet reçu est redemandé aussi : le scanner l'a forcément,
        # donc son retour prouve que la liaison marche même si le reste est perdu.
        ranges, start = [(max(self._held), 1)], self.expected
        for seq in sorted(self._held):
            if seq > start:
                ranges.append((start, seq - start))
                if len(ranges) == MAX_RANGES:
                    break
            start = seq + 1
        return out, self._request(ranges, now)

    def _request(self, ranges: list[tuple[int, int]], now: float) -> bytes:
        self._last_request = now
        for first, count in ranges:
            # Une plage ouverte ne compte pas comme un trou connu.
            self._asked.update(range(first, first + min(count, MAX_HELD)))
        return _REQUEST.pack(REQUEST_MAGIC, self.scan_id, len(ranges)) + b"".join(
            _RANGE.pack(*r) for r in ranges)

    def flush(self) -> list[bytes]:
        """Abandonne le scan : rend ce qui attendait, trous compris."""
        out = []
        while self._held and not self.done:
            self.expected = min(self._held)
            out += self._release()
        self.done = True
        return out

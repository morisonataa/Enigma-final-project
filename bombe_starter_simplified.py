"""Phase 2 STUDENT STARTER: simplified, Bombe-inspired Enigma cryptanalysis.

Uses the historical Enigma I rotor wirings and Phase 1's *simplified* model:
all rings fixed at A, three rotors I/II/III, Reflector B, correct double-stepping.

Important historical distinction: this is a SOFTWARE TEACHING MODEL, not an
accurate electrical/emulation model of a Turing-Welchman Bombe. In particular
its full-stepping rotor core and partial plugboard propagation are pedagogical
choices. A returned stop is a HYPOTHESIS, not a proven complete Enigma key.

Complete TODOs 1-7. This depends on your COMPLETED Phase 1 starter module.

Run public tests:
    python -m unittest -v test_bombe_public_simplified.py

Examples in docstrings describe expected results and may fail until TODOs
have been completed. Python 3.10+; standard library only.
"""
from __future__ import annotations

from collections import Counter
from itertools import permutations, product

from enigma_starter_simplified import (
    ALPHABET, ROTOR_SPECS, REFLECTOR_B,
    Rotor, Reflector, make_machine,
)


def normalize(text: str) -> str:
    """Uppercase and keep ASCII A-Z only.

    >>> normalize('Weather report: 06:30!')
    'WEATHERREPORT'
    """
    if not isinstance(text, str):
        raise ValueError('Expected text')
    return ''.join(c for c in text.upper() if c in ALPHABET)


def crib_alignments(ciphertext: str, crib: str) -> list[int]:
        ciphertext = normalize(ciphertext)
        crib = normalize(crib)

        if not crib or len(crib) > len(ciphertext):
            return []

        alignments = []

        for offset in range(len(ciphertext) - len(crib) + 1):
            section = ciphertext[offset:offset + len(crib)]

            if all(c != p for c, p in zip(section, crib)):
                alignments.append(offset)

        return alignments


class CribMenu:
    """A crib aligned against intercepted ciphertext, stored as letter edges.

    Each edge is (absolute_message_index, plaintext_letter, ciphertext_letter).
    The graph links plaintext and ciphertext letters, but edge labels preserve
    message position because each position has a DIFFERENT rotor permutation.

    >>> m = CribMenu('QAZB', 'HI', 1)
    >>> m.edges
    ((1, 'H', 'A'), (2, 'I', 'Z'))
    """
    def __init__(self, ciphertext: str, crib: str, offset: int):
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        if not self._crib:
            raise ValueError('Crib must contain letters')
        if not isinstance(offset, int) or offset not in crib_alignments(self._ciphertext, self._crib):
            raise ValueError('Offset out of bounds or self-encryption collision')
        self._offset = offset
        self._edges = tuple((offset+j, p, c)
                            for j, (p, c) in enumerate(zip(self._crib, self._ciphertext[offset:offset+len(self._crib)])))

    @property
    def offset(self) -> int:
        return self._offset

    @property
    def edges(self) -> tuple[tuple[int, str, str], ...]:
        return self._edges

    @property
    def crib(self) -> str:
        return self._crib

    def degrees(self) -> dict[str, int]:
        degree = {}

        for _, plain, cipher in self._edges:
            degree[plain] = degree.get(plain, 0) + 1
            degree[cipher] = degree.get(cipher, 0) + 1

        return degree

    def suggested_test_letter(self) -> str:
        degree = self.degrees()
        return min(degree, key=lambda letter: (-degree[letter], letter))


def _core_tables(order: tuple[str, str, str], positions: str, last_index: int) -> list[tuple[int, ...]]:
        if len(order) != 3 or len(set(order)) != 3:
            raise ValueError("Order must contain three distinct rotors")

        if not isinstance(positions, str) or len(positions) != 3:
            raise ValueError("Positions must contain three letters")

        positions = positions.upper()

        rotors = []
        for name, letter in zip(order, positions):
            if name not in ROTOR_SPECS:
                raise ValueError(f"Unknown rotor: {name}")

            wiring, notch = ROTOR_SPECS[name]
            rotors.append(Rotor(name, wiring, notch, position=letter))

        left, middle, right = rotors
        reflector = Reflector(REFLECTOR_B)

        tables = []

        for _ in range(last_index + 1):

            middle_at_notch = middle.at_notch
            right_at_notch = right.at_notch

       
            right.advance()

            if right_at_notch or middle_at_notch:
                middle.advance()

            if middle_at_notch:
                left.advance()


            table = []

            for x in range(26):
                signal = right.forward(x)
                signal = middle.forward(signal)
                signal = left.forward(signal)

                signal = reflector.reflect(signal)

                signal = left.backward(signal)
                signal = middle.backward(signal)
                signal = right.backward(signal)

                table.append(signal)

            tables.append(tuple(table))

        return tables


def _assign(mapping: dict[str, str], a: str, b: str) -> bool:
    """Try to extend an involution with a <-> b; raise on contradiction."""
    if mapping.get(a, b) != b or mapping.get(b, a) != a:
        raise ValueError('Contradictory plugboard assignment')
    changed = (a not in mapping or b not in mapping)
    mapping[a] = b
    mapping[b] = a
    return changed


def _pair_count(mapping: dict[str, str]) -> int:
    return sum(a < b for a, b in mapping.items())


class BombeSimulator:
    """Search rotor settings and propagate crib-derived plugboard constraints.

    Core search is exhaustive only when the plugboard is disabled. The
    Bombe-inspired method tests ONE guessed plugboard partner for a letter in
    the menu and propagates deductions; it does NOT search every still-unknown
    plugboard connection. Therefore 'stops' are *partial* hypotheses.
    """
    def __init__(self, ciphertext: str, crib: str):
        self._ciphertext = normalize(ciphertext)
        self._crib = normalize(crib)
        if not self._crib:
            raise ValueError('Crib must contain at least one letter')

    @property
    def ciphertext(self) -> str:
        return self._ciphertext

    @property
    def crib(self) -> str:
        return self._crib

    def alignments(self) -> list[int]:
        return crib_alignments(self._ciphertext, self._crib)

    def menu(self, offset: int) -> CribMenu:
        return CribMenu(self._ciphertext, self._crib, offset)

    def search_no_plugboard(self, orders=None, offsets=None, positions=None) -> list[tuple[tuple[str, str, str], str, int]]:
                if orders is None:
                    orders = permutations(("I", "II", "III"))

                if offsets is None:
                    offsets = self.alignments()

                if positions is None:
                    positions = (
                        a + b + c
                        for a, b, c in product(ALPHABET, repeat=3)
                    )

                orders = tuple(orders)
                offsets = tuple(offsets)
                positions = tuple(positions)

                matches = []

                for order in orders:
                    for windows in positions:
                        machine = make_machine(
                            positions=windows,
                            pairs=(),
                        order=order
                        )

                        plaintext = machine.process_text(self._ciphertext)

                        for offset in offsets:
                            section = plaintext[offset:offset + len(self._crib)]

                            if section == self._crib:
                                matches.append((tuple(order), windows, offset))

                return matches

    def propagate(self, menu: CribMenu, order: tuple[str, str, str], positions: str,
                  test_letter: str, guessed_partner: str, max_pairs: int = 10) -> dict:
        if test_letter not in ALPHABET or guessed_partner not in ALPHABET:
            raise ValueError("Invalid plugboard letter")

        if not isinstance(max_pairs, int) or max_pairs < 0:
            raise ValueError("max_pairs must be non-negative")

        last_index = max(index for index, _, _ in menu.edges)
        tables = _core_tables(order, positions, last_index)

        mapping = {}
        _assign(mapping, test_letter, guessed_partner)

        if _pair_count(mapping) > max_pairs:
            raise ValueError("Too many plugboard pairs")

        changed = True

        while changed:
            changed = False

            for index, plain, cipher in menu.edges:
                table = tables[index]

                if plain in mapping:
                    expected_cipher = table[ord(mapping[plain]) - 65]

                    if _assign(mapping, cipher, chr(expected_cipher + 65)):
                        changed = True

                if cipher in mapping:
                    expected_plain = table[ord(mapping[cipher]) - 65]

                    if _assign(mapping, plain, chr(expected_plain + 65)):
                        changed = True

                if _pair_count(mapping) > max_pairs:
                    raise ValueError("Too many plugboard pairs")

        checked_edges = 0

        for index, plain, cipher in menu.edges:
            if plain in mapping and cipher in mapping:
                expected = tables[index][ord(mapping[plain]) - 65]

                if chr(expected + 65) != mapping[cipher]:
                    raise ValueError("Contradictory menu edge")

                checked_edges += 1

        pairs = tuple(
            sorted(
                a + b
                for a, b in mapping.items()
                if a < b
            )
        )

        fixed_letters = tuple(
            sorted(a for a, b in mapping.items() if a == b)
        )

        return {
            "mapping": mapping,
            "pairs": pairs,
            "fixed_letters": fixed_letters,
            "checked_edges": checked_edges,
            "unresolved_edges": len(menu.edges) - checked_edges,
        }

    def run_menu(self, menu: CribMenu, order: tuple[str, str, str],
                 positions_to_try, test_letter: str | None = None,
                 partners: str = ALPHABET, max_pairs: int = 10) -> list[dict]:
        
        if test_letter is None:
            test_letter = menu.suggested_test_letter()

        stops = []

        for positions in positions_to_try:
            for partner in partners:
                try:
                    info = self.propagate(
                        menu,
                        order,
                        positions,
                        test_letter,
                        partner,
                        max_pairs
                    )
                except ValueError:
                    continue

                stop = {
                    "order": tuple(order),
                    "positions": positions,
                    "test_letter": test_letter,
                    "guessed_partner": partner,
                    **info,
                }

                stops.append(stop)

        return stops



class CandidateChecker:
    """Verify FULL candidate configurations using the completed Phase 1 Enigma.

    A Bombe stop usually has only PARTIAL plugboard wiring; this checker
    requires a full hypothesized set of pairs before a conclusive crib test.
    """
    def __init__(self, ciphertext: str, crib: str, offset: int):
        self.menu = CribMenu(ciphertext, crib, offset)
        self._ciphertext = normalize(ciphertext)

    def check(self, order: tuple[str, str, str], positions: str, pairs=()) -> dict:

        machine = make_machine(
            positions=positions,
            pairs=pairs,
            order=order
        )

        plaintext = machine.process_text(self._ciphertext)

        offset = self.menu.offset
        crib = self.menu.crib

        section = plaintext[offset:offset + len(crib)]
        matches = section == crib

        return {
            "order": tuple(order),
            "positions": positions,
            "pairs": tuple(pairs),
            "plaintext": plaintext,
            "matches_crib": matches,
            "offset": offset,
        }


def main():
    """Run the classroom exercise after completing the TODO methods."""
    ciphertext = 'CLLRHUOGSYSDBJNMEBPBEVSGHYBSB'
    attack = BombeSimulator(ciphertext, 'WETTERVORHERSAGE')
    print('Phase 2 classroom intercept (synthetic data)')
    print('Ciphertext:', ciphertext)
    print('Plausible alignments:', attack.alignments())
    print('Use search_no_plugboard to recover all matching rotor positions.')


if __name__ == '__main__':
    main()

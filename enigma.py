"""Student starter: simplified three-rotor Enigma I simulator.

All rotor ring settings are fixed at A. Implement TODOs 1-8; do not add
ring-setting controls. Only Python 3.10+ and its standard library are needed.

How to use the examples in these docstrings
--------------------------------------------
A line beginning with ``>>>`` is a *doctest*: an example of what the completed
code should do. It is a specification and a small executable test, not a hint
that reveals the implementation. For example, ``swap(0) == 1`` means that an
input A (index 0) is connected to B (index 1).

After completing TODOs, run the examples with:

    python -m doctest -v enigma_starter_simplified.py

Run the more thorough public tests with:

    python -m unittest -v test_enigma_public_simplified.py

IMPORTANT: The doctests for unimplemented TODOs will FAIL at first. That is
expected! Work through TODOs progressively, rerunning doctest as you go.
"""

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ROTOR_SPECS = {
    "I": ("EKMFLGDQVZNTOWYHXUSPAIBRCJ", "Q"),
    "II": ("AJDKSIRUXBLHWTMCQGZNPYFVOE", "E"),
    "III": ("BDFHJLCPRTXVZNYEIWGAKMUSQO", "V"),
}
REFLECTOR_B = "YRUHQSLDPXNGOKMIEBFZCWVJAT"


def _index(letter):
    """Return the zero-based index of one uppercase letter A-Z.

    Args:
        letter: Exactly one uppercase ASCII letter, such as ``"C"``.

    Returns:
        An integer from 0 (A) through 25 (Z).

    Raises:
        ValueError: If the argument is not exactly one uppercase A-Z letter.

    Examples (provided implementation: these should pass immediately):
        >>> _index("A")
        0
        >>> _index("Z")
        25
        >>> _index("a")
        Traceback (most recent call last):
        ...
        ValueError: Expected one uppercase letter A-Z
    """
    if not isinstance(letter, str) or len(letter) != 1 or letter not in ALPHABET:
        raise ValueError("Expected one uppercase letter A-Z")
    return ord(letter) - ord("A")


def _permutation(wiring):
    """Validate a wiring string and convert it to a permutation of 0..25.

    The character at index 0 tells us where input A is connected, and so on.
    A valid rotor wiring contains every letter A-Z *exactly once*.

    Args:
        wiring: A 26-character permutation of uppercase A-Z.

    Returns:
        An immutable tuple of 26 zero-based output indices.

    Raises:
        ValueError: If any letter is missing, repeated, or invalid.

    Examples (provided implementation):
        >>> _permutation(ALPHABET)[:4]
        (0, 1, 2, 3)
        >>> _permutation(ROTOR_SPECS["I"][0])[:3]
        (4, 10, 12)
        >>> _permutation("A" * 26)
        Traceback (most recent call last):
        ...
        ValueError: Wiring must be a permutation of A-Z
    """
    if not isinstance(wiring, str) or len(wiring) != 26 or set(wiring) != set(ALPHABET):
        raise ValueError("Wiring must be a permutation of A-Z")
    return tuple(_index(letter) for letter in wiring)


class Plugboard:
    """Optional swaps at both ends of the Enigma electrical signal path.

    Each letter can appear in at most one pair. Unpaired letters map to
    themselves. ``swap`` accepts indices 0..25 rather than letters.

    The plugboard is *reciprocal*: if A swaps with B, B swaps with A.
    """

    def __init__(self, pairs=()):
        pairs = tuple(pairs)

        if len(pairs) > 10:
            raise ValueError("Too many plugboard pairs")

        mapping = list(range(26))
        used = set()
        normalized = []

        for pair in pairs:
            if not isinstance(pair, str) or len(pair) != 2:
                raise ValueError("Invalid plugboard pair")

            a, b = pair.upper()

            _index(a)
            _index(b)

            if a == b or a in used or b in used:
                raise ValueError("Plugboard letters must be distinct and unused")

            used.add(a)
            used.add(b)

            ia = _index(a)
            ib = _index(b)

            mapping[ia] = ib
            mapping[ib] = ia

            normalized.append("".join(sorted((a, b))))

        self._mapping = tuple(mapping)
        self._pairs = tuple(sorted(normalized))

    @property
    def pairs(self):
        return self._pairs

    def swap(self, signal):
        return self._mapping[signal]


class Rotor:
    """A wired substitution permutation that rotates between keypresses.

    ``position`` is a visible A-Z window letter and is the only rotor offset
    in this simplified model (ring settings are fixed at A). The stored
    forward and reverse wirings are *fixed*; rotation changes contact alignment.

    The ``notch`` is a turnover window letter, NOT a wiring character.
    """

    def __init__(self, name, wiring, notch, position="A"):
        """Create a rotor and compute the inverse permutation once.

        Args:
            name: Rotor identifier, e.g. ``"I"``.
            wiring: 26-letter fixed wiring permutation.
            notch: Window letter that triggers turnover, e.g. ``"Q"``.
            position: Starting visible window letter (default A).

        The position setter is used here to validate the initial position.

        Example:
            >>> rotor = Rotor("I", ROTOR_SPECS["I"][0], "Q", "D")
            >>> (rotor.name, rotor.position)
            ('I', 'D')
        """
        self._name = name
        self._forward = _permutation(wiring)
        inverse = [0] * 26
        for i, output in enumerate(self._forward):
            inverse[output] = i
        self._reverse = tuple(inverse)
        self._notch = _index(notch)
        self._position = 0
        self.position = position  # Calls the setter from TODO 2.

    @property
    def name(self):
        """Read-only identifier of this rotor (e.g. I, II, or III).

        >>> Rotor("I", ROTOR_SPECS["I"][0], "Q").name
        'I'
        """
        return self._name

    @property
    def position(self):
        return ALPHABET[self._position]

    @position.setter
    def position(self, letter):
        if not isinstance(letter, str) or len(letter) != 1:
            raise ValueError("Expected one uppercase letter A-Z")

        self._position = _index(letter.upper())

    @property
    def at_notch(self):
        return self._position == self._notch

    def advance(self):
        self._position = (self._position + 1) % 26

    def forward(self, signal):
        offset = self._position
        shifted = (signal + offset) % 26
        wired = self._forward[shifted]
        return (wired - offset) % 26

    def backward(self, signal):
        offset = self._position
        shifted = (signal + offset) % 26
        wired = self._reverse[shifted]
        return (wired - offset) % 26


class Reflector:
    """A fixed reflector whose contacts are connected in disjoint pairs.

    The reflector is an *involution*: reflecting twice yields the original
    contact. Unlike a rotor, it never steps and has no position setting.
    """

    def __init__(self, wiring):
        self._mapping = _permutation(wiring)

        for i in range(26):
            if self._mapping[i] == i or self._mapping[self._mapping[i]] != i:
                raise ValueError("Reflector must pair different contacts reciprocally")

    def reflect(self, signal):
        return self._mapping[signal]


class EnigmaMachine:
    """Combine three rotors, a reflector, and a plugboard into one machine.

    This is *composition*: EnigmaMachine delegates individual substitutions
    to its component objects and owns the overall stepping/signal sequence.
    All three rotors have fixed ring setting A.
    """

    def __init__(self, left, middle, right, reflector, plugboard):
        names = [left.name, middle.name, right.name]

        if len(set(names)) != 3:
            raise ValueError("Rotor types must be distinct")

        self._left = left
        self._middle = middle
        self._right = right
        self._reflector = reflector
        self._plugboard = plugboard

        names = ["I", "II", "III"]
        len(set(names)) == 3

    @property
    def positions(self):
        return (
            self._left.position
            + self._middle.position
            + self._right.position
        )

    def set_positions(self, letters):
        if not isinstance(letters, str) or len(letters) != 3:
            raise ValueError("Expected three uppercase letters A-Z")

        letters = letters.upper()

        for letter in letters:
            _index(letter)

        self._left.position = letters[0]
        self._middle.position = letters[1]
        self._right.position = letters[2]

    def _step_rotors(self):
        middle_at_notch = self._middle.at_notch
        right_at_notch = self._right.at_notch

        self._right.advance()

        if right_at_notch or middle_at_notch:
            self._middle.advance()

        if middle_at_notch:
            self._left.advance()

    def encipher_letter(self, letter):
        _index(letter.upper())

        self._step_rotors()

        signal = _index(letter.upper())

        signal = self._plugboard.swap(signal)

        signal = self._right.forward(signal)
        signal = self._middle.forward(signal)
        signal = self._left.forward(signal)

        signal = self._reflector.reflect(signal)

        signal = self._left.backward(signal)
        signal = self._middle.backward(signal)
        signal = self._right.backward(signal)

        signal = self._plugboard.swap(signal)

        return ALPHABET[signal]

    def process_text(self, message):
        result = ""

        for letter in message.upper():
            if letter in ALPHABET:
                result += self.encipher_letter(letter)

        return result


def make_machine(positions="AAA", pairs=(), order=("I", "II", "III")):
    """Create a configured machine from historical I/II/III rotor wirings.

    Provided for students; the rotor and component classes do the actual work.

    Args:
        positions: Three starting window letters in left-middle-right order.
        pairs: Plugboard letter pairs, e.g. ``("AB", "CD")``.
        order: Three distinct rotor names, from left to right.

    Examples (work after the TODOs are completed):
        >>> machine = make_machine("ADU", order=("I", "II", "III"))
        >>> machine.positions
        'ADU'
        >>> machine = make_machine(positions="aaa", pairs=("AB",))
        >>> machine.positions
        'AAA'
    """
    if not isinstance(order, (tuple, list)) or len(order) != 3 or len(set(order)) != 3:
        raise ValueError("Order must specify three distinct rotor names")
    if not isinstance(positions, str) or len(positions) != 3:
        raise ValueError("Starting windows must be three letters")
    positions = positions.upper()
    for letter in positions:
        _index(letter)
    rotors = []
    for name, letter in zip(order, positions):
        if name not in ROTOR_SPECS:
            raise ValueError(f"Unknown rotor: {name}")
        wiring, notch = ROTOR_SPECS[name]
        rotors.append(Rotor(name, wiring, notch, position=letter))
    return EnigmaMachine(*rotors, Reflector(REFLECTOR_B), Plugboard(pairs))


def main():
    """Run the interactive console demonstration.

    This routine uses ``input()``, so it intentionally has no doctest.
    Use ``python enigma_starter_simplified.py`` for the interactive version.
    """
    print("Enigma I text simulator (simplified: all rings fixed at A)")
    positions = input("Starting windows [AAA]: ").strip().upper() or "AAA"
    pairs = input("Plugboard pairs (e.g. AB CD): ").strip().upper().split()
    try:
        machine = make_machine(positions=positions, pairs=pairs)
        message = input("Message: ")
        print("Output:", machine.process_text(message))
        print("Final windows:", machine.positions)
    except ValueError as error:
        print("Invalid configuration:", error)


if __name__ == "__main__":
    main()

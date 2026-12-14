
import unittest

from enigma import make_machine, Rotor, ROTOR_SPECS


class TestEnigmaStudent(unittest.TestCase):

    # Test 1: Reference vector AAAAA
    def test_reference_vector_aaaaa(self):
        machine = make_machine()
        self.assertEqual(machine.process_text("AAAAA"), "BDZGO")

    # Test 2: Reference vector HELLOWORLD
    def test_reference_vector_helloworld(self):
        machine = make_machine()
        self.assertEqual(machine.process_text("HELLOWORLD"), "ILBDAAMTAZ")

    # Test 3: Round-trip encryption and decryption
    def test_round_trip(self):
        settings = dict(positions="MCK", pairs=("AB", "CD", "EF"))

        message = "ATTACK"
        encrypted = make_machine(**settings).process_text(message)
        decrypted = make_machine(**settings).process_text(encrypted)

        self.assertEqual(decrypted, message)

    # Test 4: Invalid rotor position
    def test_invalid_rotor_position(self):
        with self.assertRaises(ValueError):
            make_machine(positions="AA!")

    # Test 5: Rotor forward and backward inversion
    def test_rotor_forward_backward(self):
        wiring, notch = ROTOR_SPECS["I"]
        rotor = Rotor("I", wiring, notch, position="D")

        for signal in range(26):
            result = rotor.forward(signal)
            self.assertEqual(rotor.backward(result), signal)

    # Test 6: Double-stepping
    def test_double_stepping(self):
        machine = make_machine(positions="ADV")

        machine._step_rotors()
        self.assertEqual(machine.positions, "AEW")

        machine._step_rotors()
        self.assertEqual(machine.positions, "BFX")

    # Test 7: Invalid plugboard pair
    def test_invalid_plugboard_pair(self):
        with self.assertRaises(ValueError):
            make_machine(pairs=("AA",))

    # Test 8: Nonletters do not affect encryption
    def test_nonletters_are_ignored(self):
        machine1 = make_machine()
        machine2 = make_machine()

        result1 = machine1.process_text("A A!")
        result2 = machine2.process_text("AA")

        self.assertEqual(result1, result2)
        self.assertEqual(machine1.positions, machine2.positions)


if __name__ == "__main__":
    unittest.main()

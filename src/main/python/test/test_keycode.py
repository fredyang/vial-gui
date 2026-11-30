import unittest

from keycodes.keycodes import Keycode, recreate_keyboard_keycodes


class FakeKeyboard:

    layers = 4
    macro_count = 16
    custom_keycodes = None
    tap_dance_count = 0
    midi = None

    def __init__(self, protocol):
        self.vial_protocol = protocol
        if protocol >= 6:
            self.supported_features = set([
                "persistent_default_layer", "caps_word", "layer_lock", "repeat_key",
            ])
        else:
            self.supported_features = set()


class TestKeycode(unittest.TestCase):

    def _test_serialize_protocol(self, protocol):
        recreate_keyboard_keycodes(FakeKeyboard(protocol))
        covered = 0

        # at a minimum, we should be able to deserialize/serialize everything
        for x in range(2 ** 16):
            s = Keycode.serialize(x)
            d = Keycode.deserialize(s)
            self.assertEqual(d, x, "{} serialized into {} deserialized into {}".format(x, s, d))
            if s != hex(x):
                covered += 1
        print("[protocol={}] {}/{} covered keycodes, which is {:.4f}%".format(protocol, covered, 2 ** 16, 100 * covered / 2 ** 16))

    def test_serialize_v5(self):
        self._test_serialize_protocol(5)

    def test_serialize_v6(self):
        self._test_serialize_protocol(6)

    def test_macos_keycodes_v6(self):
        recreate_keyboard_keycodes(FakeKeyboard(6))
        self.assertEqual(Keycode.serialize(0x00C1), "KC_MCTL")
        self.assertEqual(Keycode.serialize(0x00C2), "KC_LPAD")
        self.assertEqual(Keycode.deserialize("KC_MCTL"), 0x00C1)
        self.assertEqual(Keycode.deserialize("KC_LPAD"), 0x00C2)
        self.assertEqual(Keycode.deserialize("KC_MISSION_CONTROL"), 0x00C1)
        self.assertEqual(Keycode.deserialize("KC_LAUNCHPAD"), 0x00C2)
        self.assertEqual(Keycode.tooltip("KC_MCTL"), "KC_MCTL: Mission Control in macOS")
        self.assertEqual(Keycode.tooltip("KC_LPAD"), "KC_LPAD: Launchpad in macOS")

    def test_nested_modified_keycode_v6(self):
        recreate_keyboard_keycodes(FakeKeyboard(6))
        keycode = Keycode.serialize(0x0B21)
        self.assertEqual(keycode, "LCTL(SGUI(KC_4))")
        self.assertEqual(Keycode.deserialize(keycode), 0x0B21)
        self.assertEqual(Keycode.label(keycode), "LCtl+LSG")
        self.assertEqual(Keycode.tooltip(keycode), "LCTL(SGUI(KC_4))")
        self.assertEqual(Keycode.find_inner_keycode(keycode).qmk_id, "KC_4")

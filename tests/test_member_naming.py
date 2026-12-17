"""Reference evidence distinguishes member owners from equal spellings."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


class MemberNaming(unittest.TestCase):
    def plan(self, text, *options):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "input.arn")
            path.write_text(text)
            p = subprocess.run(["python3", "-B", "tools/naming.py", "preview", path, *options],
                               capture_output=True, timeout=30)
            self.assertEqual(path.read_text(), text)
            self.assertEqual(p.returncode, 0, (p.stderr, p.stdout))
            return json.loads(p.stdout)

    def test_member_named_list_is_not_a_builtin(self):
        text = """WHAT'S IN THIS Basket
    length: int

WHAT'S IN THIS Holder
    list: Basket

IT'S SHOWTIME
    STAY HERE obj = Holder(list = Basket(length = 3))
    TALK TO THE HAND "{obj.list.length} {list.length([1, 2])}"
"""
        output = self.plan(text)["files"]["input.arn"]
        self.assertIn("{OBJ.LIST.LENGTH} {list.length([1, 2])}", output)

    def test_user_read_arm_with_io(self):
        text = """WHAT THE HELL ARE YOU Result
    Read
    Other

LEARN IT WELL number(item: Result) int
    HOW DO I LOOK item
        Read
            TAKE IT BACK 1
        Other
            TAKE IT BACK 2

IT'S SHOWTIME
    STAY HERE word, err = ioArgument(0)
    WHAT IF THIS IS A DREAM err == NO CHANCE
        TALK TO THE HAND word
    TALK TO THE HAND number(Result.Read)
"""
        output = self.plan(text)["files"]["input.arn"]
        self.assertIn("LOOK ITEM\n        READ", output)
        self.assertIn("NUMBER(RESULT.READ)", output)
        self.assertIn("ioArgument(0)", output)

    def test_same_field_name_with_two_owners(self):
        text = """WHAT'S IN THIS First
    value: int

WHAT'S IN THIS Second
    value: int

IT'S SHOWTIME
    STAY HERE left = First(value = 2)
    STAY HERE right = Second(value = 3)
    TALK TO THE HAND "{right.value} {left.value}"
"""
        evidence = self.plan(text, "--members")["members"]
        self.assertEqual([(r["kind"], r["owner"]) for r in evidence],
                         [("field", "First"), ("field", "Second"), ("field", "Second"), ("field", "First")])
        for row in evidence:
            expected = text.index("value:", text.index(row["owner"]))
            self.assertEqual(row["definition"]["start"], expected)
            for key in ["definition", "use"]:
                site = row[key]
                self.assertEqual(site["path"], "input.arn")
                self.assertEqual(text[site["start"]:site["end"]], "value")

    def test_method_and_receiver_links(self):
        text = Path("examples/interfaces.arn").read_text().replace("meter", "device")
        evidence = self.plan(text, "--members")["members"]
        actual = {r["use"]["start"]: r["definition"]["start"] for r in evidence}
        self.assertEqual(actual[text.index("value +")], text.index("value:"))
        self.assertEqual(actual[text.index("read(2)")], text.index("read(offset"))
        self.assertEqual(actual[text.rindex("read(2)")], text.index("read(n"))
        self.assertEqual(actual[text.index("read(device")], text.index("read(offset"))

    def test_owner_follows_projection_index_and_loop(self):
        text = """WHAT'S IN THIS Item
    value: int

WHAT'S IN THIS Packet
    value: int
    child: Item
    more: [Item]

LEARN IT WELL total(box: Packet) int
    STAY HERE next = box.child
    LIQUID METAL sum = next.value + box.more[0].value
    REPEAT elem in box.more
        sum += elem.value
    TAKE IT BACK sum + box.value

IT'S SHOWTIME
    STAY HERE entry = Item(value = 4)
    TALK TO THE HAND total(Packet(value = 1, child = entry, more = [entry]))
"""
        evidence = self.plan(text, "--members")["members"]
        projected = {r["use"]["start"]: r["owner"] for r in evidence}
        for prefix in ("next.", "box.more[0].", "elem."):
            self.assertEqual(projected[text.index(prefix + "value") + len(prefix)], "Item")
        self.assertEqual(projected[text.index("box.value") + 4], "Packet")

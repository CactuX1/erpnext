import json
import unittest
from pathlib import Path


class TestCactuxManufacturingWorkspace(unittest.TestCase):
	def test_previous_manufacturing_links_remain_in_visible_card(self):
		path = (
			Path(__file__).resolve().parents[1] / "manufacturing/workspace/manufacturing/manufacturing.json"
		)
		workspace = json.loads(path.read_text())
		cards = json.loads(workspace["content"])
		self.assertTrue(
			any(card.get("data", {}).get("card_name") == "Additional Manufacturing" for card in cards)
		)
		links = workspace["links"]
		index = next(
			i
			for i, link in enumerate(links)
			if link.get("type") == "Card Break" and link.get("label") == "Additional Manufacturing"
		)
		card = links[index]
		entries = links[index + 1 : index + 1 + card["link_count"]]
		self.assertEqual(card["link_count"], 8)
		self.assertEqual(
			{(entry["link_type"], entry["link_to"]) for entry in entries},
			{
				("DocType", "Item Lead Time"),
				("DocType", "Subcontracting BOM"),
				("DocType", "Subcontracting Order"),
				("DocType", "Subcontracting Receipt"),
				("Page", "bom-comparison-tool"),
				("Report", "Subcontract Order Summary"),
				("Report", "Subcontracted Item To Be Received"),
				("Report", "Subcontracted Raw Materials To Be Transferred"),
			},
		)

	def test_bom_update_tool_is_inside_the_setup_card(self):
		path = (
			Path(__file__).resolve().parents[1] / "manufacturing/workspace/manufacturing/manufacturing.json"
		)
		links = json.loads(path.read_text())["links"]
		index = next(
			i
			for i, link in enumerate(links)
			if link.get("type") == "Card Break" and link.get("label") == "Setup"
		)
		self.assertIn(
			"BOM Update Tool V2",
			[entry.get("link_to") for entry in links[index + 1 : index + 1 + links[index]["link_count"]]],
		)

	def test_work_order_links_remain_editable_after_submit(self):
		root = Path(__file__).resolve().parents[1]
		metadata = json.loads((root / "manufacturing/doctype/work_order/work_order.json").read_text())
		fields = {field.get("fieldname"): field for field in metadata["fields"]}
		for name in ("material_request", "material_request_item", "sales_order_item"):
			with self.subTest(field=name):
				self.assertEqual(fields[name].get("allow_on_submit"), 1)
				self.assertFalse(fields[name].get("hidden"))
				self.assertFalse(fields[name].get("read_only"))
		self.assertEqual(fields["material_request"].get("in_list_view"), 1)
		self.assertNotIn("depends_on", fields["material_request"])
		self.assertNotIn("depends_on", fields["sales_order"])

	def test_phantom_bom_remains_visible_and_editable_after_submit(self):
		root = Path(__file__).resolve().parents[1]
		metadata = json.loads((root / "manufacturing/doctype/bom/bom.json").read_text())
		fields = {field.get("fieldname"): field for field in metadata["fields"]}
		self.assertEqual(fields["is_phantom_bom"].get("allow_on_submit"), 1)
		self.assertEqual(fields["is_phantom_bom"].get("in_list_view"), 1)
		self.assertEqual(fields["item_name"].get("in_list_view"), 1)


if __name__ == "__main__":
	unittest.main()

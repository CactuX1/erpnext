import json

import frappe
from frappe.tests import IntegrationTestCase

from erpnext.bom_update_v2.doctype.bom_update_tool_v2.bom_update_tool_v2 import enqueue_replace_bom_v2

EXTRA_TEST_RECORD_DEPENDENCIES = ["BOM"]


class TestCactuxBOMValidation(IntegrationTestCase):
	def test_missing_boms_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			enqueue_replace_bom_v2(boms={})

	def test_identical_boms_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			enqueue_replace_bom_v2(boms={"current_bom": "missing", "new_bom": "missing"})

	def test_nonexistent_boms_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			enqueue_replace_bom_v2(boms={"current_bom": "missing-1", "new_bom": "missing-2"})

	def test_boms_for_different_items_rejected(self):
		rows = frappe.get_all("BOM", filters={"docstatus": 1, "is_active": 1}, fields=["name", "item"])
		pair = next(((a.name, b.name) for a in rows for b in rows if a.item != b.item), None)
		self.assertIsNotNone(pair, "Need test BOMs for two different items")
		with self.assertRaises(frappe.ValidationError):
			enqueue_replace_bom_v2(args=json.dumps({"current_bom": pair[0], "new_bom": pair[1]}))

	def test_guest_cannot_queue_replacement(self):
		with self.set_user("Guest"):
			with self.assertRaises(frappe.PermissionError):
				enqueue_replace_bom_v2(boms={"current_bom": "missing-1", "new_bom": "missing-2"})

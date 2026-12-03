# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

import frappe
from frappe.tests import IntegrationTestCase, timeout

from erpnext.bom_update_v2.doctype.bom_update_tool_v2.bom_update_tool_v2 import enqueue_replace_bom_v2

EXTRA_TEST_RECORD_DEPENDENCIES = ["BOM"]


class TestBOMUpdateToolV2(IntegrationTestCase):
	"""Smoke test for the BOM Update Tool V2 entry point."""

	def tearDown(self):
		frappe.db.rollback()

	@timeout
	def test_replace_enqueue(self):
		current_bom = "BOM-_Test Item Home Desktop Manufactured-001"

		bom_doc = frappe.copy_doc(self.globalTestRecords["BOM"][0])
		bom_doc.items[1].item_code = "_Test Item"
		bom_doc.insert()
		bom_doc.submit()

		log = enqueue_replace_bom_v2(
			boms=frappe._dict(current_bom=current_bom, new_bom=bom_doc.name)
		)
		log.reload()

		self.assertEqual(log.status, "Completed")
		self.assertEqual(log.current_bom, current_bom)
		self.assertEqual(log.new_bom, bom_doc.name)

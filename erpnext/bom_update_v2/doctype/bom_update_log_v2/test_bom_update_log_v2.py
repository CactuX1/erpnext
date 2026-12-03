# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

import json

import frappe
from frappe.tests import IntegrationTestCase, timeout

from erpnext.bom_update_v2.doctype.bom_update_tool_v2.bom_update_tool_v2 import enqueue_replace_bom_v2
from erpnext.manufacturing.doctype.bom.test_bom import create_nested_bom
from erpnext.manufacturing.doctype.bom_update_log.test_bom_update_log import remove_bom
from erpnext.manufacturing.doctype.work_order.test_work_order import make_wo_order_test_record
from erpnext.stock.doctype.item.test_item import make_item

EXTRA_TEST_RECORD_DEPENDENCIES = ["BOM", "Work Order"]


class TestBOMUpdateLogV2(IntegrationTestCase):
	"""Tests for version-aware BOM replacement."""

	def setUp(self):
		self.root_item = "V2 Root Item"
		self.parent_item = "V2 Parent Item"
		self.current_item = "V2 Current Item"
		self.old_rm_item = "V2 Old RM Item"
		self.new_rm_item = "V2 New RM Item"

		for item_code in (
			self.root_item,
			self.parent_item,
			self.current_item,
			self.old_rm_item,
			self.new_rm_item,
		):
			if not frappe.db.exists("Item", item_code):
				make_item(item_code)
			remove_bom(item_code)

		root_tree = {
			self.root_item: {
				self.parent_item: {
					self.current_item: {
						self.old_rm_item: {},
					}
				}
			}
		}
		self.root_bom = create_nested_bom(root_tree, prefix="")
		self.parent_bom = frappe.get_doc(
			"BOM", frappe.db.get_value("BOM", {"item": self.parent_item, "is_default": 1}, "name")
		)
		self.current_bom = frappe.get_doc(
			"BOM", frappe.db.get_value("BOM", {"item": self.current_item, "is_default": 1}, "name")
		)

		replacement_tree = {self.current_item: {self.new_rm_item: {}}}
		self.replacement_bom = create_nested_bom(replacement_tree, prefix="")

		self.open_work_order = make_wo_order_test_record(
			production_item=self.root_item,
			bom_no=self.root_bom.name,
			qty=1,
			use_multi_level_bom=1,
			do_not_submit=True,
		)

	def tearDown(self):
		frappe.db.rollback()

	@timeout
	def test_replace_bom_creates_new_versions_for_all_impacted_parents(self):
		log = enqueue_replace_bom_v2(
			boms=frappe._dict(current_bom=self.current_bom.name, new_bom=self.replacement_bom.name)
		)
		log.reload()

		self.assertEqual(log.status, "Completed")

		created_boms = json.loads(log.created_boms)
		self.assertIn(self.parent_bom.name, created_boms)
		self.assertIn(self.root_bom.name, created_boms)

		new_parent_bom = created_boms[self.parent_bom.name]
		new_root_bom = created_boms[self.root_bom.name]

		self.assertNotEqual(new_parent_bom, self.parent_bom.name)
		self.assertNotEqual(new_root_bom, self.root_bom.name)
		self.assertTrue(new_parent_bom.endswith("-002"))
		self.assertTrue(new_root_bom.endswith("-002"))

		self.assertEqual(
			frappe.db.get_value("BOM Item", {"parent": self.parent_bom.name, "item_code": self.current_item}, "bom_no"),
			self.current_bom.name,
		)
		self.assertEqual(
			frappe.db.get_value("BOM Item", {"parent": new_parent_bom, "item_code": self.current_item}, "bom_no"),
			self.replacement_bom.name,
		)
		self.assertEqual(
			frappe.db.get_value("BOM Item", {"parent": self.root_bom.name, "item_code": self.parent_item}, "bom_no"),
			self.parent_bom.name,
		)
		self.assertEqual(
			frappe.db.get_value("BOM Item", {"parent": new_root_bom, "item_code": self.parent_item}, "bom_no"),
			new_parent_bom,
		)

		old_root_exploded = frappe.get_all(
			"BOM Explosion Item", filters={"parent": self.root_bom.name}, pluck="item_code"
		)
		new_root_exploded = frappe.get_all(
			"BOM Explosion Item", filters={"parent": new_root_bom}, pluck="item_code"
		)

		self.assertEqual(old_root_exploded, [self.old_rm_item])
		self.assertEqual(new_root_exploded, [self.new_rm_item])

		self.assertEqual(frappe.db.get_value("Item", self.parent_item, "default_bom"), new_parent_bom)
		self.assertEqual(frappe.db.get_value("Item", self.root_item, "default_bom"), new_root_bom)

		self.open_work_order.reload()
		self.open_work_order.get_items_and_operations_from_bom()
		self.assertEqual(self.open_work_order.bom_no, self.root_bom.name)
		self.assertEqual([row.item_code for row in self.open_work_order.required_items], [self.old_rm_item])

		new_work_order = make_wo_order_test_record(
			production_item=self.root_item,
			qty=1,
			use_multi_level_bom=1,
			do_not_submit=True,
		)
		self.assertEqual(new_work_order.bom_no, new_root_bom)
		self.assertEqual([row.item_code for row in new_work_order.required_items], [self.new_rm_item])

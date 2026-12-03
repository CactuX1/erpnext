import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate, nowtime

from erpnext.stock.doctype.item.test_item import make_item
from erpnext.stock.doctype.stock_reconciliation.stock_reconciliation import (
	get_items,
	get_items_for_stock_reco,
)
from erpnext.stock.doctype.warehouse.test_warehouse import create_warehouse
from erpnext.stock.utils import get_bin

EXTRA_TEST_RECORD_DEPENDENCIES = ["Company", "Item", "Warehouse"]


class TestCactuxStockGroups(IntegrationTestCase):
	def setUp(self):
		prefix = f"_Test Cactux {frappe.generate_hash(length=8)}"
		self.parent = prefix + " Parent"
		self.child = prefix + " Child"
		other = prefix + " Other"
		for name, parent, is_group in (
			(self.parent, "All Item Groups", 1),
			(self.child, self.parent, 0),
			(other, "All Item Groups", 0),
		):
			frappe.get_doc(
				{
					"doctype": "Item Group",
					"item_group_name": name,
					"parent_item_group": parent,
					"is_group": is_group,
				}
			).insert()
		self.warehouse = create_warehouse(prefix + " WH")
		self.matching = make_item(prefix + " A", {"item_group": self.child, "is_stock_item": 1}).name
		self.other = make_item(prefix + " B", {"item_group": other, "is_stock_item": 1}).name
		get_bin(self.matching, self.warehouse)
		get_bin(self.other, self.warehouse)

	def get_rows(self, **kwargs):
		return get_items(self.warehouse, nowdate(), nowtime(), "_Test Company", **kwargs)

	def test_parent_group_includes_children(self):
		rows = get_items_for_stock_reco(self.warehouse, "_Test Company", self.parent)
		self.assertEqual({row.item_code for row in rows}, {self.matching})

	def test_leaf_group_returns_item_details(self):
		rows = self.get_rows(item_group=self.child)
		self.assertEqual([row["item_code"] for row in rows], [self.matching])
		self.assertEqual(rows[0]["item_group"], self.child)
		self.assertTrue(rows[0]["stock_uom"])

	def test_specific_item_outside_group_is_excluded(self):
		self.assertFalse(self.get_rows(item_code=self.other, item_group=self.child))

	def test_ignore_empty_stock_with_group(self):
		self.assertFalse(
			self.get_rows(item_code=self.matching, item_group=self.child, ignore_empty_stock=True)
		)

	def test_missing_group_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			get_items_for_stock_reco(self.warehouse, "_Test Company", "_Test Missing Cactux Group")

	def test_group_filter_does_not_bypass_permissions(self):
		with self.set_user("Guest"):
			with self.assertRaises(frappe.PermissionError):
				self.get_rows(item_group=self.child)

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt

from erpnext.manufacturing.doctype.bom.bom import get_bom_items_as_dict
from erpnext.manufacturing.doctype.production_plan.test_production_plan import make_bom
from erpnext.stock.doctype.item.test_item import make_item

EXTRA_TEST_RECORD_DEPENDENCIES = ["BOM"]


class TestCactuxPhantomBOM(IntegrationTestCase):
	def make_nested_boms(self, is_stock_item, phantom):
		raw = make_item(properties={"is_stock_item": 1, "valuation_rate": 10}).name
		child = make_item(properties={"is_stock_item": is_stock_item}).name
		child_bom = make_bom(item=child, raw_materials=[raw], do_not_save=True)
		child_bom.is_phantom_bom = phantom
		child_bom.save()
		child_bom.submit()
		finished = make_item(properties={"is_stock_item": 1}).name
		parent = make_bom(item=finished, raw_materials=[child], do_not_save=True)
		parent.items[0].bom_no = child_bom.name
		parent.save()
		parent.submit()
		return raw, child, child_bom, parent

	def test_phantom_child_is_exploded_even_if_item_flag_is_stale(self):
		raw, child, _child_bom, parent = self.make_nested_boms(is_stock_item=0, phantom=1)
		frappe.db.set_value("BOM Item", parent.items[0].name, "is_phantom_item", 0)
		items = get_bom_items_as_dict(parent.name, "_Test Company", fetch_exploded=0)
		self.assertIn(raw, items)
		self.assertNotIn(child, items)
		self.assertGreater(flt(items[raw].qty), 0)

	def test_non_phantom_child_is_not_exploded_if_item_flag_is_stale(self):
		raw, child, _child_bom, parent = self.make_nested_boms(is_stock_item=1, phantom=0)
		frappe.db.set_value("BOM Item", parent.items[0].name, "is_phantom_item", 1)
		items = get_bom_items_as_dict(parent.name, "_Test Company", fetch_exploded=0)
		self.assertIn(child, items)
		self.assertNotIn(raw, items)

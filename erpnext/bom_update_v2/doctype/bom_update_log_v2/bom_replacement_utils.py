# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import json
from typing import TYPE_CHECKING, Any

import frappe

if TYPE_CHECKING:
	from erpnext.bom_update_v2.doctype.bom_update_log_v2.bom_update_log_v2 import BOMUpdateLogV2
	from erpnext.manufacturing.doctype.bom.bom import BOM


def replace_bom_with_versions(boms: dict[str, str], log_name: str) -> dict[str, str]:
	"""Create new BOM versions for every affected parent instead of rewriting them in place."""

	current_bom = boms.get("current_bom")
	new_bom = boms.get("new_bom")
	replacements = {current_bom: new_bom}
	created_boms = {}
	current_level_children = {current_bom}

	while current_level_children:
		parent_boms = get_immediate_parent_boms(current_level_children)
		next_level_children = set()

		for parent_bom in parent_boms:
			parent_doc = frappe.get_doc("BOM", parent_bom)
			new_parent = create_bom_version_with_replacements(parent_doc, replacements, log_name)
			created_boms[parent_bom] = new_parent.name
			replacements[parent_bom] = new_parent.name
			next_level_children.add(parent_bom)

		current_level_children = next_level_children

	return created_boms


def get_immediate_parent_boms(child_boms: set[str]) -> list[str]:
	"""Return the distinct direct parent BOMs that reference the provided child BOMs."""

	if not child_boms:
		return []

	bom = frappe.qb.DocType("BOM")
	bom_item = frappe.qb.DocType("BOM Item")

	return (
		frappe.qb.from_(bom_item)
		.join(bom)
		.on(bom.name == bom_item.parent)
		.select(bom_item.parent)
		.where(
			(bom_item.bom_no.isin(list(child_boms)))
			& (bom_item.docstatus < 2)
			& (bom_item.parenttype == "BOM")
			& (bom.docstatus < 2)
		)
		.distinct()
		.orderby(bom_item.parent)
	).run(pluck=True)


def create_bom_version_with_replacements(
	parent_doc: "BOM", replacements: dict[str, str], log_name: str
) -> "BOM":
	"""Clone a BOM, rewire its direct child BOM references, and save it as a new version."""

	new_parent = frappe.copy_doc(parent_doc, ignore_no_copy=False)
	new_parent.amended_from = None
	new_parent.docstatus = 0
	new_parent.is_default = parent_doc.is_default if parent_doc.docstatus == 1 else 0

	for row in new_parent.items:
		if row.bom_no in replacements:
			row.bom_no = replacements[row.bom_no]
			row.rate = get_bom_unit_cost(row.bom_no)
			row.amount = row.stock_qty * row.rate

	new_parent.flags.updater_reference = {
		"doctype": "BOM Update Log V2",
		"docname": log_name,
		"label": "via BOM Update Tool V2",
	}
	new_parent.insert()

	if parent_doc.docstatus == 1:
		new_parent.submit()

	return new_parent


def get_bom_unit_cost(bom_name: str) -> float:
	bom = frappe.qb.DocType("BOM")
	unit_cost = (
		frappe.qb.from_(bom).select(bom.total_cost / bom.quantity).where(bom.name == bom_name).run()
	)
	return frappe.utils.flt(unit_cost[0][0])


def set_values_in_log(log_name: str, values: dict[str, Any], commit: bool = False) -> None:
	"""Update BOM Update Log V2 record."""

	if not values:
		return

	bom_update_log = frappe.qb.DocType("BOM Update Log V2")
	query = frappe.qb.update(bom_update_log).where(bom_update_log.name == log_name)

	for key, value in values.items():
		query = query.set(key, value)

	query.run()

	if commit and not frappe.in_test:
		frappe.db.commit()  # nosemgrep


def handle_exception(doc: "BOMUpdateLogV2") -> None:
	"""Roll back and mark the V2 update log as failed."""

	frappe.db.rollback()
	error_log = doc.log_error("BOM Update Tool V2 Error")
	set_values_in_log(doc.name, {"status": "Failed", "error_log": error_log.name})


def serialize_created_boms(created_boms: dict[str, str]) -> str:
	return json.dumps(created_boms, sort_keys=True)

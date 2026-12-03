# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

import json
from typing import TYPE_CHECKING

import frappe
from frappe.model.document import Document

if TYPE_CHECKING:
	from erpnext.bom_update_v2.doctype.bom_update_log_v2.bom_update_log_v2 import BOMUpdateLogV2


class BOMUpdateToolV2(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		current_bom: DF.Link
		new_bom: DF.Link
	# end: auto-generated types

	pass


@frappe.whitelist()
def enqueue_replace_bom_v2(
	boms: dict | str | None = None, args: dict | str | None = None
) -> "BOMUpdateLogV2":
	"""Returns a BOM Update Log V2 that queues a version-aware BOM replacement."""

	boms = boms or args
	if isinstance(boms, str):
		boms = json.loads(boms)

	return create_bom_update_log_v2(boms=boms)


def create_bom_update_log_v2(boms: dict[str, str] | None = None) -> "BOMUpdateLogV2":
	"""Creates a BOM Update Log V2 that handles the background job."""

	boms = boms or {}
	return frappe.get_doc(
		{
			"doctype": "BOM Update Log V2",
			"current_bom": boms.get("current_bom"),
			"new_bom": boms.get("new_bom"),
		}
	).submit()

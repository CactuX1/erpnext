# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
# For license information, please see license.txt

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document

from erpnext.bom_update_v2.doctype.bom_update_log_v2.bom_replacement_utils import (
	handle_exception,
	replace_bom_with_versions,
	serialize_created_boms,
)

if TYPE_CHECKING:
	from frappe.types import DF


class BOMUpdateLogV2(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	if TYPE_CHECKING:
		amended_from: DF.Link | None
		created_boms: DF.LongText | None
		current_bom: DF.Link | None
		error_log: DF.Link | None
		new_bom: DF.Link | None
		status: DF.Literal["Queued", "In Progress", "Completed", "Failed", "Cancelled"]
	# end: auto-generated types

	def validate(self):
		self.validate_boms_are_specified()
		self.validate_same_bom()
		self.validate_bom_items()
		self.validate_bom_statuses()
		self.status = "Queued"

	def on_discard(self):
		self.db_set("status", "Cancelled")

	def validate_boms_are_specified(self):
		if not (self.current_bom and self.new_bom):
			frappe.throw(
				msg=_("Please mention the Current and New BOM for replacement."),
				title=_("Mandatory"),
			)

	def validate_same_bom(self):
		if self.current_bom == self.new_bom:
			frappe.throw(_("Current BOM and New BOM can not be same"))

	def validate_bom_items(self):
		current_bom_item = frappe.db.get_value("BOM", self.current_bom, "item")
		new_bom_item = frappe.db.get_value("BOM", self.new_bom, "item")

		if current_bom_item != new_bom_item:
			frappe.throw(_("The selected BOMs are not for the same item"))

	def validate_bom_statuses(self):
		for label, bom_name in (("Current BOM", self.current_bom), ("New BOM", self.new_bom)):
			if not frappe.db.exists("BOM", bom_name):
				frappe.throw(_("{0} {1} does not exist").format(label, bom_name))

			bom = frappe.get_doc("BOM", bom_name)
			if not bom.is_active:
				frappe.throw(_("{0} {1} must be active").format(label, bom_name))
			if bom.docstatus != 1:
				frappe.throw(_("{0} {1} must be submitted").format(label, bom_name))

	def on_submit(self):
		boms = {"current_bom": self.current_bom, "new_bom": self.new_bom}
		frappe.enqueue(
			method="erpnext.bom_update_v2.doctype.bom_update_log_v2.bom_update_log_v2.run_replace_bom_v2_job",
			doc=self,
			boms=boms,
			timeout=40000,
			now=frappe.in_test,
			enqueue_after_commit=True,
		)


def run_replace_bom_v2_job(doc: "BOMUpdateLogV2", boms: dict[str, str] | None = None) -> None:
	try:
		doc.db_set("status", "In Progress")

		if not frappe.in_test:
			frappe.db.commit()

		frappe.db.auto_commit_on_many_writes = 1
		created_boms = replace_bom_with_versions(frappe._dict(boms or {}), doc.name)
		doc.db_set("created_boms", serialize_created_boms(created_boms))
		doc.db_set("status", "Completed")
	except Exception:
		handle_exception(doc)
	finally:
		frappe.db.auto_commit_on_many_writes = 0

		if not frappe.in_test:
			frappe.db.commit()  # nosemgrep

// Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

frappe.ui.form.on("BOM Update Tool V2", {
	setup(frm) {
		frm.set_query("current_bom", function () {
			return {
				query: "erpnext.controllers.queries.bom",
				filters: { name: "!" + frm.doc.new_bom },
			};
		});

		frm.set_query("new_bom", function () {
			return {
				query: "erpnext.controllers.queries.bom",
				filters: { name: "!" + frm.doc.current_bom },
			};
		});
	},

	refresh(frm) {
		frm.disable_save();
		frm.events.toggle_replace_button(frm);

		frm.add_custom_button(__("View BOM Update Log V2"), () => {
			frappe.set_route("List", "BOM Update Log V2");
		});
	},

	toggle_replace_button(frm) {
		const disable = !(frm.doc.current_bom && frm.doc.new_bom);
		frm.get_field("replace").input.disabled = disable;
	},

	current_bom(frm) {
		frm.events.toggle_replace_button(frm);
	},

	new_bom(frm) {
		frm.events.toggle_replace_button(frm);
	},

	replace(frm) {
		if (!(frm.doc.current_bom && frm.doc.new_bom)) {
			return;
		}

		frappe.call({
			method: "erpnext.bom_update_v2.doctype.bom_update_tool_v2.bom_update_tool_v2.enqueue_replace_bom_v2",
			freeze: true,
			args: {
				boms: {
					current_bom: frm.doc.current_bom,
					new_bom: frm.doc.new_bom,
				},
			},
			callback: (result) => {
				if (result && result.message && !result.exc) {
					frm.events.confirm_job_start(result.message);
				}
			},
		});
	},

	confirm_job_start(log_data) {
		const log_link = frappe.utils.get_form_link("BOM Update Log V2", log_data.name, true);
		frappe.msgprint({
			message: __("BOM Update Tool V2 is queued. Check {0} for progress.", [log_link]),
			title: __("BOM Update Initiated"),
			indicator: "blue",
		});
	},
});

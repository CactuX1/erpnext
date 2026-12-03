frappe.listview_settings["BOM Update Log V2"] = {
	add_fields: ["status"],
	get_indicator: (doc) => {
		const status_map = {
			Queued: "orange",
			"In Progress": "blue",
			Completed: "green",
			Failed: "red",
			Cancelled: "gray",
		};

		return [__(doc.status), status_map[doc.status], "status,=," + doc.status];
	},
};

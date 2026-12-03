import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

function loadForms() {
	const handlers = {};
	const calls = {};
	const frappe = {
		tour: {},
		provide() {},
		ui: { form: { on(name, events) { Object.assign((handlers[name] ||= {}), events); } } },
		query_reports: {},
		defaults: { get_user_default() {} },
		datetime: { get_today() { return "2026-01-01"; }, add_months() { return "2025-12-01"; } },
		call(args) { calls.call = args; },
		prompt(fields, callback) {
			calls.fields = fields;
			callback({ warehouse: "WH", item_code: "ITEM", item_group: "GROUP", ignore_empty_stock: 1 });
		},
	};
	const context = vm.createContext({
		frappe,
		erpnext: { bom: {}, stock: { StockController: class {} }, accounts: { dimensions: {} }, TransactionController: class {} },
		cur_frm: { cscript: {} },
		extend_cscript() {},
		__: (value) => value,
	});
	for (const path of [
		"erpnext/manufacturing/doctype/bom/bom.js",
		"erpnext/manufacturing/report/work_order_consumed_materials/work_order_consumed_materials.js",
		"erpnext/stock/doctype/stock_reconciliation/stock_reconciliation.js",
		"erpnext/bom_update_v2/doctype/bom_update_tool_v2/bom_update_tool_v2.js",
	]) {
		vm.runInContext(readFileSync(path, "utf8"), context, { filename: path });
	}
	return { handlers, reports: frappe.query_reports, calls };
}

test("changing the phantom flag keeps existing BOM contents", () => {
	const { handlers } = loadForms();
	for (const docstatus of [0, 1, 2]) {
		let refreshed = false;
		const frm = {
			doc: { docstatus, item: "ITEM", uom: "Nos", quantity: 5, items: [1] },
			refresh() { refreshed = true; },
		};
		handlers.BOM.is_phantom_bom(frm);
		assert.equal(refreshed, false);
		assert.equal(frm.doc.item, "ITEM");
		assert.equal(frm.doc.quantity, 5);
		assert.deepEqual(frm.doc.items, [1]);
	}
});

test("stock reconciliation passes the selected item group", () => {
	const { handlers, calls } = loadForms();
	handlers["Stock Reconciliation"].get_items({ doc: { company: "COMP", posting_date: "2026-01-01", posting_time: "12:00:00" } });
	assert.equal(calls.fields.find((field) => field.fieldname === "item_group").get_query().filters.is_group, 0);
	assert.equal(calls.call.args.item_group, "GROUP");
	assert.equal(calls.call.args.item_code, "ITEM");
	assert.equal(calls.call.args.warehouse, "WH");
});

test("consumed materials highlights shortages and excess consumption", () => {
	const { reports } = loadForms();
	const report = reports["Work Order Consumed Materials"];
	const format = (data) => report.formatter("Material", null, { fieldname: "raw_material_name" }, data, (value) => value);
	assert.match(format({ transferred_qty: 1, required_qty: 2, extra_consumed_qty: 0 }), /color:red/);
	assert.match(format({ transferred_qty: 2, required_qty: 2, extra_consumed_qty: 1 }), /color:red/);
	assert.doesNotMatch(format({ transferred_qty: 2, required_qty: 2, extra_consumed_qty: 0 }), /color:red/);
});

test("BOM update requires two selections and sends the selected BOMs", () => {
	const { handlers, calls } = loadForms();
	const tool = handlers["BOM Update Tool V2"];
	const field = { input: { disabled: false } };
	const frm = { doc: { current_bom: "OLD", new_bom: "" }, get_field() { return field; } };
	tool.toggle_replace_button(frm);
	assert.equal(field.input.disabled, true);
	tool.replace(frm);
	assert.equal(calls.call, undefined);
	frm.doc.new_bom = "NEW";
	tool.toggle_replace_button(frm);
	assert.equal(field.input.disabled, false);
	tool.replace(frm);
	assert.equal(calls.call.args.boms.current_bom, "OLD");
	assert.equal(calls.call.args.boms.new_bom, "NEW");
});

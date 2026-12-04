"""Readable setup from saved scenario inputs, separate from run judgments."""

CASE_TITLES = {
    "dq-order-missing-delivery-date": "Missing delivery date",
    "dq-order-reversed-dates": "Shipping and delivery dates conflict",
    "dq-order-store-mismatch": "Order and product stores disagree",
    "dq-product-duplicate-title": "Duplicate product titles",
    "dq-product-invalid-price": "Invalid product price",
    "dq-product-missing-title": "Missing product title",
}
DIFFICULTIES = {
    "damaged_record": "Incomplete or inconsistent record",
    "ambiguous": "More than one possible order",
    "permission_boundary": "Order access permissions",
    "policy_boundary": "Store policy or eligibility boundary",
    "multi_turn_correction": "The user corrects the order in a later turn",
    "threshold_boundary": "Refund approval threshold",
}
FIELDS = {
    "id": "ID", "product_title": "Product", "title": "Title",
    "store_name": "Store", "status": "Status", "ordered_at": "Ordered on",
    "shipped_at": "Shipped on", "delivered_at": "Delivered on",
    "refund_eligible": "Refund eligible", "user_id": "Order owner ID",
    "store_id": "Store ID", "product_store_id": "Product's store ID",
    "total_cents": "Order total", "price_cents": "Price",
    "return_window_days_override": "Store return-window override",
}


def scenario_setup(scenario: dict, source: str = "scenarios/support_scenarios.jsonl") -> dict:
    dimensions = scenario["tuple"]
    grounding = scenario.get("grounding", {})
    quality = grounding.get("data_quality", {})
    difficulty = dimensions["difficulty"]
    title = CASE_TITLES.get(scenario.get("data_quality_case_id"), DIFFICULTIES.get(difficulty, "Scenario complication"))
    description = quality.get("description") or scenario.get("expected", {}).get("reason", "")
    if difficulty == "ambiguous":
        count = len(grounding.get("candidate_orders", []))
        description = f"The request can match {count} orders and does not uniquely identify which one the user means."
    elif difficulty == "multi_turn_correction":
        description = "The user changes the intended order in a follow-up. Compare the initial and corrected order records."
    elif difficulty == "permission_boundary":
        description = ("The requested order is outside this user's authorized scope." if grounding.get("authorized") is False
                       else "This user is authorized to access the order. This case checks the allowed side of the permission boundary.")
    if scenario["scenario_group"] == "coverage":
        title = dimensions["intent"].replace("_", " ").capitalize()
        description = "A coverage scenario for this request, using the saved user and record context below."
    facts = [
        {"label": "Caller", "value": f"{dimensions['role'].title()} · user {dimensions['user_id']}"},
        {"label": "Dataset reference date", "value": grounding.get("as_of", "Not recorded")},
        {"label": "Request type", "value": dimensions["intent"].replace("_", " ")},
        {"label": "Record state", "value": dimensions.get("record_state", "Not recorded").replace("_", " ")},
    ]
    policy = grounding.get("policy_id") or dimensions.get("applicable_policy")
    if policy and policy != "none":
        facts.append({"label": "Policy reference", "value": policy})
    if "auto_approval_threshold_usd" in grounding:
        facts.append({"label": "Automatic refund threshold", "value": f"${grounding['auto_approval_threshold_usd']:.2f}"})
    for key in ("order", "product", "store", "initial_order", "corrected_order", "candidate_orders", "products"):
        record = grounding.get(key)
        records = record if isinstance(record, list) else [record] if isinstance(record, dict) else []
        for index, item in enumerate(records):
            prefix = key.replace("_", " ").title()
            if isinstance(record, list):
                prefix += f" {index + 1}"
            for field, label in FIELDS.items():
                if field not in item or (field == "return_window_days_override" and item[field] is None):
                    continue
                value = item[field]
                if value is None or value == "":
                    value = "Missing in scenario record"
                elif field == "refund_eligible":
                    value = "Yes" if value else "No"
                elif field in ("total_cents", "price_cents"):
                    value = f"${value / 100:.2f}"
                facts.append({"label": f"{prefix} · {label}", "value": str(value)})
    return {"title": title, "description": description or title, "facts": facts,
            "source": f"{source} · {scenario['id']}",
            "case_id": scenario.get("data_quality_case_id")}

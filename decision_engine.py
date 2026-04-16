import json
import os

class DecisionEngine:
    """
    Rule-based engine to evaluate inventory metrics and assign decision labels.
    """
    def __init__(self, config_path: str = "rules_config.json"):
        """
        Initializes the engine with rules from the given config file.
        """
        self.config = self._load_config(config_path)

    def _load_config(self, filepath: str) -> dict:
        """Loads and returns the JSON configuration."""
        if not os.path.exists(filepath):
            # Fallback defaults if file happens to be missing or from a wrong path
            return {
                "urgent_reorder_multiplier": 1.0,
                "reorder_soon_check": "reorder_level",
                "overstock_multiplier": 3.0,
                "high_lead_time_threshold_days": 14,
                "high_lead_time_stock_multiplier": 1.5,
                "seasonal_escalation": True
            }
        with open(filepath, 'r') as f:
            return json.load(f)

    def evaluate(self, row: dict) -> tuple[str, str]:
        """
        Evaluates an inventory row against rules to output a decision and emoji.
        
        Args:
            row (dict): A dictionary representing a single SKU's data.
            
        Returns:
            tuple[str, str]: The decision label and corresponding emoji.
        """
        stock = row.get('current_stock', 0)
        safety = row.get('safety_stock', 0)
        reorder_level = row.get('reorder_level', 0)
        avg_sales = row.get('avg_daily_sales', 1.0)
        lead_time = row.get('lead_time_days', 7)
        seasonality = row.get('seasonality_flag', 'Normal')

        decision = "Stock Healthy"
        emoji = "🟢"

        urgent_mult = self.config.get("urgent_reorder_multiplier", 1.0)
        overstock_mult = self.config.get("overstock_multiplier", 3.0)
        lead_time_threshold = self.config.get("high_lead_time_threshold_days", 14)
        lead_time_stock_mult = self.config.get("high_lead_time_stock_multiplier", 1.5)
        seasonal_esc = self.config.get("seasonal_escalation", True)

        # 1. Urgent Reorder
        if stock < safety * urgent_mult:
            decision = "Urgent Reorder"
            emoji = "🔴"
        # 2. Reorder Soon
        elif stock < reorder_level:
            decision = "Reorder Soon"
            emoji = "🟡"
        # 3. Overstock Risk
        elif stock > (avg_sales * lead_time * overstock_mult):
            decision = "Overstock Risk"
            emoji = "⚠️"

        # Modifiers
        # If seasonality is High AND decision is Reorder Soon -> escalate to Urgent
        if seasonal_esc and seasonality.lower() == "high" and decision == "Reorder Soon":
            decision = "Urgent Reorder"
            emoji = "🔴"

        # If lead_time_days > 14 AND stock < (avg_sales * lead_time * 1.5) -> escalate to Reorder Soon
        if lead_time > lead_time_threshold and stock < (avg_sales * lead_time * lead_time_stock_mult):
            if decision not in ["Urgent Reorder"]: # Keep Urgent Reorder if already set
                decision = "Reorder Soon"
                emoji = "🟡"

        return decision, emoji

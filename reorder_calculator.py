import math

class ReorderCalculator:
    """
    Calculates the recommended reorder quantity based on the standard formula.
    """
    
    @staticmethod
    def calculate_reorder_quantity(row: dict) -> tuple[int, str]:
        """
        Calculates reorder quantity and generates a plain-English explanation.
        
        Args:
            row (dict): A dictionary representing a single SKU's data.
            
        Returns:
            tuple[int, str]: A tuple of the recommended reorder quantity and the explanation.
        """
        avg_sales = row.get('avg_daily_sales', 1.0)
        lead_time = row.get('lead_time_days', 7)
        safety_stock = row.get('safety_stock', 0)
        current_stock = row.get('current_stock', 0)
        
        # Recommended Quantity = (avg_daily_sales × lead_time_days) + safety_stock - current_stock
        raw_quantity = (avg_sales * lead_time) + safety_stock - current_stock
        quantity = math.ceil(raw_quantity)
        
        if quantity <= 0:
            quantity = 0
            
        explanation = (
            f"Based on your average daily sales of {avg_sales} units and a {lead_time}-day lead time, "
            f"you need {math.ceil(avg_sales * lead_time)} units to cover the reorder window, "
            f"plus {safety_stock} units of safety stock. After subtracting current stock of {current_stock}, "
            f"we recommend ordering {quantity} units."
        )
        
        return quantity, explanation

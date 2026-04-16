import pandas as pd
from typing import List, Dict
from decision_engine import DecisionEngine
from reorder_calculator import ReorderCalculator
from llm_client import OllamaClient
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
class InventoryAgent:
    """
    Core orchestrator that runs data through the Decision Engine, Reorder Calculator, and LLM.
    """
    def __init__(self, model_name: str = "llama3.2:3b-instruct-q4_K_M"):
        self.decision_engine = DecisionEngine("rules_config.json")
        self.reorder_calculator = ReorderCalculator()
        self.llm_client = OllamaClient(model=model_name)
        
        self.prompt = PromptTemplate(
            input_variables=[
                "product_name", "category", "current_stock", "avg_daily_sales", 
                "lead_time_days", "safety_stock", "seasonality_flag", 
                "decision_label", "reorder_quantity"
            ],
            template="""You are an inventory planning assistant. Analyze the following product inventory status and explain the recommendation in simple business language. Be concise (3-5 sentences). Do not make financial commitments or guarantees.

Product: {product_name}
Category: {category}
Current Stock: {current_stock} units
Avg Daily Sales: {avg_daily_sales} units/day
Lead Time: {lead_time_days} days
Safety Stock: {safety_stock} units
Seasonality: {seasonality_flag}
Decision: {decision_label}
Recommended Reorder Quantity: {reorder_quantity} units

Explain why this recommendation was made and suggest the most important next action for the planner."""
        )
        
        self.chain = self.prompt | self.llm_client.client | StrOutputParser()

    def analyze_row(self, row: dict) -> Dict:
        """Analyzes a single inventory row."""
        data_complete = True
        
        # Calculate days_remaining
        avg_sales = row.get('avg_daily_sales', 1.0)
        stock = row.get('current_stock', 0)
        days_remaining = stock / avg_sales if avg_sales > 0 else 0
        
        # Run tools
        decision_label, decision_emoji = self.decision_engine.evaluate(row)
        reorder_qty, formula_explanation = self.reorder_calculator.calculate_reorder_quantity(row)
        
        # Build result dictionary
        res_dict = {
            "product_id": str(row.get('product_id', '')),
            "product_name": str(row.get('product_name', '')),
            "category": str(row.get('category', '')),
            "current_stock": int(stock),
            "avg_daily_sales": float(avg_sales),
            "days_remaining": float(days_remaining),
            "lead_time_days": int(row.get('lead_time_days', 7)),
            "safety_stock": int(row.get('safety_stock', 0)),
            "reorder_level": int(row.get('reorder_level', 0)),
            "seasonality_flag": str(row.get('seasonality_flag', 'Normal')),
            "decision_label": decision_label,
            "decision_emoji": decision_emoji,
            "reorder_quantity": int(reorder_qty),
            "formula_explanation": formula_explanation,
            "data_complete": data_complete
        }
        return res_dict

    def generate_item_explanation(self, row: dict) -> str:
        """Runs the LangChain LLM evaluation for a single row on demand."""
        chain_inputs = {
            "product_name": row.get('product_name', 'Unknown'),
            "category": row.get('category', 'Unknown'),
            "current_stock": row.get('current_stock', 0),
            "avg_daily_sales": row.get('avg_daily_sales', 1.0),
            "lead_time_days": row.get('lead_time_days', 7),
            "safety_stock": row.get('safety_stock', 0),
            "seasonality_flag": row.get('seasonality_flag', 'Normal'),
            "decision_label": row.get('decision_label', 'Unknown'),
            "reorder_quantity": row.get('reorder_quantity', 0)
        }
        return self.llm_client.generate_explanation(self.chain, chain_inputs)

    def analyze_all(self, df: pd.DataFrame, progress_callback=None) -> List[Dict]:
        """
        Analyzes the given DataFrame, updating each row with AI insights.
        
        Args:
            df (pd.DataFrame): DataFrame loaded and cleaned by data_loader.
            progress_callback (callable): Optional callback for progress updates.
            
        Returns:
            list[dict]: List of dictionaries containing results for each product.
        """
        results = []
        total_rows = len(df)
        for i, (index, row_series) in enumerate(df.iterrows()):
            row = row_series.to_dict()
            res_dict = self.analyze_row(row)
            results.append(res_dict)
            if progress_callback:
                progress_callback(i + 1, total_rows)
            
        return results

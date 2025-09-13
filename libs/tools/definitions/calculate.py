"""
Calculate tool for performing mathematical calculations.
"""

import math
import re
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class CalculateTool(Tool):
    """Tool for performing mathematical calculations and expressions."""
    
    def get_name(self) -> str:
        return "calculate"
    
    def get_description(self) -> str:
        return "Perform mathematical calculations and expressions"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="expression",
                type="string",
                description="Mathematical expression to evaluate, e.g., '2 + 2', 'sqrt(16)', 'sin(pi/2)'",
                required=True
            ),
            Parameter(
                name="precision",
                type="integer",
                description="Number of decimal places for the result",
                default=2,
                minimum=0,
                maximum=10
            ),
            Parameter(
                name="return_steps",
                type="boolean",
                description="Whether to return intermediate calculation steps",
                default=False
            )
        ]
    
    def get_example_usage(self) -> Optional[Dict[str, Any]]:
        return {
            "request": {
                "expression": "sqrt(16) + 3 * 5",
                "precision": 2
            },
            "response": {
                "result": 19.00,
                "expression": "sqrt(16) + 3 * 5",
                "formatted": "4 + 15 = 19.00"
            }
        }
    
    async def execute(self, **kwargs) -> Any:
        """Execute the calculation."""
        expression = kwargs.get('expression', '')
        precision = kwargs.get('precision', 2)
        return_steps = kwargs.get('return_steps', False)
        
        try:
            # Create a safe namespace for evaluation
            safe_dict = {
                'abs': abs,
                'round': round,
                'min': min,
                'max': max,
                'sum': sum,
                'pow': pow,
                # Math functions
                'sqrt': math.sqrt,
                'sin': math.sin,
                'cos': math.cos,
                'tan': math.tan,
                'asin': math.asin,
                'acos': math.acos,
                'atan': math.atan,
                'log': math.log,
                'log10': math.log10,
                'exp': math.exp,
                'pi': math.pi,
                'e': math.e,
            }
            
            # Evaluate the expression
            result = eval(expression, {"__builtins__": {}}, safe_dict)
            
            # Format the result
            if isinstance(result, (int, float)):
                formatted_result = round(result, precision)
            else:
                formatted_result = result
            
            response = {
                "result": formatted_result,
                "expression": expression,
            }
            
            if return_steps:
                # Simple step breakdown (could be enhanced)
                steps = self._get_calculation_steps(expression, safe_dict)
                response["steps"] = steps
            
            return response
            
        except Exception as e:
            return {
                "error": f"Calculation error: {str(e)}",
                "expression": expression
            }
    
    def _get_calculation_steps(self, expression: str, namespace: dict) -> List[str]:
        """Get intermediate calculation steps (simplified)."""
        steps = []
        
        # This is a simplified version - a real implementation would
        # parse the expression tree and evaluate step by step
        steps.append(f"Input: {expression}")
        
        # Replace functions with their values for display
        step_expr = expression
        for func_name in ['sqrt', 'sin', 'cos', 'tan', 'log', 'exp']:
            pattern = f'{func_name}\\(([^)]+)\\)'
            matches = re.findall(pattern, step_expr)
            for match in matches:
                try:
                    value = eval(f"{func_name}({match})", {"__builtins__": {}}, namespace)
                    step_expr = step_expr.replace(f"{func_name}({match})", str(round(value, 4)))
                    steps.append(f"{func_name}({match}) = {round(value, 4)}")
                except:
                    pass
        
        if step_expr != expression:
            steps.append(f"Simplified: {step_expr}")
        
        return steps


# Export the tool instance
tool = CalculateTool()
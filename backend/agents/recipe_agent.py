"""
Recipe Agent
Handles recipe formatting, validation, and processing
"""

from .base_agent import BaseAgent

class RecipeAgent(BaseAgent):
    """Agent responsible for recipe data processing"""
    
    def __init__(self, recipes_df):
        """
        Initialize recipe agent
        
        Args:
            recipes_df: Pandas DataFrame with recipe data
        """
        super().__init__("Recipe")
        self.recipes = recipes_df
        self.log_info("✅ Recipe agent ready")
    
    def process(self, recipe_ids, max_recipes=3):
        """
        Process list of recipe IDs into formatted recipe objects
        
        Args:
            recipe_ids (list): List of recipe IDs to process
            max_recipes (int): Maximum number of recipes to return
            
        Returns:
            list: List of formatted recipe objects
        """
        self.log_info(f"Processing {len(recipe_ids)} recipe candidates")
        
        processed_recipes = []
        
        for idx, recipe_id in enumerate(recipe_ids[:max_recipes * 2]):
            try:
                recipe_id = int(recipe_id)
                recipe_data = self._fetch_recipe(recipe_id)
                
                if recipe_data is None:
                    continue
                
                # Validate recipe
                if not self._validate_recipe(recipe_data):
                    self.log_warning(f"Recipe {recipe_id} failed validation")
                    continue
                
                # Format recipe
                formatted_recipe = self._format_recipe(recipe_data)
                
                if formatted_recipe:
                    processed_recipes.append(formatted_recipe)
                    self.log_debug(f"✅ Processed: {formatted_recipe['recipe_name']}")
                
                # Stop when we have enough
                if len(processed_recipes) >= max_recipes:
                    break
                    
            except Exception as e:
                self.log_error(f"Error processing recipe {recipe_id}: {e}")
                continue
        
        self.log_info(f"Successfully processed {len(processed_recipes)} recipes")
        return processed_recipes
    
    def _fetch_recipe(self, recipe_id):
        """
        Fetch recipe data from DataFrame
        
        Args:
            recipe_id (int): Recipe ID
            
        Returns:
            pandas.Series or None: Recipe data
        """
        matches = self.recipes[self.recipes['id'] == recipe_id]
        
        if matches.empty:
            self.log_warning(f"Recipe {recipe_id} not found")
            return None
        
        return matches.iloc[0]
    
    def _validate_recipe(self, recipe_data):
        """
        Validate recipe has required fields
        
        Args:
            recipe_data (pandas.Series): Recipe data
            
        Returns:
            bool: True if valid
        """
        # Check ingredients
        if not isinstance(recipe_data['ingredients_clean'], list):
            return False
        if len(recipe_data['ingredients_clean']) == 0:
            return False
        
        # Check steps
        if not isinstance(recipe_data['steps'], list):
            return False
        if len(recipe_data['steps']) == 0:
            return False
        
        return True
    
    def _format_recipe(self, recipe_data):
        """
        Format recipe data into standard output format
        
        Args:
            recipe_data (pandas.Series): Raw recipe data
            
        Returns:
            dict: Formatted recipe object
        """
        try:
            # Format instructions
            instructions = self._format_instructions(recipe_data['steps'])
            
            if not instructions:
                return None
            
            # Format nutrition
            nutrition = self._format_nutrition(recipe_data)
            
            # Build recipe object
            recipe_obj = {
                'recipe_id': int(recipe_data['id']),
                'recipe_name': str(recipe_data['name']),
                'ingredients': list(recipe_data['ingredients_clean'][:15]),
                'instructions': instructions,
                'nutrition': nutrition,
                'difficulty': str(recipe_data['difficulty_level']),
                'estimated_time': self._safe_int(recipe_data['minutes'], 30),
                'rating': round(self._safe_float(recipe_data['avg_rating'], 4.0), 1),
                'cuisine': str(recipe_data['cuisine'])
            }
            
            return recipe_obj
            
        except Exception as e:
            self.log_error(f"Error formatting recipe: {e}")
            return None
    
    def _format_instructions(self, steps):
        """
        Format cooking steps into numbered instructions
        
        Args:
            steps (list): List of cooking steps
            
        Returns:
            str: Formatted instructions
        """
        formatted_steps = []
        
        for i, step in enumerate(steps[:10], 1):
            step_str = str(step).strip()
            if len(step_str) > 5:
                formatted_steps.append(f"{i}. {step_str}")
        
        if len(formatted_steps) == 0:
            return None
        
        return "\n".join(formatted_steps)
    
    def _format_nutrition(self, recipe_data):
        """
        Format nutrition information
        
        Args:
            recipe_data (pandas.Series): Recipe data
            
        Returns:
            dict: Nutrition information
        """
        return {
            'calories': self._safe_int(recipe_data['calories'], 350),
            'protein': self._safe_int(recipe_data['protein'], 15),
            'fat': self._safe_int(recipe_data['fat'], 12),
            'carbs': self._safe_int(recipe_data['carbs'], 45),
            'health_score': round(self._safe_float(recipe_data['health_score'], 0.5), 2)
        }
    
    def _safe_int(self, value, default=0):
        """Safely convert value to int"""
        try:
            if value is None or value == '' or str(value).lower() == 'nan':
                return default
            return int(float(value))
        except:
            return default
    
    def _safe_float(self, value, default=0.0):
        """Safely convert value to float"""
        try:
            if value is None or value == '' or str(value).lower() == 'nan':
                return default
            return float(value)
        except:
            return default
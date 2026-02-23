"""
Formatting Agent
Enhances recipe presentation using Gemini AI
"""

import google.generativeai as genai
import os
import json
from .base_agent import BaseAgent


class FormattingAgent(BaseAgent):
    """Agent responsible for formatting and enhancing recipe presentation"""
    
    def __init__(self):
        """Initialize formatting agent with Gemini"""
        super().__init__("Formatting")
        
        self.model = None
        self.formatting_available = False
        
        self._setup_gemini()
    
    def _setup_gemini(self):
        """Initialize Gemini API connection"""
        self.log_info("Setting up Gemini for formatting...")
        
        try:
            api_key = os.environ.get('GEMINI_API_KEY')
            
            if not api_key:
                self.log_warning("GEMINI_API_KEY not found - formatting disabled")
                self.formatting_available = False
                return
            
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            
            self.formatting_available = True
            self.log_info("✅ Gemini formatting ready")
            
        except Exception as e:
            self.formatting_available = False
            self.log_error(f"Failed to setup Gemini: {e}")
    
    def process(self, recipe_data):
        """
        Format a single recipe (implements BaseAgent.process)
        
        Args:
            recipe_data (dict): Recipe data from RecipeAgent
            
        Returns:
            dict: Enhanced recipe with better formatting
        """
        return self.format_recipe(recipe_data)
    
    def format_recipe(self, recipe_data):
        """
        Format and enhance a recipe
        
        Args:
            recipe_data (dict): Raw recipe data
            
        Returns:
            dict: Enhanced recipe (or original if formatting fails)
        """
        # If formatting unavailable, return original
        if not self.formatting_available:
            self.log_debug("Formatting unavailable, returning original")
            return recipe_data
        
        self.log_info(f"Formatting: {recipe_data.get('recipe_name', 'Unknown')}")
        
        try:
            enhanced = self._gemini_format(recipe_data)
            self.log_info("✅ Recipe enhanced")
            return enhanced
            
        except Exception as e:
            self.log_error(f"Formatting failed: {e}", exc_info=True)
            # Fallback: return original recipe
            return recipe_data
    
    def format_batch(self, recipes, max_recipes=3):
        """
        Format multiple recipes
        
        Args:
            recipes (list): List of recipe dicts
            max_recipes (int): Maximum to format
            
        Returns:
            list: Formatted recipes
        """
        self.log_info(f"Batch formatting {min(len(recipes), max_recipes)} recipes")
        
        formatted = []
        for recipe in recipes[:max_recipes]:
            formatted.append(self.format_recipe(recipe))
        
        return formatted
    
    def _gemini_format(self, recipe_data):
        """Use Gemini to enhance recipe"""
        
        # Extract data
        name = recipe_data.get('recipe_name', 'Unknown')
        ingredients = recipe_data.get('ingredients', [])
        instructions = recipe_data.get('instructions', '')
        time = recipe_data.get('estimated_time', 30)
        difficulty = recipe_data.get('difficulty', 'Medium')
        cuisine = recipe_data.get('cuisine', 'other')
        nutrition = recipe_data.get('nutrition', {})
        
        prompt = f"""You are a recipe formatter. Enhance this recipe's presentation while keeping it practical.

**RECIPE:**
Name: {name}
Time: {time} minutes
Difficulty: {difficulty}
Cuisine: {cuisine}

**INGREDIENTS:**
{chr(10).join(f"- {ing}" for ing in ingredients[:20])}

**INSTRUCTIONS:**
{instructions}

**NUTRITION:**
Calories: {nutrition.get('calories', 0)}, Protein: {nutrition.get('protein', 0)}g, Fat: {nutrition.get('fat', 0)}g, Carbs: {nutrition.get('carbs', 0)}g

**TASK:**
1. Write ONE compelling sentence describing this dish
2. Clean ingredient names (remove measurements, make readable)
3. Improve instruction clarity (keep numbered format)
4. Add 1-2 practical cooking tips

**RETURN ONLY THIS JSON:**
{{
  "description": "one appetizing sentence",
  "ingredients": ["cleaned ingredient 1", "cleaned ingredient 2", ...],
  "instructions": "improved numbered instructions",
  "tips": "1-2 practical tips"
}}

Be concise. No markdown, just JSON."""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.7,
                    'max_output_tokens': 1500,
                }
            )
            
            result_text = response.text.strip()
            
            # Clean JSON from response
            if '```json' in result_text:
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif '```' in result_text:
                result_text = result_text.split('```')[1].split('```')[0].strip()
            
            enhancements = json.loads(result_text)
            
            # Merge enhancements with original
            enhanced = recipe_data.copy()
            
            if 'description' in enhancements and enhancements['description']:
                enhanced['description'] = enhancements['description']
            
            if 'ingredients' in enhancements and enhancements['ingredients']:
                enhanced['ingredients'] = enhancements['ingredients']
            
            if 'instructions' in enhancements and enhancements['instructions']:
                enhanced['instructions'] = enhancements['instructions']
            
            if 'tips' in enhancements and enhancements['tips']:
                enhanced['cooking_tips'] = enhancements['tips']
            
            return enhanced
            
        except json.JSONDecodeError as e:
            self.log_error(f"JSON parse error: {e}")
            raise
        except Exception as e:
            self.log_error(f"Gemini API error: {e}")
            raise
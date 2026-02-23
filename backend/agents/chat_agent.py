"""
Chat Agent
Handles Q&A using Google Gemini AI
"""

import os
import google.generativeai as genai
from .base_agent import BaseAgent

class ChatAgent(BaseAgent):
    """Agent responsible for answering questions about recipes"""
    
    def __init__(self, recipes_df):
        """
        Initialize chat agent with Gemini API
        
        Args:
            recipes_df: Pandas DataFrame with recipe data
        """
        super().__init__("Chat")
        
        self.recipes = recipes_df
        self.model = None
        self.llm_available = False
        
        self._setup_gemini()
    
    def _setup_gemini(self):
        """Initialize Gemini API connection"""
        self.log_info("Connecting to Gemini AI...")
        
        try:
            api_key = os.environ.get('GEMINI_API_KEY')
            
            if not api_key:
                self.log_warning("GEMINI_API_KEY not found in environment")
                self.llm_available = False
                return
            
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
            
            # Test connection
            test_response = self.model.generate_content("test")
            
            self.llm_available = True
            self.log_info("✅ Gemini AI connected successfully")
            
        except Exception as e:
            self.llm_available = False
            self.log_error(f"Failed to connect to Gemini: {e}")
    
    def process(self, recipe_id, question):
        """
        Answer a question about a specific recipe
        
        Args:
            recipe_id (int): Recipe ID
            question (str): User's question
            
        Returns:
            str: AI-generated answer
        """
        self.log_info(f"Answering question for recipe {recipe_id}")
        self.log_debug(f"Question: {question[:50]}...")
        
        if not self.llm_available:
            return "AI chat is not available. Please check your GEMINI_API_KEY in the .env file."
        
        try:
            # Fetch recipe
            recipe = self._fetch_recipe(recipe_id)
            
            if recipe is None:
                return "Sorry, I couldn't find that recipe."
            
            # Build context
            context = self._build_context(recipe)
            
            # Generate prompt
            prompt = self._build_prompt(context, question)
            
            # Get AI response
            answer = self._get_ai_response(prompt)
            
            self.log_info("✅ Answer generated successfully")
            return answer
            
        except Exception as e:
            self.log_error(f"Error generating answer: {e}", exc_info=True)
            return f"Sorry, I couldn't answer that question: {str(e)}"
    
    def _fetch_recipe(self, recipe_id):
        """
        Fetch recipe data
        
        Args:
            recipe_id (int): Recipe ID
            
        Returns:
            pandas.Series or None: Recipe data
        """
        try:
            matches = self.recipes[self.recipes['id'] == int(recipe_id)]
            
            if matches.empty:
                self.log_warning(f"Recipe {recipe_id} not found")
                return None
            
            return matches.iloc[0]
            
        except Exception as e:
            self.log_error(f"Error fetching recipe: {e}")
            return None
    
    def _build_context(self, recipe):
        """
        Build context string from recipe data
        
        Args:
            recipe (pandas.Series): Recipe data
            
        Returns:
            str: Context string
        """
        context = f"""Recipe: {recipe['name']}

Ingredients: {', '.join(recipe['ingredients_clean'][:10])}

Steps: {' '.join(recipe['steps'][:3])}

Cooking Time: {recipe['minutes']} minutes

Difficulty: {recipe['difficulty_level']}

Cuisine: {recipe['cuisine']}"""
        
        return context
    
    def _build_prompt(self, context, question):
        """
        Build prompt for Gemini
        
        Args:
            context (str): Recipe context
            question (str): User question
            
        Returns:
            str: Full prompt
        """
        prompt = f"""{context}

User Question: {question}

Instructions: Provide a helpful, concise answer (2-3 sentences) based on this recipe. 
Be practical and specific. If the question is about substitutions, suggest alternatives. 
If it's about technique, explain clearly. If it's about timing, be precise."""
        
        return prompt
    
    def _get_ai_response(self, prompt):
        """
        Get response from Gemini API
        
        Args:
            prompt (str): Full prompt
            
        Returns:
            str: AI response
        """
        try:
            response = self.model.generate_content(prompt)
            answer = response.text.strip()
            
            if not answer:
                return "Sorry, I couldn't generate a good answer for that question."
            
            return answer
            
        except Exception as e:
            self.log_error(f"Gemini API error: {e}")
            raise
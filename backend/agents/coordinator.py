"""
Agent Coordinator
Orchestrates communication between all agents
"""

from utils.logger import setup_logger
from .retrieval_agent import RetrievalAgent
from .recipe_agent import RecipeAgent
from .chat_agent import ChatAgent
from .formatting_agent import FormattingAgent  
from ml_models import RecipeSimilarityRecommender, IngredientSubstitutionModel


class AgentCoordinator:
    """Coordinates multiple agents to fulfill requests"""
    
    def __init__(self, recipes_df):
        """
        Initialize coordinator with all agents
        
        Args:
            recipes_df: Pandas DataFrame with recipe data
        """
        self.logger = setup_logger('coordinator')
        self.logger.info("🎯 Initializing Agent Coordinator...")
        
        # Initialize all agents
        self.retrieval_agent = RetrievalAgent(recipes_df)
        self.recipe_agent = RecipeAgent(recipes_df)
        self.chat_agent = ChatAgent(recipes_df)
        self.formatting_agent = FormattingAgent() 
        
        self.logger.info("✅ All agents initialized successfully")

        self.logger.info("🤖 Initializing ML models...")
        self.recommender = RecipeSimilarityRecommender(
            recipes_df, 
            self.retrieval_agent.embedder
        )
        self.substitution_model = IngredientSubstitutionModel(
            recipes_df,
            self.retrieval_agent.embedder
        )
        
        self.logger.info("✅ All agents and ML models initialized")
    
    def generate_recipes(self, ingredients, max_time='any', difficulty='any', format_with_ai=True):
        """
        Generate recipe recommendations
        
        Args:
            ingredients (str): Comma-separated ingredients
            max_time (str): Maximum cooking time
            difficulty (str): Difficulty level
            format_with_ai (bool): Use AI formatting (default: True)
            
        Returns:
            dict: Recipe result with alternatives
        """
        self.logger.info(f"📝 Coordinating recipe generation: '{ingredients}'")
        
        try:
            # Step 1: Retrieval Agent - Search for matching recipes
            self.logger.debug("Step 1: Searching for matching recipes...")
            search_results = self.retrieval_agent.process(
                query=ingredients,
                n_results=10,
                max_time=max_time,
                difficulty=difficulty
            )
            
            # Check if we found any recipes
            if not search_results['ids'] or len(search_results['ids'][0]) == 0:
                self.logger.warning("No matching recipes found")
                return {
                    'error': 'No matching recipes found with these filters. Try adjusting your preferences!'
                }
            
            recipe_ids = search_results['ids'][0]
            
            # Step 2: Recipe Agent - Process and format recipes
            self.logger.debug(f"Step 2: Processing {len(recipe_ids)} recipe candidates...")
            processed_recipes = self.recipe_agent.process(
                recipe_ids=recipe_ids,
                max_recipes=3
            )
            
            # Check if any recipes were successfully processed
            if len(processed_recipes) == 0:
                self.logger.warning("No recipes could be processed")
                return {
                    'error': 'Could not process any matching recipes. Try different ingredients.'
                }
            
            # Step 3: Formatting Agent - Enhance with AI (NEW)
            if format_with_ai and self.formatting_agent.formatting_available:
                self.logger.debug("Step 3: Enhancing recipes with AI formatting...")
                processed_recipes = self.formatting_agent.format_batch(
                    processed_recipes,
                    max_recipes=3
                )
                self.logger.debug("✅ Recipes enhanced with AI")
            else:
                self.logger.debug("Step 3: Skipping AI formatting (disabled or unavailable)")
            
            # Step 4: Format response with main recipe + alternatives
            main_recipe = processed_recipes[0].copy()
            alternatives = processed_recipes[1:] if len(processed_recipes) > 1 else []
            
            main_recipe['alternatives'] = alternatives
            
            self.logger.info(f"✅ Generated {len(processed_recipes)} recipes successfully")
            self.logger.debug(f"Main: {main_recipe['recipe_name']}, Alternatives: {len(alternatives)}")
            
            return main_recipe
            
        except Exception as e:
            self.logger.error(f"Error in recipe generation: {e}", exc_info=True)
            return {
                'error': f'Error generating recipe: {str(e)}'
            }
    
    def answer_question(self, recipe_id, question):
        """
        Answer a question about a recipe
        
        Args:
            recipe_id (int): Recipe ID
            question (str): User's question
            
        Returns:
            str: Answer from chat agent
        """
        self.logger.info(f"💬 Coordinating Q&A for recipe {recipe_id}")
        
        try:
            # Delegate to chat agent
            answer = self.chat_agent.process(recipe_id, question)
            
            self.logger.info("✅ Question answered successfully")
            return answer
            
        except Exception as e:
            self.logger.error(f"Error answering question: {e}", exc_info=True)
            return f"Sorry, I couldn't answer that question: {str(e)}"
    
    def search_recipes(self, query, n_results=5):
        """
        Search for recipes (simple search without processing)
        
        Args:
            query (str): Search query
            n_results (int): Number of results
            
        Returns:
            dict: Search results
        """
        self.logger.info(f"🔍 Coordinating recipe search: '{query}'")
        
        try:
            results = self.retrieval_agent.process(
                query=query,
                n_results=n_results
            )
            
            self.logger.info(f"✅ Found {len(results['ids'][0])} results")
            return results
            
        except Exception as e:
            self.logger.error(f"Error in search: {e}", exc_info=True)
            return {'ids': [[]], 'metadatas': [[]], 'documents': [[]]}
    
    def get_similar_recipes(self, recipe_id, n_recommendations=5):
        """
        Get similar recipes using ML recommender
        
        Args:
            recipe_id (int): Recipe ID
            n_recommendations (int): Number of recommendations
            
        Returns:
            list: Similar recipes with scores
        """
        self.logger.info(f"🔍 Finding similar recipes to {recipe_id}")
        
        try:
            recommendations = self.recommender.find_similar(
                recipe_id, 
                n_recommendations=n_recommendations,
                method='hybrid'
            )
            
            self.logger.info(f"✅ Found {len(recommendations)} similar recipes")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error getting similar recipes: {e}", exc_info=True)
            return []

    def find_substitutes(self, ingredient, recipe_ingredients=None, n_substitutes=5):
        """
        Find ingredient substitutes using ML model
        
        Args:
            ingredient (str): Ingredient to substitute
            recipe_ingredients (list): Other ingredients in recipe (context)
            n_substitutes (int): Number of substitutes
            
        Returns:
            list: Substitute suggestions
        """
        self.logger.info(f"🔄 Finding substitutes for: {ingredient}")
        
        try:
            substitutes = self.substitution_model.find_substitutes(
                ingredient,
                n_substitutes=n_substitutes,
                context_ingredients=recipe_ingredients
            )
            
            self.logger.info(f"✅ Found {len(substitutes)} substitutes")
            return substitutes
            
        except Exception as e:
            self.logger.error(f"Error finding substitutes: {e}", exc_info=True)
            return []
        
    def get_stats(self):
        """Get coordinator statistics"""
        return {
            'retrieval_agent': {
                'status': 'active',
                'indexed_recipes': self.retrieval_agent.collection.count() if self.retrieval_agent.collection else 0
            },
            'recipe_agent': {
                'status': 'active',
                'total_recipes': len(self.recipe_agent.recipes)
            },
            'chat_agent': {
                'status': 'active' if self.chat_agent.llm_available else 'unavailable',
                'model': 'gemini-2.5-flash'
            },
            'formatting_agent': {  # NEW
                'status': 'active' if self.formatting_agent.formatting_available else 'unavailable',
                'model': 'gemini-1.5-flash'
            },
            'ml_recommender': self.recommender.get_stats(),
            'ml_substitution': self.substitution_model.get_stats()
        }
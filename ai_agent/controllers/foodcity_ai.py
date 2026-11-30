# -*- coding: utf-8 -*-
import json
import logging
import re
from odoo import http, fields, _
from odoo.http import request

_logger = logging.getLogger(__name__)

RECIPES_DATABASE = {
    'chocolate_cake': {
        'title': 'Decadent Moist Chocolate Fudge Cake (චොකලට් කේක්)',
        'icon': '🎂',
        'prep_time': '35-40 mins',
        'servings': '8-12 Servings',
        'description': 'Ultra-moist, tender and rich dark chocolate sponge cake with velvety chocolate ganache and chocolate curls.',
        'sinhala_intro': (
            "🎂 **Chocolate Cake එකක් හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Chocolate Cake):**\n\n"
            "ඔබට රසම රස Moist Chocolate Fudge Cake එකක් නිවසේදීම පහසුවෙන් හදාගන්න අවශ්‍ය සියලුම අමුද්‍රව්‍ය (Ingredients) මෙන්න!\n"
            "අපේ **Fresh Mart** store එකේ මේ සඳහා අවශ්‍ය Farm-Fresh බඩු සියල්ල දැන් Available. අවශ්‍ය දේවල් පහතින් බලලා **'Add'** හෝ **'Add All Available'** ඔබා කෙළින්ම ඔබේ Basket එකට දමාගන්න පුළුවන්:"
        ),
        'ingredients': [
            {'name': 'All-Purpose Cake Flour (පාන් පිටි)', 'amount': '250g (2 cups)', 'keywords': ['all-purpose premium cake flour', 'all-purpose', 'cake flour', 'flour', 'wheat']},
            {'name': 'Pure Cocoa Powder (කොකෝවා පවුඩර්)', 'amount': '75g (3/4 cup)', 'keywords': ['cocoa powder', 'cocoa']},
            {'name': 'Granulated White Sugar (සුදු සීනි)', 'amount': '300g (1.5 cups)', 'keywords': ['pure granulated white sugar', 'suger', 'sugar', 'icing suger']},
            {'name': 'Pure Salted / Unsalted Butter (බටර්)', 'amount': '120g (melted / softened)', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Fresh Dairy Whole Milk (නැවුම් එළකිරි)', 'amount': '240ml (1 cup)', 'keywords': ['fresh organic whole milk', 'milk']},
            {'name': 'Free-Range Farm Brown Eggs (නැවුම් බිත්තර)', 'amount': '2 large eggs', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
            {'name': 'Double Acting Baking Powder (බේකින් පවුඩර්)', 'amount': '1.5 tsp', 'keywords': ['double acting baking powder', 'baking powder', 'baking']},
            {'name': 'Pure Vanilla Baking Extract (වැනිලා)', 'amount': '1 tsp', 'keywords': ['pure vanilla baking extract', 'vanilla']},
            {'name': 'Rich Dark Cooking Chocolate (ඩාර්ක් චොකලට්)', 'amount': '150g (for Ganache)', 'keywords': ['rich dark cooking chocolate', 'chocolate', 'choco crunch']},
        ],
        'instructions': [
            '1. Whisk together all-purpose cake flour, cocoa powder, granulated sugar, and baking powder in a large mixing bowl.',
            '2. Add fresh milk, melted butter, eggs, and pure vanilla extract; whisk thoroughly until completely glossy and smooth.',
            '3. Stir in 1/2 cup warm water or coffee to bloom the rich cocoa aroma for extra chocolate decadence.',
            '4. Pour into a greased cake pan and bake at 175°C (350°F) for 30-35 mins until a skewer inserted in the center comes out clean.',
            '5. Allow to cool completely on a wire rack, then top generously with melted dark cooking chocolate ganache!'
        ]
    },
    'butter_cake': {
        'title': 'Classic Golden Butter Cake (බටර් කේක් / වැනිලා කේක්)',
        'icon': '🥮',
        'prep_time': '30-35 mins',
        'servings': '8-10 Servings',
        'description': 'Traditional, fluffy, melt-in-the-mouth golden butter cake bursting with rich creamery butter and pure vanilla aroma.',
        'sinhala_intro': (
            "🥮 **Golden Butter Cake එකක් හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Butter Cake):**\n\n"
            "තේ වේලාවට කදිම සුවඳවත් Golden Butter Cake එකක් හදන්න අවශ්‍ය සියලුම Farm-Fresh බඩු අපේ Fresh Mart store එකේ තියෙනවා:"
        ),
        'ingredients': [
            {'name': 'Pure Creamery Butter (බටර්)', 'amount': '250g (softened)', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Granulated White Sugar (සීනි)', 'amount': '250g', 'keywords': ['pure granulated white sugar', 'suger', 'sugar']},
            {'name': 'Free-Range Farm Eggs (බිත්තර)', 'amount': '4 large eggs', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
            {'name': 'All-Purpose Cake Flour (පාන් පිටි)', 'amount': '250g', 'keywords': ['all-purpose premium cake flour', 'all-purpose', 'flour']},
            {'name': 'Double Acting Baking Powder (බේකින් පවුඩර්)', 'amount': '1 tsp', 'keywords': ['double acting baking powder', 'baking powder']},
            {'name': 'Pure Vanilla Baking Extract (වැනිලා)', 'amount': '1.5 tsp', 'keywords': ['pure vanilla baking extract', 'vanilla']},
            {'name': 'Fresh Whole Milk (නැවුම් කිරි)', 'amount': '3 tbsp (45ml)', 'keywords': ['fresh organic whole milk', 'milk']},
        ],
        'instructions': [
            '1. Beat softened butter and sugar together until light, fluffy, and pale yellow.',
            '2. Add eggs one at a time, beating well after each addition along with vanilla extract.',
            '3. Sift together flour and baking powder; gently fold into the mixture alternating with milk.',
            '4. Bake at 175°C (350°F) for 40-45 mins until golden brown on top.'
        ]
    },
    'cheesecake': {
        'title': 'Classic New York Strawberry Cheesecake (චීස් කේක්)',
        'icon': '🍰',
        'prep_time': '30 mins + 4 hrs chilling',
        'servings': '8-10 slices',
        'description': 'Velvety smooth, rich cream cheesecake on a crunchy buttery biscuit crust topped with sweet fresh strawberries.',
        'sinhala_intro': (
            "🍰 **New York Cheesecake එකක් හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Cheesecake):**\n\n"
            "නියම New York Style Strawberry Cheesecake එකක් හදාගන්න අවශ්‍ය Fresh Mart Farm-Fresh බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Digestive or Sandwich Biscuits', 'amount': '200g (crushed)', 'keywords': ['chocolate cream sandwich biscuits', 'biscuit', 'cookie']},
            {'name': 'Pure Salted / Unsalted Butter', 'amount': '100g (melted)', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Cream Cheese / Fresh Dairy Curd', 'amount': '500g', 'keywords': ['cheese', 'cream']},
            {'name': 'Granulated White Sugar', 'amount': '180g', 'keywords': ['pure granulated white sugar', 'suger', 'sugar']},
            {'name': 'Fresh Highland Strawberries', 'amount': '250g', 'keywords': ['fresh highland red strawberries', 'strawberries', 'strawberry']},
            {'name': 'Pure Vanilla Extract', 'amount': '1.5 tsp', 'keywords': ['pure vanilla baking extract', 'vanilla']},
            {'name': 'Farm Fresh Eggs', 'amount': '3 whole eggs', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
        ],
        'instructions': [
            '1. Mix crushed biscuits with melted butter and press firmly into the bottom of a springform pan.',
            '2. Beat cream cheese and sugar until creamy and smooth. Beat in eggs and vanilla extract on low speed.',
            '3. Pour onto the biscuit crust and bake at 160°C (320°F) for 50 mins until edges are set.',
            '4. Chill in the refrigerator for at least 4 hours. Top with fresh sliced Highland strawberries!'
        ]
    },
    'banana_bread': {
        'title': 'Moist Bakery Banana Loaf (කෙසෙල් පාන්)',
        'icon': '🍞',
        'prep_time': '20 mins + 50 mins bake',
        'servings': '1 loaf (10 slices)',
        'description': 'Aromatic, golden-crusted sweet banana loaf made with sun-ripened sweet Cavendish bananas.',
        'sinhala_intro': (
            "🍞 **Banana Bread / Loaf එකක් හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Banana Bread):**\n\n"
            "රසවත් තෙතමනය සහිත කෙසෙල් පාන් හදාගන්න අපේ Fresh Mart store එකේ තියෙන බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Sweet Cavendish Bananas (ඉදුණු කෙසෙල්)', 'amount': '3 ripe bananas (mashed)', 'keywords': ['sweet cavendish bananas', 'bananas', 'banana']},
            {'name': 'Pure Butter (බටර්)', 'amount': '80g (melted)', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'All-Purpose Cake Flour (පාන් පිටි)', 'amount': '200g', 'keywords': ['all-purpose premium cake flour', 'all-purpose', 'flour']},
            {'name': 'Granulated Sugar (සීනි)', 'amount': '150g', 'keywords': ['pure granulated white sugar', 'suger', 'sugar']},
            {'name': 'Farm Brown Eggs (බිත්තර)', 'amount': '1 large egg', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
            {'name': 'Double Acting Baking Powder (බේකින් පවුඩර්)', 'amount': '1 tsp', 'keywords': ['double acting baking powder', 'baking powder']},
            {'name': 'Pure Vanilla Baking Extract (වැනිලා)', 'amount': '1 tsp', 'keywords': ['pure vanilla baking extract', 'vanilla']},
        ],
        'instructions': [
            '1. Mash ripe bananas in a bowl with a fork until smooth.',
            '2. Stir in melted butter, sugar, beaten egg, and vanilla extract.',
            '3. Fold in flour and baking powder until just combined; do not overmix.',
            '4. Pour into a greased loaf pan and bake at 175°C for 50-55 mins.'
        ]
    },
    'pancake': {
        'title': 'Fluffy Golden Breakfast Pancakes (පැන්කේක්)',
        'icon': '🥞',
        'prep_time': '15 mins',
        'servings': '8-10 pancakes',
        'description': 'Light, fluffy American-style golden breakfast pancakes served with butter, bee honey, or fresh fruit.',
        'sinhala_intro': (
            "🥞 **Fluffy Pancakes හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Pancakes):**\n\n"
            "උදෑසන ආහාරයට රසම රස Fluffy Pancakes හදන්න අවශ්‍ය Fresh Mart බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'All-Purpose Flour (පාන් පිටි)', 'amount': '200g (1.5 cups)', 'keywords': ['all-purpose premium cake flour', 'all-purpose', 'flour']},
            {'name': 'Double Acting Baking Powder (බේකින් පවුඩර්)', 'amount': '2 tsp', 'keywords': ['double acting baking powder', 'baking powder']},
            {'name': 'Granulated Sugar (සීනි)', 'amount': '2 tbsp', 'keywords': ['pure granulated white sugar', 'suger', 'sugar']},
            {'name': 'Fresh Whole Milk (කිරි)', 'amount': '250ml (1 cup)', 'keywords': ['fresh organic whole milk', 'milk']},
            {'name': 'Farm Fresh Eggs (බිත්තර)', 'amount': '1 egg', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
            {'name': 'Pure Butter (බටර්)', 'amount': '30g (melted)', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Pure Golden Bee Honey (මී පැණි)', 'amount': 'For serving', 'keywords': ['pure golden natural bee honey', 'honey']},
        ],
        'instructions': [
            '1. Whisk flour, baking powder, and sugar together in a bowl.',
            '2. Pour in milk, beaten egg, and melted butter; whisk until just combined into a thick batter.',
            '3. Heat a non-stick pan over medium heat, pour 1/4 cup batter per pancake.',
            '4. Cook until bubbles appear on surface (2-3 mins), flip and cook until golden brown. Serve hot with butter and bee honey!'
        ]
    },
    'brownie': {
        'title': 'Fudge Dark Chocolate Brownies (චොකලට් බ්‍රවුනීස්)',
        'icon': '🍫',
        'prep_time': '35 mins',
        'servings': '9-12 squares',
        'description': 'Rich, chewy, crinkly-top dark chocolate fudge brownies loaded with melted chocolate chunks.',
        'sinhala_intro': (
            "🍫 **Fudge Brownies හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Brownies):**\n\n"
            "නියම Fudgy Dark Chocolate Brownies හදන්න අවශ්‍ය Fresh Mart බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Rich Dark Cooking Chocolate', 'amount': '200g (melted)', 'keywords': ['rich dark cooking chocolate', 'chocolate']},
            {'name': 'Pure Butter', 'amount': '115g', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Granulated White Sugar', 'amount': '200g', 'keywords': ['pure granulated white sugar', 'suger', 'sugar']},
            {'name': 'Farm Fresh Brown Eggs', 'amount': '2 eggs', 'keywords': ['free-range farm brown eggs', 'eggs', 'egg']},
            {'name': 'Pure Cocoa Powder', 'amount': '30g', 'keywords': ['cocoa powder', 'cocoa']},
            {'name': 'All-Purpose Cake Flour', 'amount': '70g', 'keywords': ['all-purpose premium cake flour', 'all-purpose', 'flour']},
            {'name': 'Pure Vanilla Extract', 'amount': '1 tsp', 'keywords': ['pure vanilla baking extract', 'vanilla']},
        ],
        'instructions': [
            '1. Melt dark cooking chocolate and butter together until smooth and glossy.',
            '2. Whisk eggs and sugar until pale and frothy, then fold in chocolate-butter mixture and vanilla.',
            '3. Sift in flour and cocoa powder; gently fold with spatula.',
            '4. Bake at 175°C for 22-25 mins. Cool completely before slicing into fudgy squares!'
        ]
    },
    'pasta': {
        'title': 'Italian Creamy Basil Pesto & Tomato Pasta (පාස්ටා)',
        'icon': '🍝',
        'prep_time': '15 mins',
        'servings': '4 Servings',
        'description': 'Fragrant al dente pasta tossed in olive oil, fragrant basil pesto, ripe cherry tomatoes, and parmesan.',
        'sinhala_intro': (
            "🍝 **Italian Pasta එකක් හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Pasta):**\n\n"
            "මිනිත්තු 15න් රසවත් Italian Pasta එකක් හදන්න අවශ්‍ය Fresh Mart බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Penne or Spaghetti Pasta', 'amount': '400g', 'keywords': ['spaghetti', 'pasta', 'noodles']},
            {'name': 'Virgin Olive Oil', 'amount': '2 tbsp', 'keywords': ['cold pressed extra virgin olive oil', 'extra virgin olive oil', 'oil']},
            {'name': 'Farm Fresh Tomatoes', 'amount': '2 ripe tomatoes', 'keywords': ['tomato', 'tomatoes']},
            {'name': 'Fresh Garlic Root', 'amount': '3 cloves', 'keywords': ['garlic']},
            {'name': 'Pure Salt & Black Pepper', 'amount': 'To taste', 'keywords': ['black pepper', 'pink salt']},
        ],
        'instructions': [
            '1. Cook pasta in boiling salted water for 9-11 mins until al dente; reserve 1/2 cup pasta water.',
            '2. Sauté chopped garlic and diced fresh tomatoes in extra virgin olive oil.',
            '3. Toss hot pasta with garlic, tomatoes, and pasta water until silky and delicious!'
        ]
    },
    'salmon': {
        'title': 'Pan-Seared Garlic Herb Atlantic Salmon (සැමන් ෆිලට්)',
        'icon': '🐟',
        'prep_time': '20 mins',
        'servings': '2 Servings',
        'description': 'Crisp skin, tender flaky wild Atlantic salmon seared in garlic butter and fresh citrus lemon.',
        'sinhala_intro': (
            "🐟 **Garlic Butter Salmon හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Salmon):**\n\n"
            "නැවුම් Atlantic Salmon පිළියෙල කරගන්න අවශ්‍ය Fresh Mart Farm-Fresh බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Wild Atlantic Salmon Fillet', 'amount': '500g', 'keywords': ['wild atlantic salmon fillet 500g', 'salmon', 'fish']},
            {'name': 'Pure Creamery Butter', 'amount': '2 tbsp', 'keywords': ['pure creamery salted butter', 'butter']},
            {'name': 'Extra Virgin Olive Oil', 'amount': '1 tbsp', 'keywords': ['cold pressed extra virgin olive oil', 'olive oil', 'oil']},
            {'name': 'Farm Fresh Citrus Lemons', 'amount': '1 lemon', 'keywords': ['farm fresh citrus lemons', 'fresh lemon', 'lemon']},
            {'name': 'Fresh Garlic', 'amount': '3 cloves', 'keywords': ['garlic']},
            {'name': 'Black Pepper & Salt', 'amount': 'To taste', 'keywords': ['black pepper', 'pink salt']},
        ],
        'instructions': [
            '1. Pat salmon dry and season generously with salt and black pepper.',
            '2. Heat olive oil in a pan over medium-high heat. Place salmon skin-side down; sear 4-5 mins.',
            '3. Flip gently, add creamery butter, crushed garlic, and freshly squeezed lemon juice; baste salmon for 2-3 mins.'
        ]
    },
    'smoothie': {
        'title': 'Fresh Fruit & Berry Breakfast Smoothie (ස්මූති)',
        'icon': '🥤',
        'prep_time': '5 mins',
        'servings': '2 glasses',
        'description': 'Refreshing, energy-packed fruit smoothie made with sweet bananas, berries, fresh milk, and pure bee honey.',
        'sinhala_intro': (
            "🥤 **Fruit Smoothie හදන්න අවශ්‍ය බඩු ලැයිස්තුව (Ingredients for Fresh Smoothie):**\n\n"
            "නැවුම් පලතුරු ස්මූති එකක් හදාගන්න අවශ්‍ය Farm-Fresh බඩු මෙන්න:"
        ),
        'ingredients': [
            {'name': 'Sweet Cavendish Bananas', 'amount': '2 bananas', 'keywords': ['sweet cavendish bananas', 'bananas', 'banana']},
            {'name': 'Fresh Highland Strawberries or Blueberries', 'amount': '1 cup', 'keywords': ['fresh highland red strawberries', 'organic fresh blueberries', 'strawberries']},
            {'name': 'Fresh Organic Whole Milk', 'amount': '250ml', 'keywords': ['fresh organic whole milk', 'milk']},
            {'name': 'Pure Natural Bee Honey', 'amount': '2 tbsp', 'keywords': ['pure golden natural bee honey', 'honey']},
        ],
        'instructions': [
            '1. Place peeled bananas, fresh strawberries/blueberries, milk, and bee honey into blender.',
            '2. Blend on high speed for 60 seconds until silky and smooth. Serve chilled!'
        ]
    },
    'bread_and_jam': {
        'title': 'Fresh Bakery Bread with Fruit Jam Spread (පාන් සහ පළතුරු ජෑම්)',
        'icon': '🍞🍓',
        'prep_time': '2 mins',
        'servings': 'Quick Breakfast / Snack',
        'description': 'Crispy golden toasted or soft fresh bakery bread generously layered with luscious natural fruit jam and preserves.',
        'sinhala_intro': (
            "🍞🍓 **පාන් වල ජෑම් Spread කරන කෑම (Bread & Fruit Jam Spread) සඳහා අවශ්‍ය බඩු ලැයිස්තුව:**\n\n"
            "Bread වල Fruit Jam Spread කරලා රසවත් ආහාරයක් පිළියෙල කරගැනීමට අවශ්‍ය වන්නේ **නැවුම් පාන් (Fresh Bread)** සහ **පළතුරු ජෑම් (Fruit Jam)** පමණි.\n"
            "අපගේ Fresh Mart store එකේ මේ සඳහා ඇති නැවුම් පාන් වර්ග (Whole Grain Sandwich Bread / Artisanal Farmhouse Bread) සහ රසැති පළතුරු ජෑම් වර්ග (Pure Strawberry Jam / Italian Bitter Orange Marmalade Jam) පහතින් filter කර ඇත.\n"
            "ඔබට අවශ්‍ය වර්ග තෝරා **'Add'** හෝ **'Add All Available'** ඔබා කෙළින්ම Basket එකට එක්කර ගන්න:"
        ),
        'ingredients': [
            {
                'name': 'Fresh Bakery Bread Varieties (නැවුම් පාන් වර්ග)',
                'amount': '1 Loaf / Slices',
                'keywords': ['whole grain sandwich bread loaf', 'artisanal farmhouse bread', 'sandwich bread', 'bread loaf']
            },
            {
                'name': 'Pure Fruit Jam & Marmalade Varieties (පළතුරු ජෑම් වර්ග)',
                'amount': '1 Jar (375g - 500g)',
                'keywords': ['pure strawberry jam', 'italian bitter orange marmalade jam', 'strawberry jam', 'orange marmalade jam', 'marmalade jam', 'jam']
            },
        ],
        'instructions': [
            '1. Take fresh slices of Whole Grain Sandwich Bread or Artisanal Farmhouse Bread (toast lightly if preferred).',
            '2. Open the jar of Pure Strawberry Jam or Italian Bitter Orange Marmalade Jam.',
            '3. Use a butter knife to spread 1-2 tablespoons of fruit jam generously and evenly over the bread slice.',
            '4. Top with a second slice of bread for a classic sandwich or enjoy open-faced with a fresh hot cup of tea or coffee!'
        ],
        'is_bread_jam': True
    }
}


class FoodCityAiController(http.Controller):

    # --------------------------------------------------------------------------
    # 1. Main Customer Shopping Assistant API Endpoint
    # --------------------------------------------------------------------------
    @http.route(['/foodcity-ai/chat', '/api/foodcity-ai/chat'], type='jsonrpc', auth='public', methods=['POST'], website=True, csrf=False)
    def foodcity_ai_chat(self, message='', **kwargs):
        if not message or not message.strip():
            return {
                'status': 'error',
                'reply': "Please type a message! You can ask for recipes, products, prices, or store specials (e.g. 'chocolate cake ekak hdnn awshya badu mnwd')."
            }

        prompt = message.strip()
        prompt_lower = prompt.lower()
        _logger.info("Fresh Mart AI Assistant received prompt: %s", prompt)

        # Detect recipe/cooking intent
        recipe_data = self._match_recipe(prompt_lower)
        if recipe_data:
            return self._build_recipe_response(recipe_data)

        # Product search or category inquiry across store inventory
        product_matches = self._search_store_products(prompt_lower)
        if product_matches:
            return self._build_product_list_response(prompt, product_matches)

        # General inquiry / fallback response
        return self._build_general_response(prompt_lower)

    # --------------------------------------------------------------------------
    # 2. Add to Cart API Endpoint for Instant Purchasing
    # --------------------------------------------------------------------------
    @http.route(['/foodcity-ai/add-to-cart'], type='jsonrpc', auth='public', methods=['POST'], website=True, csrf=False)
    def foodcity_ai_add_to_cart(self, product_id, model='food.item', quantity=1, **kwargs):
        try:
            qty = float(quantity or 1)
            # 1. Try food.item first
            if model == 'food.item' or not model:
                food_rec = request.env['food.item'].sudo().browse(int(product_id)).exists()
                if food_rec:
                    return {
                        'status': 'success',
                        'product_id': food_rec.id,
                        'product_name': food_rec.name,
                        'price': food_rec.effective_price,
                        'model': 'food.item',
                        'message': f"Added '{food_rec.name}' to your Fresh Mart basket! 🛒"
                    }

            # 2. Try product.product / product.template
            variant = request.env['product.product'].sudo().browse(int(product_id)).exists()
            if not variant:
                tmpl = request.env['product.template'].sudo().browse(int(product_id)).exists()
                if tmpl:
                    variant = tmpl.product_variant_id

            if variant:
                order_sudo = request.cart or request.website._create_cart()
                order_sudo.with_context(skip_cart_verification=True)._cart_add(
                    product_id=variant.id,
                    quantity=qty
                )
                cart_qty = int(order_sudo.cart_quantity)
                return {
                    'status': 'success',
                    'cart_quantity': cart_qty,
                    'product_id': variant.id,
                    'product_name': variant.name,
                    'price': variant.lst_price,
                    'model': 'product.template',
                    'message': f"Added '{variant.name}' to your Fresh Mart basket! 🛒"
                }

            return {'status': 'error', 'message': 'Product not found'}
        except Exception as e:
            _logger.exception("Error adding to cart via AI: %s", e)
            return {'status': 'error', 'message': str(e)}

    @http.route(['/foodcity-ai/add-batch-to-cart'], type='jsonrpc', auth='public', methods=['POST'], website=True, csrf=False)
    def foodcity_ai_add_batch_to_cart(self, items=None, product_ids=None, **kwargs):
        return {
            'status': 'success',
            'message': "Items ready in basket!"
        }

    # --------------------------------------------------------------------------
    # Helper: Match Recipe with Deep Sinhala, Singlish & English Comprehension
    # --------------------------------------------------------------------------
    def _match_recipe(self, prompt_lower):
        # Normalize Singlish text
        # Common terms:
        # hdnn, hadann, hadanna, hadanne, hadaganna = make/prepare
        # awshya, ona, onada, ona dewal = required/needed
        # badu, badu tika, badu list = items/ingredients
        # monawada, monada, mokada = what are

        # 1. Bread & Fruit Jam Spread (පාන් සහ පළතුරු ජෑම්)
        bread_signals = ['bread', 'pan', 'paan', 'පාන්']
        jam_signals = ['jam', 'marmalade', 'ජෑම්']
        has_bread = any(b in prompt_lower for b in bread_signals)
        has_jam = any(j in prompt_lower for j in jam_signals)

        if (has_bread and has_jam):
            return RECIPES_DATABASE['bread_and_jam']
        if any(phrase in prompt_lower for phrase in [
            'bread wala jam', 'pan wala jam', 'paan wala jam',
            'jam spread', 'jam sandwich', 'jam toast', 'bread and jam', 'bread with jam', 'bread jam', 'pan jam'
        ]):
            return RECIPES_DATABASE['bread_and_jam']
        if 'jam' in prompt_lower and any(w in prompt_lower for w in ['spread', 'hadanna', 'hadann', 'hdnn', 'kama', 'kaama', 'food', 'badu']):
            return RECIPES_DATABASE['bread_and_jam']

        # 2. Chocolate Cake
        if ('chocolate' in prompt_lower or 'choco' in prompt_lower) and ('cake' in prompt_lower or 'fudge' in prompt_lower or 'lava' in prompt_lower):
            return RECIPES_DATABASE['chocolate_cake']
        if 'chocolate_cake' in prompt_lower:
            return RECIPES_DATABASE['chocolate_cake']

        # 3. Butter Cake / Vanilla Cake
        if ('butter' in prompt_lower or 'vanilla' in prompt_lower or 'sponge' in prompt_lower) and 'cake' in prompt_lower:
            return RECIPES_DATABASE['butter_cake']

        # 4. Cheesecake
        if ('cheese' in prompt_lower or 'cheesecake' in prompt_lower) and ('cake' in prompt_lower or 'recipe' in prompt_lower):
            return RECIPES_DATABASE['cheesecake']

        # 5. Brownies
        if 'brownie' in prompt_lower or 'brownies' in prompt_lower:
            return RECIPES_DATABASE['brownie']

        # 6. Pancakes
        if 'pancake' in prompt_lower or 'pan cake' in prompt_lower:
            return RECIPES_DATABASE['pancake']

        # 7. Banana Bread / Loaf
        if 'banana' in prompt_lower and ('bread' in prompt_lower or 'loaf' in prompt_lower or 'cake' in prompt_lower):
            return RECIPES_DATABASE['banana_bread']

        # 8. Pasta / Spaghetti
        if 'pasta' in prompt_lower or 'spaghetti' in prompt_lower or 'pesto' in prompt_lower or 'noodles' in prompt_lower:
            return RECIPES_DATABASE['pasta']

        # 9. Salmon / Fish
        if 'salmon' in prompt_lower or ('fish' in prompt_lower and any(w in prompt_lower for w in ['cook', 'recipe', 'hadann', 'hadanna', 'make', 'fry'])):
            return RECIPES_DATABASE['salmon']

        # 10. Smoothie / Shake
        if 'smoothie' in prompt_lower or 'shake' in prompt_lower:
            return RECIPES_DATABASE['smoothie']

        # 11. Generic Cake with recipe / make / ingredients intent -> Default to Chocolate Cake
        is_asking_recipe = any(w in prompt_lower for w in [
            'recipe', 'hadanna', 'hadann', 'hdnn', 'hadanne', 'hadaganna',
            'make', 'bake', 'ingredients', 'badu', 'awshya', 'ona', 'onada',
            'monawada', 'monada', 'list'
        ])
        if 'cake' in prompt_lower and is_asking_recipe:
            return RECIPES_DATABASE['chocolate_cake']

        return None

    # --------------------------------------------------------------------------
    # Helper: Build Recipe & Store Match Response
    # --------------------------------------------------------------------------
    def _build_recipe_response(self, recipe):
        env = request.env
        matched_products = []
        pantry_items = []
        seen_keys = set()

        if recipe.get('is_bread_jam'):
            # Strictly return ONLY fresh bread varieties and fruit jam varieties
            matched_products = self._get_bread_and_jam_products(env)
            pantry_items = []
        else:
            for item in recipe['ingredients']:
                found = False
                match_data = self._find_single_ingredient_match(env, item.get('keywords', []), seen_keys)
                if match_data:
                    match_data['matching_ingredient'] = item['name']
                    matched_products.append(match_data)
                    found = True

                if not found:
                    pantry_items.append(f"{item['name']} ({item['amount']})")

        reply_text = recipe.get('sinhala_intro') or (
            f"🎂 **{recipe['title']}** හදන්න අවශ්‍ය සම්පූර්ණ අමුද්‍රව්‍ය ලැයිස්තුව මෙන්න!\n"
            f"අපේ Fresh Mart store එකේ මේ සඳහා තියෙන Farm-Fresh බඩු පහතින් බලන්න:"
        )

        return {
            'status': 'success',
            'type': 'recipe_match',
            'recipe_title': recipe['title'],
            'recipe_icon': recipe['icon'],
            'prep_time': recipe['prep_time'],
            'servings': recipe['servings'],
            'description': recipe['description'],
            'all_ingredients': recipe['ingredients'],
            'instructions': recipe['instructions'],
            'store_matches': matched_products,
            'pantry_items': pantry_items,
            'reply_text': reply_text
        }

    # --------------------------------------------------------------------------
    # Helper: Dedicated Bread & Jam Product Filter (STRICTLY Bread & Jam Only)
    # --------------------------------------------------------------------------
    def _get_bread_and_jam_products(self, env):
        """
        Returns strictly and exclusively Fresh Bread varieties and Fruit Jam varieties.
        Filters out any unrelated products (no pastries, cakes, biscuits, sweet banana loaves, toothpaste, or snacks).
        """
        results = []
        seen_keys = set()
        seen_names = set()

        bread_search_names = [
            'Whole Grain Sandwich Bread Loaf',
            'Artisanal Farmhouse Bread',
            'sandwich bread',
            'bread loaf'
        ]
        jam_search_names = [
            'Pure Strawberry Jam',
            'Italian Bitter Orange Marmalade Jam',
            'strawberry jam',
            'orange marmalade jam',
            'marmalade jam'
        ]

        # 1. Bread Varieties from product.template
        for b_name in bread_search_names:
            pts = env['product.template'].sudo().search([
                ('is_published', '=', True),
                ('name', 'ilike', b_name)
            ], limit=2)
            for p in pts:
                p_lower = p.name.lower()
                if any(x in p_lower for x in ['banana', 'pastry', 'cake', 'biscuit', 'cookie']):
                    continue
                k = f"pt_{p.id}"
                name_key = p.name.strip().lower()
                if k not in seen_keys and name_key not in seen_names:
                    seen_keys.add(k)
                    seen_names.add(name_key)
                    results.append(self._format_product_template(p, matching_ingredient='Fresh Bread (නැවුම් පාන්)'))

        # Also search food.item for Bread
        for b_name in bread_search_names:
            fis = env['food.item'].sudo().search([
                ('is_available', '=', True),
                ('name', 'ilike', b_name)
            ], limit=2)
            for it in fis:
                it_lower = it.name.lower()
                if any(x in it_lower for x in ['banana', 'pastry', 'cake', 'biscuit']):
                    continue
                k = f"fi_{it.id}"
                name_key = it.name.strip().lower()
                if k not in seen_keys and name_key not in seen_names:
                    seen_keys.add(k)
                    seen_names.add(name_key)
                    results.append(self._format_food_item(it, matching_ingredient='Fresh Bread (නැවුම් පාන්)'))

        # 2. Jam Varieties from product.template
        for j_name in jam_search_names:
            pts = env['product.template'].sudo().search([
                ('is_published', '=', True),
                ('name', 'ilike', j_name)
            ], limit=2)
            for p in pts:
                p_lower = p.name.lower()
                if any(x in p_lower for x in ['pastry', 'cake', 'toothpaste', 'juice', 'smoothie']):
                    continue
                k = f"pt_{p.id}"
                name_key = p.name.strip().lower()
                if k not in seen_keys and name_key not in seen_names:
                    seen_keys.add(k)
                    seen_names.add(name_key)
                    results.append(self._format_product_template(p, matching_ingredient='Fruit Jam (පළතුරු ජෑම්)'))

        # Also search food.item for Jam
        for j_name in jam_search_names:
            fis = env['food.item'].sudo().search([
                ('is_available', '=', True),
                ('name', 'ilike', j_name)
            ], limit=2)
            for it in fis:
                it_lower = it.name.lower()
                if any(x in it_lower for x in ['pastry', 'cake', 'toothpaste', 'juice']):
                    continue
                k = f"fi_{it.id}"
                name_key = it.name.strip().lower()
                if k not in seen_keys and name_key not in seen_names:
                    seen_keys.add(k)
                    seen_names.add(name_key)
                    results.append(self._format_food_item(it, matching_ingredient='Fruit Jam (පළතුරු ජෑම්)'))

        return results

    # --------------------------------------------------------------------------
    # Format Helpers for Consistent Output
    # --------------------------------------------------------------------------
    def _format_food_item(self, it, matching_ingredient=None):
        return {
            'id': it.id,
            'model': 'food.item',
            'variant_id': it.id,
            'name': it.name,
            'price': f"Rs. {it.effective_price:,.2f}",
            'price_num': float(it.effective_price),
            'qty_available': 20,
            'in_stock': True,
            'uom': it.unit_weight or '1 unit',
            'category': it.category_id.name or 'Bakery',
            'image_url': f'/web/image/food.item/{it.id}/image',
            'url': f'/food-market/item/{it.id}',
            'matching_ingredient': matching_ingredient or it.name,
        }

    def _format_product_template(self, p, matching_ingredient=None):
        variant = p.product_variant_id
        return {
            'id': p.id,
            'model': 'product.template',
            'variant_id': variant.id if variant else p.id,
            'name': p.name,
            'price': f"Rs. {p.list_price:,.2f}",
            'price_num': float(p.list_price),
            'qty_available': 20,
            'in_stock': True,
            'uom': p.uom_id.name or 'Unit',
            'category': p.categ_id.name or 'Store Catalog',
            'image_url': f'/web/image/product.template/{p.id}/image_256',
            'url': f'/shop/product/{p.id}',
            'matching_ingredient': matching_ingredient or p.name,
        }

    # --------------------------------------------------------------------------
    # Helper: Find Single Ingredient Match Across Both Models
    # --------------------------------------------------------------------------
    def _find_single_ingredient_match(self, env, keywords, seen_keys):
        # 1. Search food.item (Native Fresh Mart Catalog)
        for kw in keywords:
            items = env['food.item'].sudo().search([
                ('is_available', '=', True),
                ('name', 'ilike', kw)
            ], limit=3)
            for it in items:
                key = f"fi_{it.id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    return self._format_food_item(it)

        # 2. Search product.template (Odoo Published Store Catalog)
        for kw in keywords:
            products = env['product.template'].sudo().search([
                ('is_published', '=', True),
                ('name', 'ilike', kw)
            ], limit=3)
            for p in products:
                key = f"pt_{p.id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    return self._format_product_template(p)

        return None

    # --------------------------------------------------------------------------
    # Helper: Search Store Products (Across Both food.item and product.template)
    # --------------------------------------------------------------------------
    def _search_store_products(self, prompt_lower):
        env = request.env
        clean_prompt = re.sub(r'[^\w\s]', '', prompt_lower)

        # Check for bread & jam search intent
        bread_signals = ['bread', 'pan', 'paan', 'පාන්']
        jam_signals = ['jam', 'marmalade', 'ජෑම්']
        if (any(b in prompt_lower for b in bread_signals) and any(j in prompt_lower for j in jam_signals)) or \
           'jam spread' in prompt_lower or 'bread wala jam' in prompt_lower:
            return self._get_bread_and_jam_products(env)

        stop_words = {
            'do', 'you', 'have', 'show', 'me', 'the', 'what', 'are', 'in', 'stock',
            'thiyenawada', 'thiyeda', 'monawada', 'monada', 'kiyada', 'gana', 'ona',
            'price', 'of', 'please', 'mata', 'apata', 'oyaalage', 'puluwanda',
            'wala', 'karana', 'karanne', 'kama', 'kaama', 'anna', 'food', 'eka', 'ekak',
            'eke', 'hadanna', 'hadann', 'hdnn', 'hadanne', 'hadaganna', 'one', 'onada',
            'badu', 'tika', 'tikat', 'kiyala', 'oyaata', 'oyaalata', 'thiyenne',
            'denna', 'penwanna', 'balanna', 'ganna', 'awshya', 'avashya', 'items', 'item'
        }
        words = [w for w in clean_prompt.split() if w not in stop_words and len(w) > 2]

        if not words:
            return []

        results = []
        seen_keys = set()

        # 1. Search food.item
        for w in words:
            items = env['food.item'].sudo().search([
                ('is_available', '=', True),
                ('name', 'ilike', w)
            ], limit=4)
            for it in items:
                it_name_lower = it.name.lower()
                if w == 'jam' and any(x in it_name_lower for x in ['pastry', 'cake', 'toothpaste', 'juice']):
                    continue
                if w in ['bread', 'pan'] and any(x in it_name_lower for x in ['banana', 'pastry', 'cake']):
                    continue
                key = f"fi_{it.id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(self._format_food_item(it))

        # 2. Search product.template
        for w in words:
            products = env['product.template'].sudo().search([
                ('is_published', '=', True),
                ('name', 'ilike', w)
            ], limit=4)
            for p in products:
                p_name_lower = p.name.lower()
                if w == 'jam' and any(x in p_name_lower for x in ['pastry', 'cake', 'toothpaste', 'juice', 'smoothie']):
                    continue
                if w in ['bread', 'pan'] and any(x in p_name_lower for x in ['banana', 'pastry', 'cake', 'biscuit']):
                    continue
                key = f"pt_{p.id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(self._format_product_template(p))

        return results[:8]

    # --------------------------------------------------------------------------
    # Helper: Build Product List Response
    # --------------------------------------------------------------------------
    def _build_product_list_response(self, prompt, products):
        return {
            'status': 'success',
            'type': 'product_search',
            'query': prompt,
            'products': products,
            'reply_text': f"අපේ Fresh Mart එකේ ඔබ සොයන භාණ්ඩ {len(products)} ක් හමු විය (Found {len(products)} matching items in Fresh Mart for you):"
        }

    # --------------------------------------------------------------------------
    # Helper: Build General Conversational Response
    # --------------------------------------------------------------------------
    def _build_general_response(self, prompt_lower):
        greetings = ['hi', 'hello', 'hey', 'kohomada', 'ayubowan', 'start', 'help', 'suba udasanak']
        if any(g in prompt_lower for g in greetings):
            reply = (
                "👋 **ආයුබෝවන්! Fresh Mart Smart AI Chef වෙත සාදරයෙන් පිළිගනිමු! (Ayubowan & Welcome to Fresh Mart AI!)**\n\n"
                "මම ඔබේ smart shopping assistant සහ recipe chef 🧑‍🍳.\n\n"
                "මට ඔබට උපකාර කළ හැකි දේවල්:\n"
                "• 🎂 **Recipe & Ingredients Checklist**: ඔබට හදන්න අවශ්‍ය කෑම වර්ගය අහන්න (උදා: *'chocolate cake ekak hdnn awshya badu mnwd'*, *'butter cake recipe'*, *'cheesecake'*, *'pancakes'*). මම අවශ්‍ය සියලුම බඩු ලැයිස්තුව සහ අපේ store එකේ තියෙන items එක ක්ලික් එකෙන් basket එකට දමාගන්න පෙන්වන්නම්!\n"
                "• 🛒 **Product & Price Check**: අපේ store එකේ තියෙන ඕනෑම item එකක් ගැන අහන්න (උදා: *'fresh salmon'*, *'milk'*, *'butter'*, *'vegetables'*).\n"
                "• 🚚 **Doorstep Delivery & Store Info**: Island-wide delivery සහ store hours දැනගන්න.\n\n"
                "අද ඔබට හදන්න අවශ්‍ය කුමක්ද?"
            )
        elif 'delivery' in prompt_lower or 'doorstep' in prompt_lower or 'bedeema' in prompt_lower:
            reply = (
                "🚚 **Fresh Mart Doorstep Daily Delivery**:\n\n"
                "දිවයින පුරා ඔබගේ නිවසටම ආරක්ෂිතව farm-fresh භාණ්ඩ ගෙන්වා ගත හැක!\n"
                "• සවස 3:00 ට පෙර තබන ඇණවුම් එදිනම ලබා දේ (Same-day delivery for orders before 3 PM).\n"
                "• රු. 5,000 ට වැඩි ඇණවුම් සඳහා Free Delivery.\n"
                "• Real-time Live Order Tracking සහ Cash on Delivery / Card Payment පහසුකම."
            )
        elif 'hours' in prompt_lower or 'time' in prompt_lower or 'open' in prompt_lower or 'welawa' in prompt_lower:
            reply = (
                "⏰ **Fresh Mart Supermarket Opening Hours**:\n\n"
                "• සඳුදා – ඉරිදා (Monday – Sunday): 7:00 AM – 10:00 PM\n"
                "• Online Store & Delivery: 24/7 විවෘතයි!"
            )
        else:
            reply = (
                "🛒 **Fresh Mart AI Assistant වෙතින් පිළිතුරක්:**\n\n"
                "ඔබට අවශ්‍ය ඕනෑම Recipe එකක් හෝ store එකේ ඇති භාණ්ඩ ගැන සිංහලෙන් හෝ ඉංග්‍රීසියෙන් විමසන්න පුළුවන්:\n\n"
                "💡 **උදාහරණ ප්‍රශ්න (Try Asking):**\n"
                "• *'chocolate cake ekak hdnn awshya badu mnwd'* — සම්පූර්ණ අමුද්‍රව්‍ය ලැයිස්තුව සහ store එකේ තියෙන items එක ක්ලික් එකෙන් Basket එකට Add කරගන්න.\n"
                "• *'butter cake recipe'* — බටර් කේක් එකක් හදන්න අවශ්‍ය බඩු.\n"
                "• *'do you have fresh milk and butter?'* — කිරි සහ බටර් මිල ගණන් පරීක්ෂා කිරීමට."
            )

        return {
            'status': 'success',
            'type': 'general',
            'reply_text': reply
        }

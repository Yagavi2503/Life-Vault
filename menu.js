'use strict';

// Enumerate combinations once. Order within a menu does not affect its cost.
function bestMenu(options, food, today, size = 3) {
  if (!Number.isInteger(size) || size < 1 || size > 3) throw new RangeError('Choose 1–3 meals');
  if (!options.length) return null;
  const target = Math.min(size, options.length);
  const expiring = new Set(food.filter(item => item.date === today).map(item => item.name));
  let best = null;
  let evaluated = 0;

  function search(start, chosen) {
    if (chosen.length === target) {
      evaluated++;
      const ingredients = new Set(chosen.flatMap(recipe => recipe.items));
      const useFirst = [...ingredients].filter(item => expiring.has(item)).sort();
      const shopping = [...new Set(chosen.flatMap(recipe => recipe.missing))].sort();
      const score = chosen.reduce((total, recipe) => total + recipe.score, 0);
      // Lexicographic objective keeps ratings from outweighing expiring items.
      if (!best || useFirst.length > best.useFirst.length ||
          (useFirst.length === best.useFirst.length &&
           (shopping.length < best.shopping.length ||
            (shopping.length === best.shopping.length && score > best.score)))) {
        best = {meals: chosen.map(recipe => recipe.name), useFirst, shopping, score};
      }
      return;
    }
    for (let i = start; i <= options.length - (target - chosen.length); i++) {
      search(i + 1, [...chosen, options[i]]);
    }
  }
  search(0, []);
  return {...best, evaluated};
}

if (typeof module !== 'undefined') module.exports = bestMenu;

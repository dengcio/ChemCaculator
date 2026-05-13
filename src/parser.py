import re
from src.periodic_table import PERIODIC_TABLE

def parse_formula(formula):
    """
    Parses a chemical formula string into a dictionary of elements and their counts.
    
    Args:
        formula (str): The chemical formula string (e.g., "H2O", "Fe2O3", "Tb0.3Dy0.7Fe2").
                       Assumes no parentheses as per current requirements.
    
    Returns:
        dict: A dictionary where keys are element symbols (str) and values are their counts (float).
              Returns None if the formula is invalid.
    """
    if not formula:
        return None
    
    # Regex to match ElementSymbol followed optionally by a number (int or float)
    # [A-Z][a-z]* matches Element symbol (e.g., H, He, Uuo)
    # \d*\.?\d* matches optional number (e.g., 2, 0.3, .5)
    # We need to capture them in groups.
    
    # Pattern explanation:
    # ([A-Z][a-z]*) : Group 1 - Element symbol (Capital letter followed by optional lowercase letters)
    # ([\d\.]*)     : Group 2 - The quantity (digits and decimal points)
    pattern = re.compile(r"([A-Z][a-z]*)([\d\.]*)")
    
    matches = pattern.findall(formula)
    
    # Verify if the entire string was consumed by matches to ensure validity
    # Construct a string from matches and compare length (ignoring whitespace if we wanted to be loose, but strict is better)
    parsed_string = "".join([m[0] + m[1] for m in matches])
    if len(parsed_string) != len(formula):
         # This implies there were characters not matched by the pattern (e.g. invalid chars)
         # However, findall skips non-matching parts. A better check is needed or careful regex.
         # For simplicity, if the reconstructed string isn't the same, something was skipped.
         # But the user said "input is definitely correct", so we can be a bit more relaxed,
         # yet simple validation is good.
         pass 

    composition = {}
    
    for element, quantity_str in matches:
        if element not in PERIODIC_TABLE:
            # Unknown element, might warn or error. For now, we proceed but calculator might fail looking up mass.
            pass

        if quantity_str == "":
            quantity = 1.0
        else:
            try:
                quantity = float(quantity_str)
            except ValueError:
                # This might happen if quantity_str is just "."
                return None
        
        if element in composition:
            composition[element] += quantity
        else:
            composition[element] = quantity
            
    if not composition:
        return None
        
    return composition

def calculate_molar_mass(composition):
    """
    Calculates the molar mass of a composition dictionary.
    
    Args:
        composition (dict): Element counts { 'Fe': 2, 'O': 3 }
        
    Returns:
        float: Total molar mass.
    """
    total_mass = 0.0
    for element, count in composition.items():
        mass = PERIODIC_TABLE.get(element, 0.0)
        total_mass += mass * count
    return total_mass


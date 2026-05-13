from src.periodic_table import get_atomic_mass
from src.parser import parse_formula, calculate_molar_mass

def calculate_elements_mode(target_formula, known_element, known_mass):
    """
    Mode 1: Element substance calculation.
    Given a target formula (e.g. Tb0.3Dy0.7Fe2) and a known mass of one element (e.g. Fe = 5g),
    calculate the required mass of all other elements in the formula.
    
    Args:
        target_formula (str): The chemical formula of the product.
        known_element (str): The symbol of the element with known mass.
        known_mass (float): The mass of the known element.
        
    Returns:
        dict: A dictionary of {element: required_mass} for all elements in the formula.
              Returns None if error.
    """
    composition = parse_formula(target_formula)
    if not composition:
        return None
        
    if known_element not in composition:
        return None
    
    # Calculate moles of the known element we are putting in
    # Moles of atom = Mass / Atomic Mass
    # But wait, logic is: 
    # The formula defines the Stoichiometric ratio.
    # For Tb0.3Dy0.7Fe2:
    # Ratio is Tb : Dy : Fe = 0.3 : 0.7 : 2
    # If we have 5g of Fe.
    # Moles of Fe = 5 / Mass(Fe)
    # Moles of formula units = Moles of Fe / 2
    # Required Moles of Tb = Moles of formula units * 0.3
    # Required Mass of Tb = Moles of Tb * Mass(Tb)
    
    known_atomic_mass = get_atomic_mass(known_element)
    if known_atomic_mass == 0:
        return None
        
    # Moles of the known element atoms provided
    moles_known_element = known_mass / known_atomic_mass
    
    # Moles of the "Formula Unit" (e.g. moles of the whole molecule/structure)
    # The count in composition is the stoichiometric coefficient for that element in one formula unit.
    stoich_coeff_known = composition[known_element]
    moles_formula_unit = moles_known_element / stoich_coeff_known
    
    results = {}
    for element, coeff in composition.items():
        element_atomic_mass = get_atomic_mass(element)
        required_moles = moles_formula_unit * coeff
        required_mass = required_moles * element_atomic_mass
        results[element] = required_mass
        
    return results

def recalculate_with_actual(target_formula, known_element, actual_mass):
    """
    Wrapper for calculate_elements_mode to be used for correction.
    Functionally identical to calculate_elements_mode but semantically distinct.
    
    Args:
        target_formula (str): The chemical formula.
        known_element (str): The element that was weighed (the 'mistake' or 'actual' one).
        actual_mass (float): The actual mass weighed.
        
    Returns:
        dict: {element: new_corrected_mass}
    """
    return calculate_elements_mode(target_formula, known_element, actual_mass)

def calculate_compounds_mode(target_formula, precursors, known_precursor_idx, known_mass):
    """
    Mode 2: Compound calculation.
    Given a target formula (e.g. BaFeS) and list of precursors (e.g. [BaS, Fe]),
    and one known precursor mass (e.g. Fe = 2g), calculate required mass of others.
    
    Note: The user instructions imply "The user inputs BaS and Fe... we calculate required BaS mass based on Fe mass".
    The problem simplifies to finding the molar ratio between precursors to form the target.
    However, simply listing precursors isn't enough if there are multiple ways to combine them or if the system is over/under-defined.
    
    Assumption based on user description:
    The precursors provided CAN form the target.
    We need to balance the equation: x*Precursor1 + y*Precursor2 + ... -> z*Target
    Since we are making a specific target, we can assume 1 mol of Target.
    So: x*P1 + y*P2 ... = 1*Target
    
    We need to solve for coefficients x, y, ... 
    This is a system of linear equations where variables are the coefficients of precursors.
    Equations are the element balances.
    
    Example: Target BaFeS. Precursors: BaS, Fe.
    BaS (x moles) + Fe (y moles) -> BaFeS (1 mol)
    
    Ba balance: x * 1 (from BaS) + y * 0 = 1 (from BaFeS) => x = 1
    S balance:  x * 1 (from BaS) + y * 0 = 1 (from BaFeS) => x = 1
    Fe balance: x * 0 + y * 1 (from Fe)  = 1 (from BaFeS) => y = 1
    
    So we need 1 mol BaS and 1 mol Fe for 1 mol BaFeS.
    
    If User gives Fe = 2g.
    Moles Fe = 2 / 55.845 = 0.0358 mol.
    Since y = 1 in the balanced eq, and we have 0.0358 mol actual,
    Scaling factor = Actual Moles / Balanced Coeff = 0.0358 / 1 = 0.0358.
    
    Required BaS Moles = Balanced Coeff (x) * Scaling factor = 1 * 0.0358 = 0.0358.
    Required BaS Mass = 0.0358 * MolarMass(BaS).
    
    Algorithm:
    1. Parse Target to get vector of elements: {Ba:1, Fe:1, S:1}
    2. Parse each Precursor: P1={Ba:1, S:1}, P2={Fe:1}
    3. Construct matrix A where rows are elements, cols are precursors.
    4. Construct vector B from Target composition.
    5. Solve A * X = B for X (coefficients).
    """
    
    # 1. Parse all
    target_comp = parse_formula(target_formula)
    if not target_comp:
        return None, "Invalid target formula"
    
    precursor_comps = []
    for p in precursors:
        comp = parse_formula(p)
        if not comp:
            return None, f"Invalid precursor formula: {p}"
        precursor_comps.append(comp)
        
    # 2. Identify all unique elements involved
    all_elements = set(target_comp.keys())
    for p_comp in precursor_comps:
        all_elements.update(p_comp.keys())
    all_elements = sorted(list(all_elements)) # Sort for consistent order
    
    # 3. Build Matrix A (rows=elements, cols=precursors) and Vector B (target)
    # A[i][j] = count of element i in precursor j
    # B[i] = count of element i in target
    
    num_elements = len(all_elements)
    num_precursors = len(precursors)
    
    # Using simple list of lists for matrix
    A = [[0.0] * num_precursors for _ in range(num_elements)]
    B = [0.0] * num_elements
    
    for row_idx, el in enumerate(all_elements):
        # Fill B
        B[row_idx] = target_comp.get(el, 0)
        # Fill A
        for col_idx, p_comp in enumerate(precursor_comps):
            A[row_idx][col_idx] = p_comp.get(el, 0)
            
    # 4. Solve for X (molar coefficients for precursors)
    # Since we cannot use numpy, we implement a simple least squares solver or Gaussian elimination.
    # Because the system might be overdetermined (more elements than precursors),
    # we use Normal Equations: (A^T * A) * X = A^T * B
    # This reduces it to a square matrix system of size (num_precursors x num_precursors).
    
    def transpose(mat):
        return [[mat[j][i] for j in range(len(mat))] for i in range(len(mat[0]))]

    def mat_mul(m1, m2):
        # m1 is RxC, m2 is CxK -> Result RxK
        r1 = len(m1)
        c1 = len(m1[0])
        r2 = len(m2)
        c2 = len(m2[0]) if isinstance(m2[0], list) else 0
        
        # Vector case for m2
        if c2 == 0:
            result = [0.0] * r1
            for i in range(r1):
                s = 0.0
                for j in range(c1):
                    s += m1[i][j] * m2[j]
                result[i] = s
            return result
            
        result = [[0.0] * c2 for _ in range(r1)]
        for i in range(r1):
            for k in range(c2):
                s = 0.0
                for j in range(c1):
                    s += m1[i][j] * m2[j][k]
                result[i][k] = s
        return result

    def solve_linear_system(matrix, rhs):
        # Gaussian elimination with partial pivoting
        n = len(matrix)
        # Augment matrix
        aug = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
        
        for i in range(n):
            # Pivot
            pivot_row = i
            for k in range(i + 1, n):
                if abs(aug[k][i]) > abs(aug[pivot_row][i]):
                    pivot_row = k
            aug[i], aug[pivot_row] = aug[pivot_row], aug[i]
            
            pivot = aug[i][i]
            if abs(pivot) < 1e-10:
                # Singular matrix or free variable.
                continue
                
            # Eliminate
            for k in range(i + 1, n):
                factor = aug[k][i] / pivot
                for j in range(i, n + 1):
                    aug[k][j] -= factor * aug[i][j]
                    
        # Back substitution
        x = [0.0] * n
        for i in range(n - 1, -1, -1):
            if abs(aug[i][i]) > 1e-10:
                s = sum(aug[i][j] * x[j] for j in range(i + 1, n))
                x[i] = (aug[i][n] - s) / aug[i][i]
            else:
                x[i] = 0 # Undetermined, assume 0 or handle error
                
        return x

    # Calculate Normal Equations
    # A_T * A * X = A_T * B
    A_T = transpose(A)
    ATA = mat_mul(A_T, A) # Square matrix (num_precursors x num_precursors)
    ATB = mat_mul(A_T, B) # Vector (num_precursors)
    
    X = solve_linear_system(ATA, ATB)
    
    # X contains the moles of each precursor required to make 1 mol of Target
    # Verify non-negative (within tolerance)
    if any(val < -1e-5 for val in X):
         return None, "Solution requires negative amounts (chemically invalid combination?)"
    
    # 5. Scale based on known mass
    # Identify known precursor index
    if known_precursor_idx < 0 or known_precursor_idx >= num_precursors:
        return None, "Invalid known precursor index"
        
    known_precursor_formula = precursors[known_precursor_idx]
    known_precursor_molar_coeff = X[known_precursor_idx] # Moles needed for 1 mol target
    
    # Calculate Molar Mass of known precursor
    known_p_comp = precursor_comps[known_precursor_idx]
    known_p_mm = calculate_molar_mass(known_p_comp)
    
    if known_p_mm == 0:
         return None, "Known precursor has 0 molar mass"
         
    # Current Moles of known precursor = Given Mass / Molar Mass
    current_moles_known = known_mass / known_p_mm
    
    # Scaling Factor = Current Moles / Theoretical Moles for 1 Unit Target
    # If coeff is 0, this precursor isn't needed, but user said they put it in?
    if abs(known_precursor_molar_coeff) < 1e-10:
        # If user provides a mass for something not needed... 
        # But mathematically if coeff is 0, we can't scale others based on it.
        return None, "The selected precursor is not required for this target composition (coeff=0)."
        
    scale = current_moles_known / known_precursor_molar_coeff
    
    results = {}
    for i, p_formula in enumerate(precursors):
        if i == known_precursor_idx:
            results[p_formula] = known_mass
        else:
            p_molar_coeff = X[i]
            p_comp = precursor_comps[i]
            p_mm = calculate_molar_mass(p_comp)
            
            # Required Moles = Theoretical Coeff * Scale
            req_moles = p_molar_coeff * scale
            req_mass = req_moles * p_mm
            results[p_formula] = req_mass
            
    return results, None

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
from src.parser import parse_formula, calculate_molar_mass
from src.calculator import calculate_elements_mode, calculate_compounds_mode, recalculate_with_actual
from src import csv_export


class CompoundCalculatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("化合物计算器 Compound Calculator")
        self.root.geometry("600x500")
        
        # Create Notebook (Tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
        
        # Tab 1: Element Mode
        self.tab1 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab1, text='元素单质计算 (Element Mode)')
        self.setup_element_mode(self.tab1)
        
        # Tab 2: Compound Mode
        self.tab2 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab2, text='含化合物计算 (Compound Mode)')
        self.setup_compound_mode(self.tab2)
        
    def setup_element_mode(self, parent):
        # Input Frame
        input_frame = ttk.Frame(parent)
        input_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(input_frame, text="目标化学式 (Target Formula):").pack(side='left')
        self.elem_formula_var = tk.StringVar()
        self.elem_formula_entry = ttk.Entry(input_frame, textvariable=self.elem_formula_var)
        self.elem_formula_entry.pack(side='left', padx=5, expand=True, fill='x')
        self.elem_formula_entry.bind('<Return>', self.on_elem_formula_change)
        
        ttk.Button(input_frame, text="生成列表 (Generate)", command=self.on_elem_formula_change).pack(side='left')
        
        # Dynamic Inputs Frame
        self.elem_inputs_frame = ttk.LabelFrame(parent, text="元素质量输入 (Mass Inputs)")
        self.elem_inputs_frame.pack(fill='x', padx=10, pady=5)
        
        # Total Mass Label
        self.elem_total_mass_var = tk.StringVar(value="合成总质量 (Total Mass): 0.0000 g")
        ttk.Label(self.elem_inputs_frame, textvariable=self.elem_total_mass_var, font=('Arial', 10, 'bold')).pack(pady=5)

        self.elem_entries = {} # Stores {element: EntryWidget}
        
        # Correction Frame
        self.setup_correction_ui(parent)
        
        # Export Frame
        self.setup_export_ui(parent)

    def setup_correction_ui(self, parent):
        self.correction_frame = ttk.LabelFrame(parent, text="修正功能 (Correction)")
        self.correction_frame.pack(fill='x', padx=10, pady=5)
        
        f = ttk.Frame(self.correction_frame)
        f.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(f, text="基准元素 (Base Element):").pack(side='left')
        self.corr_element_var = tk.StringVar()
        self.corr_element_cb = ttk.Combobox(f, textvariable=self.corr_element_var, width=5)
        self.corr_element_cb.pack(side='left', padx=5)
        
        ttk.Label(f, text="实际称量质量 (Actual Mass):").pack(side='left')
        self.corr_actual_mass_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.corr_actual_mass_var, width=10).pack(side='left', padx=5)
        
        ttk.Button(f, text="应用修正 (Apply)", command=self.apply_correction).pack(side='left', padx=5)

    def setup_export_ui(self, parent):
        self.export_frame = ttk.LabelFrame(parent, text="导出结果 (Export to CSV)")
        self.export_frame.pack(fill='x', padx=10, pady=5)
        
        f = ttk.Frame(self.export_frame)
        f.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(f, text="编号 (Num):").pack(side='left')
        self.exp_num_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.exp_num_var, width=10).pack(side='left', padx=5)
        
        ttk.Label(f, text="日期 (Date):").pack(side='left')
        self.exp_date_var = tk.StringVar(value=datetime.date.today().strftime("%Y/%m/%d"))
        ttk.Entry(f, textvariable=self.exp_date_var, width=12).pack(side='left', padx=5)
        
        ttk.Label(f, text="备注 (Note):").pack(side='left')
        self.exp_note_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.exp_note_var, width=15).pack(side='left', padx=5)
        
        ttk.Button(f, text="导出 (Export)", command=self.export_to_csv).pack(side='left', padx=5)
        
    def on_elem_formula_change(self, event=None):
        formula = self.elem_formula_var.get().strip()
        if not formula:
            return
            
        composition = parse_formula(formula)
        if not composition:
            messagebox.showerror("Error", "无法解析化学式 (Invalid Formula)")
            return
            
        # Clear old widgets
        # Note: First child is the Total Mass Label, we should keep it or re-create it.
        # Better to just destroy children in the grid (rows > 0) or frame used for grid.
        # For simplicity, let's create a sub-frame for the grid to separate it from the total mass label.
        # But since we packed the label and then grid... let's just clear all and re-add the label.
        for widget in self.elem_inputs_frame.winfo_children():
            widget.destroy()
            
        self.elem_total_mass_var = tk.StringVar(value="合成总质量 (Total Mass): 0.0000 g")
        ttk.Label(self.elem_inputs_frame, textvariable=self.elem_total_mass_var, font=('Arial', 10, 'bold')).pack(pady=5)
            
        self.elem_entries = {}
        self.elem_diff_vars = {}
        
        # Grid container
        grid_container = ttk.Frame(self.elem_inputs_frame)
        grid_container.pack(fill='x', padx=5, pady=5)
        
        # Update Correction Combobox
        elements = list(composition.keys())
        self.corr_element_cb['values'] = elements
        if elements:
            self.corr_element_cb.current(0)
        
        # Create header
        ttk.Label(grid_container, text="元素 (Element)").grid(row=0, column=0, padx=5, pady=5)
        ttk.Label(grid_container, text="质量 (Mass g)").grid(row=0, column=1, padx=5, pady=5)
        ttk.Label(grid_container, text="增减 (Diff)").grid(row=0, column=2, padx=5, pady=5)
        ttk.Label(grid_container, text="操作 (Action)").grid(row=0, column=3, padx=5, pady=5)
        
        # Create rows
        for i, element in enumerate(elements):
            row = i + 1
            ttk.Label(grid_container, text=element).grid(row=row, column=0, padx=5, pady=5)
            
            entry_var = tk.StringVar()
            entry = ttk.Entry(grid_container, textvariable=entry_var)
            entry.grid(row=row, column=1, padx=5, pady=5)
            self.elem_entries[element] = entry_var
            
            diff_var = tk.StringVar()
            ttk.Label(grid_container, textvariable=diff_var, foreground='blue').grid(row=row, column=2, padx=5, pady=5)
            self.elem_diff_vars[element] = diff_var
            
            # Button to trigger calculation based on this element
            btn = ttk.Button(grid_container, text="以此计算 (Calc)", 
                             command=lambda e=element: self.calculate_elements(e))
            btn.grid(row=row, column=3, padx=5, pady=5)
            
    def calculate_elements(self, known_element):
        try:
            mass_str = self.elem_entries[known_element].get()
            mass = float(mass_str)
        except ValueError:
            messagebox.showerror("Error", f"请输入 {known_element} 的有效数值")
            return
            
        formula = self.elem_formula_var.get()
        results = calculate_elements_mode(formula, known_element, mass)
        
        # Clear diffs
        for v in self.elem_diff_vars.values():
            v.set("")

        if results:
            for el, req_mass in results.items():
                if el in self.elem_entries:
                    self.elem_entries[el].set(f"{req_mass:.4f}")
            
            # Save state for export/correction reference
            self.last_calculation = {
                "formula": formula,
                "base_element": known_element,
                "base_mass": mass,
                "results": results,
                "correction": None
            }
            # Pre-fill correction
            self.corr_element_var.set(known_element)
            self.corr_actual_mass_var.set(f"{mass:.4f}")
            
            # Update Total Mass
            total_mass = sum(results.values())
            self.elem_total_mass_var.set(f"合成总质量 (Total Mass): {total_mass:.4f} g")
        else:
            messagebox.showerror("Error", "计算失败 (Calculation Failed)")

    def apply_correction(self):
        if not hasattr(self, 'last_calculation') or not self.last_calculation:
            messagebox.showerror("Error", "请先进行一次计算 (Please calculate first)")
            return
            
        base_element = self.corr_element_var.get()
        try:
            actual_mass = float(self.corr_actual_mass_var.get())
        except ValueError:
            messagebox.showerror("Error", "请输入有效的实际质量")
            return
            
        formula = self.last_calculation['formula']
        results = recalculate_with_actual(formula, base_element, actual_mass)
        
        old_results = self.last_calculation['results']
        
        if results:
            # Update UI
            for el, req_mass in results.items():
                if el in self.elem_entries:
                    self.elem_entries[el].set(f"{req_mass:.4f}")
                
                # Calculate difference
                if el in self.elem_diff_vars:
                    old_mass = old_results.get(el, 0.0)
                    diff = req_mass - old_mass
                    # For display, if it's small enough, consider 0
                    if abs(diff) < 1e-6:
                        self.elem_diff_vars[el].set("-")
                    else:
                        sign = "+" if diff > 0 else ""
                        self.elem_diff_vars[el].set(f"{sign}{diff:.4f}")
            
            # Update state
            self.last_calculation['correction'] = {
                "base_element": base_element,
                "actual_mass": actual_mass,
                "results": results
            }
            
            # Update Total Mass
            total_mass = sum(results.values())
            self.elem_total_mass_var.set(f"合成总质量 (Total Mass): {total_mass:.4f} g")
            
            messagebox.showinfo("Success", f"已按 {base_element}={actual_mass}g 修正其他元素质量")
        else:
            messagebox.showerror("Error", "修正计算失败")

    def export_to_csv(self):
        if not hasattr(self, 'last_calculation') or not self.last_calculation:
            messagebox.showerror("Error", "没有可导出的计算结果")
            return

        formula = self.last_calculation['formula']
        comp = parse_formula(formula)
        # Note: We don't use molar_mass of the target here anymore for the rows
        
        # Determine which set of results to use
        correction = self.last_calculation.get('correction')
        if correction:
            current_results = correction['results']
            note_prefix = f"[修正] 基准:{correction['base_element']} 实际:{correction['actual_mass']}g"
        else:
            current_results = self.last_calculation['results']
            note_prefix = "[原始计算]"
            
        # Build records
        records = []
        total_mass = sum(current_results.values())
        
        user_note = self.exp_note_var.get()
        full_note = f"{note_prefix} {user_note}" if user_note else note_prefix
        
        for element, mass in current_results.items():
            theoretical = self.last_calculation['results'].get(element, 0.0)
            
            # Calculate atomic mass of the element (component)
            # parse_formula returns a dict like {'Fe': 1.0}
            # calculate_molar_mass calculates mass for that composition
            elem_comp = parse_formula(element)
            elem_molar_mass = calculate_molar_mass(elem_comp)
            
            record = {
                "Num": self.exp_num_var.get(),
                "Date": self.exp_date_var.get(),
                "Compound": formula,
                "Component": element,
                "目标称量质量": f"{theoretical:.4f}",
                "合成总质量": f"{total_mass:.4f}",
                "Note": full_note,
                "相对摩尔质量": f"{elem_molar_mass:.4f}"
            }
            
            if correction:
                diff = mass - theoretical
                record["最终称量质量"] = f"{mass:.4f}"
                
                # Correction Mass should be the Diff value (Signed)
                if abs(diff) < 1e-6:
                     record["修正质量"] = "0"
                else:
                     record["修正质量"] = f"{diff:+.4f}"
                
                # Actual Mass should be filled for all
                # For base element, it matches input actual mass (which equals 'mass' variable here)
                # For others, it matches the calculated 'mass' which is the new target.
                record["实际称量质量"] = f"{mass:.4f}"
                record["称量误差"] = f"{diff:.4f}"
            else:
                record["最终称量质量"] = f"{mass:.4f}"
                record["目标称量质量"] = f"{mass:.4f}"
                record["修正质量"] = "0" # No correction
                
                # Even without correction, fill Actual Mass with Target/Final for record completeness
                record["实际称量质量"] = f"{mass:.4f}"
                record["称量误差"] = "0.0000"
                
            records.append(record)
            
        success = csv_export.append_records("ins_.csv", records)
        if success:
            messagebox.showinfo("Success", "已导出到 ins_.csv")
        else:
            messagebox.showerror("Error", "导出失败")

    def setup_compound_mode(self, parent):
        # Top: Target Formula
        top_frame = ttk.Frame(parent)
        top_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(top_frame, text="目标产物 (Target):").pack(side='left')
        self.comp_target_var = tk.StringVar()
        ttk.Entry(top_frame, textvariable=self.comp_target_var).pack(side='left', padx=5, expand=True, fill='x')
        
        # Middle: Precursor List Management
        mid_frame = ttk.LabelFrame(parent, text="原料列表 (Precursors)")
        mid_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Listbox to show added precursors
        self.precursor_listbox = tk.Listbox(mid_frame, height=5)
        self.precursor_listbox.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        btn_frame = ttk.Frame(mid_frame)
        btn_frame.pack(side='right', fill='y', padx=5, pady=5)
        
        self.new_precursor_var = tk.StringVar()
        ttk.Entry(btn_frame, textvariable=self.new_precursor_var, width=10).pack(pady=5)
        ttk.Button(btn_frame, text="添加 (Add)", command=self.add_precursor).pack(pady=2)
        ttk.Button(btn_frame, text="删除 (Del)", command=self.del_precursor).pack(pady=2)
        ttk.Button(btn_frame, text="清空 (Clear)", command=self.clear_precursors).pack(pady=2)
        
        # Bottom: Calculation Inputs (Dynamic)
        self.comp_calc_frame = ttk.LabelFrame(parent, text="计算 (Calculation)")
        self.comp_calc_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Total Mass Label
        self.comp_total_mass_var = tk.StringVar(value="合成总质量 (Total Mass): 0.0000 g")
        ttk.Label(self.comp_calc_frame, textvariable=self.comp_total_mass_var, font=('Arial', 10, 'bold')).pack(pady=5)
        
        # Correction Frame
        self.setup_compound_correction_ui(parent)

        # Export Frame
        self.setup_compound_export_ui(parent)

        # Initial refresh
        self.refresh_compound_calc_ui()
        
    def setup_compound_export_ui(self, parent):
        self.comp_export_frame = ttk.LabelFrame(parent, text="导出结果 (Export to CSV)")
        self.comp_export_frame.pack(fill='x', padx=10, pady=5)
        
        f = ttk.Frame(self.comp_export_frame)
        f.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(f, text="编号 (Num):").pack(side='left')
        self.comp_exp_num_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.comp_exp_num_var, width=10).pack(side='left', padx=5)
        
        ttk.Label(f, text="日期 (Date):").pack(side='left')
        self.comp_exp_date_var = tk.StringVar(value=datetime.date.today().strftime("%Y/%m/%d"))
        ttk.Entry(f, textvariable=self.comp_exp_date_var, width=12).pack(side='left', padx=5)
        
        ttk.Label(f, text="备注 (Note):").pack(side='left')
        self.comp_exp_note_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.comp_exp_note_var, width=15).pack(side='left', padx=5)
        
        ttk.Button(f, text="导出 (Export)", command=self.export_compound_to_csv).pack(side='left', padx=5)

    def export_compound_to_csv(self):
        if not hasattr(self, 'last_compound_calculation') or not self.last_compound_calculation:
            messagebox.showerror("Error", "没有可导出的计算结果")
            return

        target = self.last_compound_calculation['target']
        # Note: We don't use molar_mass of the target here anymore for the rows
        
        # Determine which set of results to use
        correction = self.last_compound_calculation.get('correction')
        if correction:
            current_results = correction['results']
            note_prefix = f"[修正] 基准:{correction['base_precursor']} 实际:{correction['actual_mass']}g"
        else:
            current_results = self.last_compound_calculation['results']
            note_prefix = "[原始计算]"
            
        # Build records
        records = []
        total_mass = sum(current_results.values())
        
        user_note = self.comp_exp_note_var.get()
        full_note = f"{note_prefix} {user_note}" if user_note else note_prefix
        
        precursors = self.last_compound_calculation['precursors']
        
        for precursor in precursors:
            mass = current_results.get(precursor, 0.0)
            theoretical = self.last_compound_calculation['results'].get(precursor, 0.0)
            
            # Calculate molar mass of the precursor component
            prec_comp = parse_formula(precursor)
            prec_molar_mass = calculate_molar_mass(prec_comp)
            
            record = {
                "Num": self.comp_exp_num_var.get(),
                "Date": self.comp_exp_date_var.get(),
                "Compound": target,
                "Component": precursor,
                "目标称量质量": f"{theoretical:.4f}",
                "合成总质量": f"{total_mass:.4f}",
                "Note": full_note,
                "相对摩尔质量": f"{prec_molar_mass:.4f}"
            }
            
            if correction:
                diff = mass - theoretical
                record["最终称量质量"] = f"{mass:.4f}"
                
                # Correction Mass should be the Diff value (Signed)
                if abs(diff) < 1e-6:
                     record["修正质量"] = "0"
                else:
                     record["修正质量"] = f"{diff:+.4f}"
                
                # Actual Mass should be filled for all
                record["实际称量质量"] = f"{mass:.4f}"
                record["称量误差"] = f"{diff:.4f}"
            else:
                record["最终称量质量"] = f"{mass:.4f}"
                record["目标称量质量"] = f"{mass:.4f}"
                record["修正质量"] = "0"
                
                # Even without correction, fill Actual Mass with Target/Final for record completeness
                record["实际称量质量"] = f"{mass:.4f}"
                record["称量误差"] = "0.0000"
                
            records.append(record)
            
        success = csv_export.append_records("ins_.csv", records)
        if success:
            messagebox.showinfo("Success", "已导出到 ins_.csv")
        else:
            messagebox.showerror("Error", "导出失败")

    def setup_compound_correction_ui(self, parent):
        self.comp_correction_frame = ttk.LabelFrame(parent, text="修正功能 (Correction)")
        self.comp_correction_frame.pack(fill='x', padx=10, pady=5)
        
        f = ttk.Frame(self.comp_correction_frame)
        f.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(f, text="基准原料 (Base Precursor):").pack(side='left')
        self.comp_corr_var = tk.StringVar()
        self.comp_corr_cb = ttk.Combobox(f, textvariable=self.comp_corr_var, width=10)
        self.comp_corr_cb.pack(side='left', padx=5)
        
        ttk.Label(f, text="实际称量质量 (Actual Mass):").pack(side='left')
        self.comp_corr_mass_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.comp_corr_mass_var, width=10).pack(side='left', padx=5)
        
        ttk.Button(f, text="应用修正 (Apply)", command=self.apply_compound_correction).pack(side='left', padx=5)

    def apply_compound_correction(self):
        if not hasattr(self, 'last_compound_calculation') or not self.last_compound_calculation:
            messagebox.showerror("Error", "请先进行一次计算 (Please calculate first)")
            return
            
        base_precursor = self.comp_corr_var.get()
        try:
            actual_mass = float(self.comp_corr_mass_var.get())
        except ValueError:
            messagebox.showerror("Error", "请输入有效的实际质量")
            return
            
        # Find index of base_precursor
        precursors = self.last_compound_calculation['precursors']
        if base_precursor not in precursors:
             messagebox.showerror("Error", "基准原料不在列表中")
             return
             
        idx = precursors.index(base_precursor)
        target = self.last_compound_calculation['target']
        
        results, error_msg = calculate_compounds_mode(target, precursors, idx, actual_mass)
        
        old_results = self.last_compound_calculation['results']
        
        if error_msg:
            messagebox.showerror("Error", error_msg)
        elif results:
             for i, p in enumerate(precursors):
                val = results.get(p, 0.0)
                # Update entries
                if i < len(self.comp_entries):
                     self.comp_entries[i].set(f"{val:.4f}")
                     
                # Update diff
                if i < len(self.comp_diff_vars):
                    old_mass = old_results.get(p, 0.0)
                    diff = val - old_mass
                    if abs(diff) < 1e-6:
                        self.comp_diff_vars[i].set("-")
                    else:
                        sign = "+" if diff > 0 else ""
                        self.comp_diff_vars[i].set(f"{sign}{diff:.4f}")
                     
             # Update state
             self.last_compound_calculation['correction'] = {
                 "base_precursor": base_precursor,
                 "actual_mass": actual_mass,
                 "results": results
             }
             
             # Update Total Mass
             total_mass = sum(results.values())
             self.comp_total_mass_var.set(f"合成总质量 (Total Mass): {total_mass:.4f} g")
             
             messagebox.showinfo("Success", f"已按 {base_precursor}={actual_mass}g 修正其他原料质量")

    def add_precursor(self):
        p = self.new_precursor_var.get().strip()
        if p:
            if parse_formula(p):
                self.precursor_listbox.insert(tk.END, p)
                self.new_precursor_var.set("")
                self.refresh_compound_calc_ui()
            else:
                messagebox.showerror("Error", "无效的化学式 (Invalid Formula)")
                
    def del_precursor(self):
        sel = self.precursor_listbox.curselection()
        if sel:
            self.precursor_listbox.delete(sel)
            self.refresh_compound_calc_ui()
            
    def clear_precursors(self):
        self.precursor_listbox.delete(0, tk.END)
        self.refresh_compound_calc_ui()
        
    def refresh_compound_calc_ui(self):
        # Clear calculation frame
        for widget in self.comp_calc_frame.winfo_children():
            widget.destroy()
            
        self.comp_total_mass_var = tk.StringVar(value="合成总质量 (Total Mass): 0.0000 g")
        ttk.Label(self.comp_calc_frame, textvariable=self.comp_total_mass_var, font=('Arial', 10, 'bold')).pack(pady=5)
            
        precursors = self.precursor_listbox.get(0, tk.END)
        if not precursors:
            ttk.Label(self.comp_calc_frame, text="请先添加原料").pack(pady=10)
            return
            
        self.comp_entries = [] # List of vars corresponding to listbox order
        self.comp_diff_vars = []
        
        # Header
        grid_frame = ttk.Frame(self.comp_calc_frame)
        grid_frame.pack(fill='x', padx=5, pady=5)
        ttk.Label(grid_frame, text="原料 (Precursor)").grid(row=0, column=0, padx=5)
        ttk.Label(grid_frame, text="质量 (Mass)").grid(row=0, column=1, padx=5)
        ttk.Label(grid_frame, text="增减 (Diff)").grid(row=0, column=2, padx=5)
        ttk.Label(grid_frame, text="操作").grid(row=0, column=3, padx=5)
        
        for i, p in enumerate(precursors):
            row = i + 1
            ttk.Label(grid_frame, text=p).grid(row=row, column=0, padx=5, pady=2)
            
            var = tk.StringVar()
            entry = ttk.Entry(grid_frame, textvariable=var)
            entry.grid(row=row, column=1, padx=5, pady=2)
            self.comp_entries.append(var)
            
            d_var = tk.StringVar()
            ttk.Label(grid_frame, textvariable=d_var, foreground='blue').grid(row=row, column=2, padx=5, pady=2)
            self.comp_diff_vars.append(d_var)
            
            ttk.Button(grid_frame, text="以此计算", 
                       command=lambda idx=i: self.calculate_compound(idx)).grid(row=row, column=3, padx=5, pady=2)
                       
    def calculate_compound(self, known_idx):
        target = self.comp_target_var.get().strip()
        if not target:
            messagebox.showerror("Error", "请输入目标产物化学式")
            return
            
        precursors = self.precursor_listbox.get(0, tk.END)
        
        try:
            known_mass = float(self.comp_entries[known_idx].get())
        except ValueError:
            messagebox.showerror("Error", "请输入有效质量数值")
            return
            
        # Clear diffs
        if hasattr(self, 'comp_diff_vars'):
            for v in self.comp_diff_vars:
                v.set("")
            
        results, error_msg = calculate_compounds_mode(target, precursors, known_idx, known_mass)
        
        if error_msg:
            messagebox.showerror("Error", error_msg)
        elif results:
            for i, p in enumerate(precursors):
                val = results.get(p, 0.0)
                self.comp_entries[i].set(f"{val:.4f}")
            
            # Save state for correction
            self.last_compound_calculation = {
                "target": target,
                "precursors": precursors,
                "base_idx": known_idx,
                "base_mass": known_mass,
                "results": results,
                "correction": None
            }
            
            # Update Combobox
            self.comp_corr_cb['values'] = precursors
            self.comp_corr_var.set(precursors[known_idx])
            self.comp_corr_mass_var.set(f"{known_mass:.4f}")
            
            # Update Total Mass
            total_mass = sum(results.values())
            self.comp_total_mass_var.set(f"合成总质量 (Total Mass): {total_mass:.4f} g")


import tkinter as tk
import numpy as np #pyright: ignore[reportMissingImports, reportMissingModuleSource]
import matplotlib.pyplot as plt # pyright: ignore[reportMissingModuleSource]
from tkinter import messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg # pyright: ignore[reportMissingModuleSource]
from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk  # pyright: ignore[reportMissingModuleSource]

# --- GLOBAL VARIABLES ---
equation_entries = []       
parametric_vars = []        
current_lines = []          
neon_colors = ['#00ffcc', '#ff00ff', '#ffff00', '#ff3333', '#33ff33', '#ff9900', '#cc00ff', '#00ccff', '#ff00aa', '#aaff00'] 
zoom_cid = None             

# --- 1. CORE MATH ENGINE ---
def safe_sqrt(v):
    v_arr = np.asarray(v)
    return np.sqrt(np.where(v_arr >= 0, v_arr, np.nan))

def evaluate_equation(equation, is_parametric, x_min, x_max):

    base_env = {"sin": np.sin, "cos": np.cos, "tan": np.tan, "sqrt": safe_sqrt, "π": np.pi}
    
    if is_parametric and "," in equation:
        t = np.linspace(-10 * np.pi, 10 * np.pi, 8000)
        env = {**base_env, "t": t}
        x_eq, y_eq = equation.split(",", 1)
        
        x_val = eval(x_eq, {"__builtins__": None}, env)
        y_val = eval(y_eq, {"__builtins__": None}, env)
        
        # Failsafe for constants (e.g., graphing x = 5)
        if isinstance(x_val, (int, float)): x_val = np.full_like(t, x_val)
        if isinstance(y_val, (int, float)): y_val = np.full_like(t, y_val)
        return x_val, y_val
    else:
        x = np.linspace(x_min, x_max, 4000)
        env = {**base_env, "x": x}
        y = eval(equation, {"__builtins__": None}, env)
        return x, y

# --- 2. GRAPH STYLING ---
def style_graph(ax):

    ax.set_facecolor("#121212")        
    ax.tick_params(colors="#aaaaaa", labelsize=10)     
    for spine in ax.spines.values(): spine.set_color("#444444")       
    ax.grid(True, color='#333333', linestyle='-', linewidth=0.5) 
    ax.axhline(0, color='#666666', linewidth=1.2) 
    ax.axvline(0, color='#666666', linewidth=1.2) 
    ax.set_aspect('equal')

# --- 3. EVENT LISTENERS & DRAWING ---
def on_zoom_pan(ax_instance):

    if not current_lines: return    
    x_min, x_max = ax_instance.get_xlim()
    
    for i, entry_box in enumerate(equation_entries):
        equation = entry_box.get().strip().replace("^", "**")
        if not equation or i >= len(current_lines) or current_lines[i] is None: continue
            
        try:
            is_param = parametric_vars[i].get()
            x_data, y_data = evaluate_equation(equation, is_param, x_min, x_max)
            current_lines[i].set_data(x_data, y_data)
        except: pass
        
    ax_instance.figure.canvas.draw_idle() 

def plot_graph_button():

    global current_lines, zoom_cid
    if zoom_cid is not None: ax.callbacks.disconnect(zoom_cid)
    
    x_min, x_max = ax.get_xlim()
    y_min, y_max = ax.get_ylim()
    if x_min == 0.0 and x_max == 1.0:
        x_min, x_max, y_min, y_max = -3.5, 3.5, -3.5, 3.5
        
    ax.clear()
    style_graph(ax)
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    current_lines = [] 
    
    for i, entry_box in enumerate(equation_entries):
        equation = entry_box.get().strip().replace("^", "**")
        if not equation:
            current_lines.append(None) 
            continue
            
        try:
            is_param = parametric_vars[i].get()
            x_data, y_data = evaluate_equation(equation, is_param, x_min, x_max)
            
            color = neon_colors[i % len(neon_colors)]
            line = ax.plot(x_data, y_data, color=color, linewidth=2, alpha=0.9)[0] 
            current_lines.append(line)
        except Exception as e:
            current_lines.append(None)     
            entry_box.config(bg="#ff4444")  
            messagebox.showerror("Syntax Error", f"Equation {i+1} is invalid:\n{e}")
            
    zoom_cid = ax.callbacks.connect('xlim_changed', on_zoom_pan)
    canvas.draw()

# --- 4. GUI COMPONENTS ---
def add_equation_box():
    row_frame = tk.Frame(inputs_frame, bg="#1e1e1e")
    row_frame.pack(pady=10) 
    
    color_hex = neon_colors[len(equation_entries) % len(neon_colors)]
    
    tk.Label(row_frame, text="●", fg=color_hex, bg="#1e1e1e", font=("Arial", 20)).pack(side=tk.LEFT, padx=(0, 10))
    
    new_entry = tk.Entry(row_frame, font=("Consolas", 18), width=22, bg="#252525", fg="#ffffff", 
                         insertbackground="#00ffcc", relief="flat", highlightthickness=1, 
                         highlightbackground="#333333", highlightcolor=color_hex)
    new_entry.pack(side=tk.LEFT, ipady=8)
    equation_entries.append(new_entry)
    
    is_param_var = tk.BooleanVar(value=False)
    parametric_vars.append(is_param_var)
    
    tk.Checkbutton(row_frame, text="Parametric", variable=is_param_var, 
                   bg="#1e1e1e", fg="#888888", font=("Segoe UI", 12),
                   selectcolor="#252525", activebackground="#1e1e1e", 
                   activeforeground="#ffffff", relief="flat").pack(side=tk.LEFT, padx=10)
    new_entry.focus_set()
    
    def clear_error_color(event):
        event.widget.config(bg="#2a2a2a")
    new_entry.bind("<Key>", clear_error_color)
    equation_entries.append(new_entry)
    parametric_vars.append(is_param_var)

def insert_to_keyboard(val):
    focused = root.focus_get()
    if isinstance(focused, tk.Entry): focused.insert(tk.INSERT, val)

# --- 5. MAIN APPLICATION SETUP ---
root = tk.Tk()
root.title("Graphing Application")
root.geometry("1400x800") 
root.configure(bg="#1e1e1e")

# Left Panel setup
left_panel = tk.Frame(root, bg="#1e1e1e")
left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=50, pady=30)

tk.Label(left_panel, text="GRAPHING ENGINE", font=("Segoe UI", 24, "bold"), fg="#555555", bg="#1e1e1e").pack(pady=(10, 30))

inputs_frame = tk.Frame(left_panel, bg="#1e1e1e")
inputs_frame.pack(side=tk.TOP, fill=tk.X)

# Keyboard setup
keyboard_frame = tk.Frame(left_panel, bg="#1e1e1e")
keyboard_frame.pack(side=tk.TOP, pady=35)

for row_keys in [['sin(', 'cos(', 'tan(', 'sqrt(', 'π'], ['t', '^', ',', '(', ')']]:
    row_f = tk.Frame(keyboard_frame, bg="#1e1e1e")
    row_f.pack(side=tk.TOP, pady=5)
    for key in row_keys:
        tk.Button(row_f, text=key, font=("Consolas", 16), bg="#2a2a2a", fg="#cccccc", relief="flat", 
                  activebackground="#444444", activeforeground="#ffffff", cursor="hand2", 
                  command=lambda k=key: insert_to_keyboard(k)).pack(side=tk.LEFT, padx=4, ipadx=14, ipady=8)

# Action Buttons
buttons_frame = tk.Frame(left_panel, bg="#1e1e1e")
buttons_frame.pack(side=tk.TOP, pady=20)

tk.Button(buttons_frame, text="+ Add Equation", font=("Segoe UI", 14, "bold"), bg="#2a2a2a", fg="#aaaaaa", relief="flat", 
          activebackground="#444444", activeforeground="#ffffff", cursor="hand2", 
          command=add_equation_box).pack(side=tk.LEFT, padx=(0, 15), ipadx=20, ipady=10)

tk.Button(buttons_frame, text="Graph It", font=("Segoe UI", 14, "bold"), bg="#00ffcc", fg="#000000", relief="flat", 
          activebackground="#33ffdd", activeforeground="#000000", cursor="hand2", 
          command=plot_graph_button).pack(side=tk.LEFT, ipadx=30, ipady=10)

add_equation_box()

# Right Panel (Graph) setup
right_panel = tk.Frame(root, bg="#1e1e1e")
right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 40), pady=30)

fig, ax = plt.subplots(figsize=(8, 7), facecolor="#1e1e1e") 
canvas = FigureCanvasTkAgg(fig, master=right_panel)
canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

toolbar_frame = tk.Frame(right_panel, bg="#1e1e1e", highlightthickness=1, highlightbackground="#444444")
toolbar_frame.pack(side=tk.BOTTOM, pady=(15, 0))

toolbar = NavigationToolbar2Tk(canvas, toolbar_frame)
toolbar.update()
toolbar.config(background="#cccccc")
for button in toolbar.winfo_children():
    button.config(background="#cccccc", relief="flat", cursor="hand2")

plot_graph_button()
root.mainloop()
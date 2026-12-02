import tkinter as tk
from tkinter import messagebox
from tkinter import font as tkfont
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import warnings
import re

# Suppress NumPy warnings (e.g., trying to find the square root of a negative number)
warnings.filterwarnings('ignore')

# Upgrade Matplotlib Fonts to look modern
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Segoe UI', 'Roboto', 'Helvetica', 'Arial']

class GraphingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Neon Graphing Engine Pro")
        self.root.geometry("1400x850")
        self.root.configure(bg="#121212") 
        
        # Dynamically find the best available modern font on the user's PC
        available_fonts = tkfont.families()
        preferred_fonts = ["Cascadia Code", "Fira Code", "JetBrains Mono", "Consolas", "Courier New"]
        
        selected_font = "Courier New" # Ultimate fallback
        for f in preferred_fonts:
            if f in available_fonts:
                selected_font = f
                break
                
        # Tkinter requires exactly (Font_Name, Size)
        self.math_font = (selected_font, 15)
        
        # State variables
        self.equations = [] 
        self.neon_colors = ['#00ffcc', '#ff00ff', '#ffff00', '#ff3333', 
                            '#33ff33', '#ff9900', '#cc00ff', '#00ccff', '#ff00aa', '#aaff00']
        self.zoom_cid = None
        self.debounce_timer = None
        
        self.setup_ui()
        self.add_equation_box() 

    def setup_ui(self):
        # --- LEFT PANEL (Inputs) ---
        self.left_panel = tk.Frame(self.root, bg="#121212", width=450)
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=40, pady=30)
        
        tk.Label(self.left_panel, text="NEON GRAPH", font=("Segoe UI", 28, "bold"), 
                 fg="#ffffff", bg="#121212").pack(pady=(10, 5))
        tk.Label(self.left_panel, text="Implicit • Parametric • Cartesian", font=("Segoe UI", 10), 
                 fg="#00ffcc", bg="#121212").pack(pady=(0, 30))

        # Scrollable area for equations
        self.canvas_scroll = tk.Canvas(self.left_panel, bg="#121212", highlightthickness=0)
        self.scroll_y = tk.Scrollbar(self.left_panel, orient="vertical", command=self.canvas_scroll.yview)
        self.inputs_frame = tk.Frame(self.canvas_scroll, bg="#121212")
        self.inputs_frame.bind(
            "<Configure>",
            lambda e: self.canvas_scroll.configure(scrollregion=self.canvas_scroll.bbox("all"))
        )
        self.canvas_scroll.create_window((0, 0), window=self.inputs_frame, anchor="nw")
        self.canvas_scroll.configure(yscrollcommand=self.scroll_y.set)
        self.canvas_scroll.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # --- KEYBOARD ---
        keyboard_frame = tk.Frame(self.left_panel, bg="#121212")
        keyboard_frame.pack(side=tk.TOP, pady=25)

        keys = [
            ['sin(', 'cos(', 'tan(', 'log(', 'sqrt('],
            ['π', 'e', 't', ',', '='], # Added '=' for implicit equations
            ['(', ')', '^', '*', '/']
        ]
        
        for row in keys:
            row_f = tk.Frame(keyboard_frame, bg="#121212")
            row_f.pack(side=tk.TOP, pady=4)
            for key in row:
                btn = tk.Button(row_f, text=key, font=self.math_font, bg="#222222", fg="#cccccc", 
                                relief="flat", activebackground="#444444", activeforeground="#ffffff", 
                                cursor="hand2", width=5,
                                command=lambda k=key: self.insert_to_keyboard(k))
                btn.pack(side=tk.LEFT, padx=3, ipady=4)

        # --- ACTION BUTTONS ---
        buttons_frame = tk.Frame(self.left_panel, bg="#121212")
        buttons_frame.pack(side=tk.BOTTOM, pady=20, fill=tk.X)

        tk.Button(buttons_frame, text="+ Add Equation", font=("Segoe UI", 12, "bold"), bg="#222222", 
                  fg="#aaaaaa", relief="flat", activebackground="#333333", activeforeground="#ffffff", 
                  cursor="hand2", command=self.add_equation_box).pack(side=tk.LEFT, padx=(0, 10), expand=True, fill=tk.X, ipady=12)

        tk.Button(buttons_frame, text="Graph It", font=("Segoe UI", 12, "bold"), bg="#00ffcc", 
                  fg="#000000", relief="flat", activebackground="#33ffdd", activeforeground="#000000", 
                  cursor="hand2", command=self.plot_graph).pack(side=tk.LEFT, expand=True, fill=tk.X, ipady=12)

        # --- RIGHT PANEL (Graph) ---
        self.right_panel = tk.Frame(self.root, bg="#1e1e1e", bd=0, highlightthickness=1, highlightbackground="#333333")
        self.right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 40), pady=40)

        self.fig, self.ax = plt.subplots(figsize=(8, 7), facecolor="#1e1e1e") 
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_panel)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Coordinate Tracker Label (Bottom Right of graph)
        self.coord_label = self.fig.text(0.98, 0.02, "(0.00, 0.00)", color="#00ffcc", 
                                         fontsize=12, ha="right", va="bottom", fontfamily="monospace")

        # Toolbar customization
        toolbar_frame = tk.Frame(self.right_panel, bg="#1e1e1e")
        toolbar_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.config(background="#1e1e1e")
        self.toolbar._message_label.config(background="#1e1e1e", foreground="#aaaaaa")
        
        for button in self.toolbar.winfo_children():
            button.config(background="#1e1e1e", relief="flat", cursor="hand2")
            
        # Bind Custom Mouse Events
        self.canvas.mpl_connect('scroll_event', self.on_scroll)
        self.canvas.mpl_connect('motion_notify_event', self.on_mouse_move)
            
        self.ax.set_xlim(-8, 8)
        self.ax.set_ylim(-8, 8)
        self.style_graph()
        self.canvas.draw()

    # --- UI LOGIC ---

    def add_equation_box(self):
        eq_id = len(self.equations)
        color_hex = self.neon_colors[eq_id % len(self.neon_colors)]
        
        row_frame = tk.Frame(self.inputs_frame, bg="#121212")
        row_frame.pack(pady=8, fill=tk.X) 
        
        tk.Label(row_frame, text="■", fg=color_hex, bg="#121212", font=("Arial", 16)).pack(side=tk.LEFT, padx=(0, 10))
        
        entry = tk.Entry(row_frame, font=self.math_font, width=20, bg="#1e1e1e", fg="#ffffff", 
                         insertbackground="#00ffcc", relief="flat", highlightthickness=1, 
                         highlightbackground="#333333", highlightcolor=color_hex)
        entry.pack(side=tk.LEFT, ipady=8)
        entry.bind("<Return>", lambda event: self.plot_graph())
        entry.bind("<Key>", lambda event, e=entry: e.config(bg="#1e1e1e"))
        
        is_param_var = tk.BooleanVar(value=False)
        chk = tk.Checkbutton(row_frame, text="Param", variable=is_param_var, bg="#121212", fg="#888888", 
                             font=("Segoe UI", 11), selectcolor="#222222", activebackground="#121212", 
                             activeforeground="#ffffff", relief="flat")
        chk.pack(side=tk.LEFT, padx=10)
        
        del_btn = tk.Button(row_frame, text="✖", fg="#ff4444", bg="#121212", font=("Arial", 12), relief="flat",
                            activebackground="#121212", activeforeground="#ff0000", cursor="hand2",
                            command=lambda f=row_frame: self.delete_equation(f))
        del_btn.pack(side=tk.RIGHT, padx=5)

        self.equations.append({
            "frame": row_frame,
            "entry": entry,
            "param_var": is_param_var
        })
        entry.focus_set()

    def delete_equation(self, frame_to_delete):
        for i, eq in enumerate(self.equations):
            if eq["frame"] == frame_to_delete:
                eq["frame"].destroy()
                self.equations.pop(i)
                self.plot_graph()
                break

    def insert_to_keyboard(self, val):
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry):
            focused.insert(tk.INSERT, val)

    # --- MATH ENGINE & EVENT LISTENERS ---

    def evaluate_equation(self, equation, is_parametric, x_min, x_max, y_min, y_max):
        base_env = {
            "sin": np.sin, "cos": np.cos, "tan": np.tan, 
            "arcsin": np.arcsin, "arccos": np.arccos, "arctan": np.arctan,
            "sqrt": np.sqrt, "log": np.log, "exp": np.exp, "abs": np.abs,
            "floor": np.floor, "ceil": np.ceil, "sign": np.sign,
            "π": np.pi, "pi": np.pi, "e": np.e
        }
        
        equation = equation.replace("^", "**")
        equation = re.sub(r'(\d)(?=[a-zA-Z(])', r'\1*', equation) 
        
        # 1. IMPLICIT EQUATION HANDLING (e.g. x^2 + y^2 = 25)
        if "=" in equation:
            lhs, rhs = equation.split("=", 1)
            # Create a 2D meshgrid based on current zoom bounds
            X, Y = np.meshgrid(np.linspace(x_min, x_max, 400), np.linspace(y_min, y_max, 400))
            env = {**base_env, "x": X, "y": Y}
            
            z_lhs = eval(lhs, {"__builtins__": None}, env)
            z_rhs = eval(rhs, {"__builtins__": None}, env)
            
            # Subtracted, the root where Z = 0 is our line
            Z = z_lhs - z_rhs 
            return "implicit", (X, Y, Z)

        # 2. PARAMETRIC EQUATION HANDLING
        elif is_parametric:
            t = np.linspace(-15 * np.pi, 15 * np.pi, 10000)
            env = {**base_env, "t": t}
            x_eq, y_eq = equation.split(",", 1)
            
            x_val = eval(x_eq, {"__builtins__": None}, env)
            y_val = eval(y_eq, {"__builtins__": None}, env)
            
            if isinstance(x_val, (int, float)): x_val = np.full_like(t, x_val)
            if isinstance(y_val, (int, float)): y_val = np.full_like(t, y_val)
            return "parametric", (x_val, y_val)
            
        # 3. CARTESIAN EQUATION HANDLING
        else:
            pad = (x_max - x_min) * 0.1
            x = np.linspace(x_min - pad, x_max + pad, 4000)
            env = {**base_env, "x": x}
            y = eval(equation, {"__builtins__": None}, env)
            
            if isinstance(y, (int, float)): y = np.full_like(x, y)
            return "cartesian", (x, y)

    def on_mouse_move(self, event):
        """Updates the live coordinate tracker in the bottom right"""
        if event.inaxes:
            self.coord_label.set_text(f"({event.xdata:.3f}, {event.ydata:.3f})")
            self.canvas.draw_idle()

    def on_scroll(self, event):
        """Custom Scroll Zooming Logic (Centers on mouse, handles independent axis scaling)"""
        if not event.inaxes: return

        # Zoom in/out factor
        base_scale = 1.15
        if event.button == 'up': 
            scale_factor = 1 / base_scale # Zoom In
        elif event.button == 'down': 
            scale_factor = base_scale     # Zoom Out
        else: 
            return

        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        
        xdata, ydata = event.xdata, event.ydata
        x_range = cur_xlim[1] - cur_xlim[0]
        y_range = cur_ylim[1] - cur_ylim[0]
        
        # Check if mouse is hovering near the axes to scale independently
        zoom_x = True
        zoom_y = True
        
        # If hovering in the bottom 5% (near X axis values)
        if ydata < cur_ylim[0] + 0.08 * y_range:
            zoom_y = False # Only scale X
        # If hovering in the left 5% (near Y axis values)
        elif xdata < cur_xlim[0] + 0.08 * x_range:
            zoom_x = False # Only scale Y

        if zoom_x:
            new_width = x_range * scale_factor
            relx = (cur_xlim[1] - xdata) / x_range
            self.ax.set_xlim([xdata - new_width * (1-relx), xdata + new_width * relx])
            
        if zoom_y:
            new_height = y_range * scale_factor
            rely = (cur_ylim[1] - ydata) / y_range
            self.ax.set_ylim([ydata - new_height * (1-rely), ydata + new_height * rely])

        self.canvas.draw_idle()
        
        # Debounce the high-res re-render so it doesn't lag while fast-scrolling
        if self.debounce_timer is not None:
            self.root.after_cancel(self.debounce_timer)
        self.debounce_timer = self.root.after(300, self.plot_graph)

    # --- GRAPHING & RENDERING ---

    def style_graph(self):
        self.ax.set_facecolor("#1e1e1e")        
        self.ax.tick_params(colors="#aaaaaa", labelsize=10)     
        for spine in self.ax.spines.values(): 
            spine.set_color("#555555")       
            
        # Major grid lines
        self.ax.grid(True, which='major', color='#333333', linestyle='-', linewidth=1) 
        
        # Minor grid lines (Adds to that math-calculator aesthetic)
        self.ax.minorticks_on()
        self.ax.grid(True, which='minor', color='#262626', linestyle=':', linewidth=0.5) 
        
        self.ax.axhline(0, color='#777777', linewidth=1.5) 
        self.ax.axvline(0, color='#777777', linewidth=1.5) 
        
        # Removed set_aspect('equal') here because it prevents independent X/Y axis scaling.
        # Our custom scroll logic maintains the scale ratio naturally unless pinched!

    def plot_graph(self):
        # Temporarily disconnect the pan listener to avoid looping
        if self.zoom_cid is not None: 
            self.canvas.mpl_disconnect(self.zoom_cid)
        
        x_min, x_max = self.ax.get_xlim()
        y_min, y_max = self.ax.get_ylim()
            
        self.ax.clear()
        self.style_graph()
        
        # Reapply bounds (ax.clear() removes them)
        self.ax.set_xlim(x_min, x_max)
        self.ax.set_ylim(y_min, y_max)
        
        errors = []

        for i, eq_dict in enumerate(self.equations):
            equation = eq_dict["entry"].get().strip()
            is_param = eq_dict["param_var"].get()
            color = self.neon_colors[i % len(self.neon_colors)]
            
            if not equation: continue
                
            try:
                eq_type, data = self.evaluate_equation(equation, is_param, x_min, x_max, y_min, y_max)
                
                if eq_type == "implicit":
                    X, Y, Z = data
                    # Contour plots the line where Z == 0 (where LHS = RHS)
                    self.ax.contour(X, Y, Z, levels=[0], colors=[color], linewidths=2.5, alpha=0.9)
                else:
                    x_data, y_data = data
                    self.ax.plot(x_data, y_data, color=color, linewidth=2.5, alpha=0.9)
                    
                eq_dict["entry"].config(bg="#1e1e1e") # Success state background
                
            except Exception as e:
                eq_dict["entry"].config(bg="#551111") 
                errors.append(f"Equation {i+1}: {str(e)}")

        # Reconnect Pan Listener for Debounced Redrawing
        self.zoom_cid = self.ax.callbacks.connect('xlim_changed', self.trigger_recalculate)
        self.canvas.draw_idle()

        if errors:
            messagebox.showerror("Math Syntax Error", "\n\n".join(errors))

    def trigger_recalculate(self, ax_instance):
        if self.debounce_timer is not None:
            self.root.after_cancel(self.debounce_timer)
        # Redraw entirely on pan completion to ensure implicit plots and cartesian resolution stay crisp
        self.debounce_timer = self.root.after(300, self.plot_graph)

if __name__ == "__main__":
    root = tk.Tk()
    app = GraphingApp(root)
    root.mainloop()
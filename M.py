#!/usr/bin/env python3
"""
Team Tritans - Mechatronics Design Project
ESP32/Arduino Serial I/O GUI with Real-Time IR Sensor Graphs
MODIFIED: Sends GUI values (0-100) directly, Arduino handles mapping
"""

import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import serial
import threading
import time
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class CircularSpeedIndicator(tk.Canvas):
    """Enhanced circular speed gauge with glow effect"""
    def __init__(self, parent, size=100, max_value=100, **kwargs):
        super().__init__(parent, width=size, height=size, 
                        bg='#2a2a2a', highlightthickness=0, **kwargs)
        self.size = size
        self.max_value = max_value
        self.center = size // 2
        self.radius = (size - 30) // 2
        self.current_value = 0
        self.target_value = 0
        
        self.draw_gauge()
        self.animate()
    
    def draw_gauge(self):
        """Draw the circular speed gauge with enhanced styling"""
        self.delete("all")
        
        # Outer glow ring
        for i in range(2):
            offset = i * 2
            self.create_arc(
                self.center - self.radius - 8 - offset,
                self.center - self.radius - 8 - offset,
                self.center + self.radius + 8 + offset,
                self.center + self.radius + 8 + offset,
                outline='#2196F3', width=1, style='arc',
                start=135, extent=270
            )
        
        # Background track
        self.create_arc(
            self.center - self.radius - 6,
            self.center - self.radius - 6,
            self.center + self.radius + 6,
            self.center + self.radius + 6,
            outline='#333333', width=10, style='arc',
            start=135, extent=270
        )
        
        # Calculate angle and color
        percentage = (self.current_value / self.max_value) * 100
        angle = (percentage / 100) * 270
        
        # Dynamic color
        if percentage < 25:
            color = '#00e676'
        elif percentage < 50:
            color = '#76ff03'
        elif percentage < 75:
            color = '#ffeb3b'
        else:
            color = '#ff5252'
        
        # Active arc
        if angle > 0:
            self.create_arc(
                self.center - self.radius - 5,
                self.center - self.radius - 5,
                self.center + self.radius + 5,
                self.center + self.radius + 5,
                outline='#000000', width=9, style='arc',
                start=135, extent=angle
            )
            self.create_arc(
                self.center - self.radius - 6,
                self.center - self.radius - 6,
                self.center + self.radius + 6,
                self.center + self.radius + 6,
                outline=color, width=10, style='arc',
                start=135, extent=angle
            )
        
        # Center circles
        self.create_oval(
            self.center - 28, self.center - 28,
            self.center + 28, self.center + 28,
            fill='#1a1a1a', outline=''
        )
        
        self.create_oval(
            self.center - 26, self.center - 26,
            self.center + 26, self.center + 26,
            fill='#252525', outline=''
        )
        
        # Labels
        self.create_text(
            self.center, self.center - 10,
            text="SPEED", font=('Arial', 6, 'bold'),
            fill='#888888'
        )
        
        self.create_text(
            self.center, self.center + 5,
            text=str(int(self.current_value)), font=('Arial', 18, 'bold'),
            fill='#ffffff'
        )
        
        self.create_text(
            self.center, self.center + 18,
            text=f"{int(percentage)}%", font=('Arial', 8, 'bold'),
            fill=color
        )
    
    def set_value(self, value):
        """Set target value with animation"""
        self.target_value = max(0, min(self.max_value, value))
    
    def animate(self):
        """Smooth animation to target value"""
        if abs(self.current_value - self.target_value) > 0.5:
            diff = self.target_value - self.current_value
            self.current_value += diff * 0.15
            self.draw_gauge()
        elif self.current_value != self.target_value:
            self.current_value = self.target_value
            self.draw_gauge()
        
        self.after(30, self.animate)


class ModernSerialGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Team Tritans - Control Panel")
        
        # Serial settings
        self.COM_PORT = "COM5"
        self.BAUD_RATE = 9600
        self.serial_port = None
        self.run_serial = True
        
        # Protocol constants
        self.START = 255
        self.ZERO = 0
        self.START_CMD = 5
        self.STOP_CMD = 6
        
        # Command bytes
        self.READ_IR = 4
        self.OUTPUT1 = 2
        self.OUTPUT2 = 3
        
        # System state
        self.system_running = False
        
        # Timer variables
        self.timer_running = False
        self.start_time = 0
        self.elapsed_time = 0
        
        # Data storage
        self.IR1 = 0
        self.IR2 = 0
        self.Outputs = [0, 0, 0, 0]
        self.Inputs = [0, 0, 0, 0, 0]
        
        # Real-time graph data
        self.ir1_data = deque(maxlen=200)
        self.ir2_data = deque(maxlen=200)
        
        # DAC pin states
        self.DACPIN1 = [9,8,7,6,5,4,3,2]
        self.DACPIN2 = ['A2','A3','A4','A5','A1','A0',11,10]
        
        # Setup GUI
        self.setup_styles()
        self.setup_gui()
        self.connect_serial()
        
        # Start reading thread
        self.start_reading_thread()
        self.start_periodic_requests()
        
        # Start timer update loop
        self.update_timer_display()
    
    def setup_styles(self):
        """Configure modern ttk styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Horizontal.TScale', 
                       background='#2a2a2a',
                       troughcolor='#333333',
                       borderwidth=0,
                       sliderrelief='flat')
        style.map('Horizontal.TScale',
                 background=[('active', '#2196F3')])
    
    def setup_gui(self):
        """Setup the enhanced GUI layout"""
        # Header
        header_frame = tk.Frame(self.root, bg='#1e1e1e', height=35)
        header_frame.pack(side=tk.TOP, fill=tk.X)
        header_frame.pack_propagate(False)
        
        tk.Label(header_frame, text="TEAM TRITANS", bg='#1e1e1e',
                fg='#00e676', font=('Arial', 11, 'bold')).pack(pady=(4,0))
        
        tk.Label(header_frame, text="Control System",
                bg='#1e1e1e', fg='#2196F3', font=('Arial', 7)).pack()
        
        # Status bar at bottom
        status_frame = tk.Frame(self.root, bg='#252525', height=22)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        status_frame.pack_propagate(False)
        
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(status_frame, textvariable=self.status_var, bg='#252525',
                fg='#00e676', font=('Arial', 7)).pack(side=tk.LEFT, padx=10, pady=3)
        
        self.conn_indicator = tk.Canvas(status_frame, width=10, height=10,
                                       bg='#252525', highlightthickness=0)
        self.conn_indicator.pack(side=tk.RIGHT, padx=10, pady=3)
        self.conn_circle = self.conn_indicator.create_oval(2, 2, 8, 8, fill='#ff5252', outline='')
        
        # Main content area
        main_frame = tk.Frame(self.root, bg='#1e1e1e')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # Configure grid for 3 columns
        main_frame.grid_columnconfigure(0, weight=1, minsize=250)
        main_frame.grid_columnconfigure(1, weight=2, minsize=420)
        main_frame.grid_columnconfigure(2, weight=1, minsize=160)
        
        # Left Panel
        left_panel = tk.Frame(main_frame, bg='#1e1e1e')
        left_panel.grid(row=0, column=0, sticky='nsew', padx=(0,4))
        
        # Middle Panel
        middle_panel = tk.Frame(main_frame, bg='#1e1e1e')
        middle_panel.grid(row=0, column=1, sticky='nsew', padx=4)
        
        # Right Panel
        right_panel = tk.Frame(main_frame, bg='#1e1e1e')
        right_panel.grid(row=0, column=2, sticky='nsew', padx=(4,0))
        
        # Build panels
        self.build_left_panel(left_panel)
        self.build_middle_panel(middle_panel)
        self.build_right_panel(right_panel)
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def build_left_panel(self, parent):
        """Build left control panel"""
        # START/STOP Control Card
        control_card = self.make_card(parent, "CONTROL", '#ff5252')
        
        button_frame = tk.Frame(control_card, bg='#2a2a2a')
        button_frame.pack(pady=4, padx=6, fill=tk.X)
        
        self.start_button = tk.Button(button_frame, text="START", 
                                      bg='#4caf50', fg='#ffffff',
                                      font=('Arial', 8, 'bold'), relief='flat',
                                      pady=4, cursor='hand2',
                                      command=self.send_start)
        self.start_button.pack(fill=tk.X, pady=(0,3))
        
        self.stop_button = tk.Button(button_frame, text="STOP",
                                     bg='#f44336', fg='#ffffff',
                                     font=('Arial', 8, 'bold'), relief='flat',
                                     pady=4, cursor='hand2', state=tk.DISABLED,
                                     command=self.send_stop)
        self.stop_button.pack(fill=tk.X)
        
        # System state indicator
        self.state_label = tk.Label(button_frame, text="STOPPED", 
                                    bg='#2a2a2a', fg='#f44336',
                                    font=('Arial', 7, 'bold'))
        self.state_label.pack(pady=(4,0))
        
        # TIMER DISPLAY CARD
        timer_card = self.make_card(parent, "TIMER", '#ffeb3b')
        
        timer_display_frame = tk.Frame(timer_card, bg='#1a1a1a', height=40)
        timer_display_frame.pack(fill=tk.X, padx=6, pady=4)
        timer_display_frame.pack_propagate(False)
        
        tk.Label(timer_display_frame, text="TIME", bg='#1a1a1a',
                fg='#888888', font=('Arial', 6)).pack(pady=(3,1))
        
        self.timer_label = tk.Label(timer_display_frame, text="00:00.000", 
                                    bg='#1a1a1a', fg='#ffeb3b',
                                    font=('Courier', 14, 'bold'))
        self.timer_label.pack()
        
        # Speed Indicators Card
        card1 = self.make_card(parent, "OUTPUTS", '#2196F3')
        
        gauge_frame = tk.Frame(card1, bg='#2a2a2a')
        gauge_frame.pack(pady=4)
        
        # Gauge 1
        g1_frame = tk.Frame(gauge_frame, bg='#2a2a2a')
        g1_frame.pack(side=tk.LEFT, padx=3)
        tk.Label(g1_frame, text="OUT 1", bg='#2a2a2a', fg='#00e676',
                font=('Arial', 6, 'bold')).pack(pady=1)
        self.speed_gauge1 = CircularSpeedIndicator(g1_frame, size=85)
        self.speed_gauge1.pack()
        
        # Gauge 2
        g2_frame = tk.Frame(gauge_frame, bg='#2a2a2a')
        g2_frame.pack(side=tk.LEFT, padx=3)
        tk.Label(g2_frame, text="OUT 2", bg='#2a2a2a', fg='#ff9800',
                font=('Arial', 6, 'bold')).pack(pady=1)
        self.speed_gauge2 = CircularSpeedIndicator(g2_frame, size=85)
        self.speed_gauge2.pack()
        
        # Output 1 Controls
        card2 = self.make_card(parent, "OUTPUT 1", '#00e676')
        self.build_output_controls(card2, 1)
        
        # Output 2 Controls  
        card3 = self.make_card(parent, "OUTPUT 2", '#ff9800')
        self.build_output_controls(card3, 2)
    
    def build_middle_panel(self, parent):
        """Build middle graph panel"""
        card = self.make_card(parent, "IR SENSOR DATA", '#2196F3')
        
        # Graph with optimized size
        self.fig = Figure(figsize=(5.8,5.8), dpi=80, facecolor='#2a2a2a')
        self.ax = self.fig.add_subplot(111, facecolor='#1a1a1a')
        self.ax.set_title("IR Sensors", color='#ffffff', fontsize=9, weight='bold')
        self.ax.set_xlabel("Samples", color='#ffffff', fontsize=7)
        self.ax.set_ylabel("Value", color='#ffffff', fontsize=7)
        self.ax.tick_params(colors='#888888', labelsize=6)
        
        for spine in ['bottom', 'left']:
            self.ax.spines[spine].set_color('#444444')
        for spine in ['top', 'right']:
            self.ax.spines[spine].set_visible(False)
        
        self.line_ir1, = self.ax.plot([], [], color='#ff5252', linewidth=1.5,
                                      label="IR 1 (A6)", alpha=0.9)
        self.line_ir2, = self.ax.plot([], [], color='#03a9f4', linewidth=1.5,
                                      label="IR 2 (A7)", alpha=0.9)
        
        self.ax.set_ylim(0, 270)
        self.ax.legend(loc="upper right", facecolor='#2a2a2a',
                      edgecolor='#444444', labelcolor='#ffffff', fontsize=6)
        self.ax.grid(True, alpha=0.15, color='#444444', linestyle='--')
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=card)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=6, pady=4)
    
    def build_right_panel(self, parent):
        """Build right status panel"""
        # IR Sensor Values
        card_ir = self.make_card(parent, "SENSORS", '#ff5252')
        
        # IR Sensor 1
        ir1_frame = tk.Frame(card_ir, bg='#1a1a1a', height=36)
        ir1_frame.pack(fill=tk.X, padx=4, pady=(4,2))
        ir1_frame.pack_propagate(False)
        
        tk.Label(ir1_frame, text="IR 1", bg='#1a1a1a',
                fg='#888888', font=('Arial', 6)).pack(pady=(2,0))
        self.ir1_display = tk.Label(ir1_frame, text="0", bg='#1a1a1a',
                                    fg='#ff5252', font=('Arial', 16, 'bold'))
        self.ir1_display.pack()
        
        # IR Sensor 2
        ir2_frame = tk.Frame(card_ir, bg='#1a1a1a', height=36)
        ir2_frame.pack(fill=tk.X, padx=4, pady=(2,4))
        ir2_frame.pack_propagate(False)
        
        tk.Label(ir2_frame, text="IR 2", bg='#1a1a1a',
                fg='#888888', font=('Arial', 6)).pack(pady=(2,0))
        self.ir2_display = tk.Label(ir2_frame, text="0", bg='#1a1a1a',
                                    fg='#03a9f4', font=('Arial', 16, 'bold'))
        self.ir2_display.pack()
        
        # Status info
        status_card = self.make_card(parent, "STATUS", '#00e676')
        
        info_frame = tk.Frame(status_card, bg='#2a2a2a')
        info_frame.pack(padx=4, pady=4)
        
        tk.Label(info_frame, text="Auto-Read", bg='#2a2a2a',
                fg='#00e676', font=('Arial', 7, 'bold')).pack(pady=1)
        
        tk.Label(info_frame, text="200ms", bg='#2a2a2a',
                fg='#888888', font=('Arial', 6)).pack(pady=1)
        
        # DAC1 Pins
        card3 = self.make_card(parent, "DAC1", '#ff9800')
        
        pins_frame = tk.Frame(card3, bg='#2a2a2a')
        pins_frame.pack(padx=4, pady=4)
        
        self.pin_labels = []
        for i in range(8):
            pin_lbl = tk.Label(pins_frame, text=f"D{self.DACPIN1[i]}:L",
                             bg='#d32f2f', fg='#ffffff', font=('Courier', 6, 'bold'),
                             relief='flat', padx=3, pady=1, width=9)
            pin_lbl.pack(fill=tk.X, pady=0)
            self.pin_labels.append(pin_lbl)
    
    def make_card(self, parent, title, color):
        """Create a card widget"""
        container = tk.Frame(parent, bg='#1e1e1e')
        container.pack(fill=tk.BOTH, expand=True, pady=(0,4))
        
        tk.Frame(container, bg=color, height=2).pack(fill=tk.X)
        
        card = tk.Frame(container, bg='#2a2a2a')
        card.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(card, text=title, bg='#2a2a2a', fg=color,
                font=('Arial', 7, 'bold')).pack(anchor=tk.W, padx=6, pady=(3,2))
        
        return card
    
    def build_output_controls(self, parent, num):
        """Build output control widgets"""
        ctrl_frame = tk.Frame(parent, bg='#2a2a2a')
        ctrl_frame.pack(fill=tk.X, padx=6, pady=(0,6))
        
        tk.Label(ctrl_frame, text="Value (0-100):", bg='#2a2a2a',
                fg='#ffffff', font=('Arial', 7)).pack(anchor=tk.W, pady=(2,1))
        
        if num == 1:
            self.output1_var = tk.DoubleVar(value=50.0)
            ttk.Scale(ctrl_frame, from_=0, to=100, variable=self.output1_var,
                     orient=tk.HORIZONTAL, command=self.update_output1_display).pack(fill=tk.X, pady=2)
            
            self.output1_value_label = tk.Label(ctrl_frame, text="Value: 50",
                                               bg='#2a2a2a', fg='#00e676',
                                               font=('Arial', 9, 'bold'))
            self.output1_value_label.pack(anchor=tk.W, pady=(2,4))
            
            input_frame = tk.Frame(ctrl_frame, bg='#2a2a2a')
            input_frame.pack(fill=tk.X, pady=(0,4))
            
            tk.Label(input_frame, text="Quick:", bg='#2a2a2a',
                    fg='#ffffff', font=('Arial', 7)).pack(side=tk.LEFT, padx=(0,4))
            
            self.output1_entry = tk.Entry(input_frame, bg='#1e1e1e', fg='#ffffff',
                                         font=('Arial', 8), width=6, relief='flat', bd=2)
            self.output1_entry.pack(side=tk.LEFT, padx=(0,4))
            self.output1_entry.bind('<Return>', lambda e: self.set_output1_from_entry())
            
            tk.Button(input_frame, text="SET", bg='#2196F3', fg='#ffffff',
                     font=('Arial', 7, 'bold'), relief='flat', padx=8, pady=2,
                     cursor='hand2', command=self.set_output1_from_entry).pack(side=tk.LEFT)
            
            tk.Button(ctrl_frame, text="SEND OUTPUT 1", bg='#00e676', fg='#000000',
                     font=('Arial', 8, 'bold'), relief='flat', pady=5,
                     cursor='hand2', command=self.send_output1).pack(fill=tk.X)
        else:
            self.output2_var = tk.DoubleVar(value=50.0)
            ttk.Scale(ctrl_frame, from_=0, to=100, variable=self.output2_var,
                     orient=tk.HORIZONTAL, command=self.update_output2_display).pack(fill=tk.X, pady=2)
            
            self.output2_value_label = tk.Label(ctrl_frame, text="Value: 50",
                                               bg='#2a2a2a', fg='#ff9800',
                                               font=('Arial', 9, 'bold'))
            self.output2_value_label.pack(anchor=tk.W, pady=(2,4))
            
            input_frame = tk.Frame(ctrl_frame, bg='#2a2a2a')
            input_frame.pack(fill=tk.X, pady=(0,4))
            
            tk.Label(input_frame, text="Quick:", bg='#2a2a2a',
                    fg='#ffffff', font=('Arial', 7)).pack(side=tk.LEFT, padx=(0,4))
            
            self.output2_entry = tk.Entry(input_frame, bg='#1e1e1e', fg='#ffffff',
                                         font=('Arial', 8), width=6, relief='flat', bd=2)
            self.output2_entry.pack(side=tk.LEFT, padx=(0,4))
            self.output2_entry.bind('<Return>', lambda e: self.set_output2_from_entry())
            
            tk.Button(input_frame, text="SET", bg='#2196F3', fg='#ffffff',
                     font=('Arial', 7, 'bold'), relief='flat', padx=8, pady=2,
                     cursor='hand2', command=self.set_output2_from_entry).pack(side=tk.LEFT)
            
            tk.Button(ctrl_frame, text="SEND OUTPUT 2", bg='#ff9800', fg='#000000',
                     font=('Arial', 8, 'bold'), relief='flat', pady=5,
                     cursor='hand2', command=self.send_output2).pack(fill=tk.X)
    
    def update_output1_display(self, value):
        """Update Output1 value display"""
        gui_val = int(float(value))
        self.output1_value_label.config(text=f"Value: {gui_val}")
    
    def update_output2_display(self, value):
        """Update Output2 value display"""
        gui_val = int(float(value))
        self.output2_value_label.config(text=f"Value: {gui_val}")
    
    def set_output1_from_entry(self):
        """Set Output1 from manual entry"""
        try:
            value = float(self.output1_entry.get())
            if 0 <= value <= 100:
                self.output1_var.set(value)
                self.update_output1_display(value)
                self.output1_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Invalid Input", "Value must be between 0 and 100")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number")
    
    def set_output2_from_entry(self):
        """Set Output2 from manual entry"""
        try:
            value = float(self.output2_entry.get())
            if 0 <= value <= 100:
                self.output2_var.set(value)
                self.update_output2_display(value)
                self.output2_entry.delete(0, tk.END)
            else:
                messagebox.showerror("Invalid Input", "Value must be between 0 and 100")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number")
    
    def start_timer(self):
        """Start the operation timer"""
        self.timer_running = True
        self.start_time = time.time()
        self.elapsed_time = 0
    
    def stop_timer(self):
        """Stop the operation timer"""
        self.timer_running = False
    
    def update_timer_display(self):
        """Update timer display every 50ms"""
        if self.timer_running:
            self.elapsed_time = time.time() - self.start_time
            
        minutes = int(self.elapsed_time // 60)
        seconds = int(self.elapsed_time % 60)
        milliseconds = int((self.elapsed_time % 1) * 1000)
        
        time_str = f"{minutes:02d}:{seconds:02d}.{milliseconds:03d}"
        self.timer_label.config(text=time_str)
        
        self.root.after(50, self.update_timer_display)
    
    def send_start(self):
        """Send START command with proper timing"""
        gui_value1 = int(self.output1_var.get())
        gui_value2 = int(self.output2_var.get())
        
        # Send GUI values (0-100) directly - Arduino will map to 0-255
        print(f"Sending OUTPUT1: {gui_value1}")
        self.sendIO(self.OUTPUT1, gui_value1)
        time.sleep(0.1)
        
        print(f"Sending OUTPUT2: {gui_value2}")
        self.sendIO(self.OUTPUT2, gui_value2)
        time.sleep(0.1)
        
        # Now send START command
        print("Sending START command")
        if self.sendIO(self.START_CMD, self.ZERO):
            self.system_running = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.state_label.config(text="● RUNNING", fg='#4caf50')
            self.status_var.set(f"STARTED - OUT1={gui_value1} OUT2={gui_value2}")
            
            self.speed_gauge1.set_value(gui_value1)
            self.speed_gauge2.set_value(gui_value2)
            
            self.start_timer()
        else:
            messagebox.showwarning("Send Error", "Failed to send START command")
    
    def send_stop(self):
        """Send STOP command to Arduino and stop timer"""
        if self.sendIO(self.STOP_CMD, self.ZERO):
            self.system_running = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.state_label.config(text="● STOPPED", fg='#f44336')
            self.status_var.set("System STOPPED - Outputs at 50")
            
            self.stop_timer()
            
            self.speed_gauge1.set_value(50)
            self.speed_gauge2.set_value(50)
        else:
            messagebox.showwarning("Send Error", "Failed to send STOP command")
    
    def connect_serial(self):
        """Connect to serial port"""
        try:
            if self.run_serial:
                self.serial_port = serial.Serial(self.COM_PORT, self.BAUD_RATE, timeout=0.1)
                time.sleep(2)
                self.status_var.set(f"Connected to {self.COM_PORT} @ {self.BAUD_RATE}")
                self.conn_indicator.itemconfig(self.conn_circle, fill='#4caf50')
                print("Serial connection established - Arduino ready")
        except Exception as e:
            self.status_var.set(f"Connection Failed - Check port")
            self.conn_indicator.itemconfig(self.conn_circle, fill='#ff5252')
            self.serial_port = None
            print(f"Serial connection error: {e}")
    
    def sendIO(self, PORT, DATA):
        """Send four byte message to Arduino"""
        if self.serial_port is None or not self.serial_port.is_open:
            return False
        
        try:
            self.Outputs[0] = self.START
            self.Outputs[1] = PORT
            self.Outputs[2] = DATA
            self.Outputs[3] = (self.START + PORT + DATA) & 0xFF
            
            self.serial_port.write(bytes(self.Outputs))
            self.serial_port.flush()
            return True
        except Exception as e:
            self.status_var.set(f"✗ Send Error: {e}")
            print(f"Send error: {e}")
            return False
    
    def send_output1(self):
        """Send Output 1 to Arduino DAC1"""
        gui_value = int(self.output1_var.get())
        
        if self.sendIO(self.OUTPUT1, gui_value):
            if self.system_running:
                self.status_var.set(f"Output 1 Applied: {gui_value}")
                self.speed_gauge1.set_value(gui_value)
            else:
                self.status_var.set(f"Output 1 Stored: {gui_value} (Press START to apply)")
                self.speed_gauge1.set_value(gui_value)
    
    def send_output2(self):
        """Send Output 2 to Arduino DAC2"""
        gui_value = int(self.output2_var.get())
        
        if self.sendIO(self.OUTPUT2, gui_value):
            if self.system_running:
                self.status_var.set(f"Output 2 Applied: {gui_value}")
                self.speed_gauge2.set_value(gui_value)
            else:
                self.status_var.set(f"Output 2 Stored: {gui_value} (Press START to apply)")
                self.speed_gauge2.set_value(gui_value)
    
    def request_ir_sensors(self):
        """Request IR sensor values from Arduino"""
        self.sendIO(self.READ_IR, self.ZERO)
    
    def update_dacpins(self, value):
        """Update DAC1 pin display"""
        for i in range(8):
            bit = (value >> i) & 1
            self.pin_labels[i].config(
                text=f"D{self.DACPIN1[i]}:{'H' if bit else 'L'}",
                bg="#4caf50" if bit else "#d32f2f"
            )
    
    def start_periodic_requests(self):
        """Automatically request IR sensor values periodically"""
        def periodic_task():
            while self.run_serial:
                if self.serial_port and self.serial_port.is_open:
                    self.request_ir_sensors()
                time.sleep(0.2)
        
        self.periodic_thread = threading.Thread(target=periodic_task, daemon=True)
        self.periodic_thread.start()
    
    def start_reading_thread(self):
        """Start serial reading thread"""
        self.reading_thread = threading.Thread(target=self.read_serial_data, daemon=True)
        self.reading_thread.start()
    
    def read_serial_data(self):
        """Read and process serial data continuously"""
        while self.run_serial:
            try:
                if not self.serial_port or not self.serial_port.is_open:
                    time.sleep(0.1)
                    continue
                
                if self.serial_port.in_waiting >= 4:
                    self.Inputs[0] = self.serial_port.read(1)[0]
                    
                    if self.Inputs[0] == self.START:
                        self.Inputs[1] = self.serial_port.read(1)[0]
                        command = self.Inputs[1]
                        
                        if command == self.READ_IR:
                            if self.serial_port.in_waiting >= 3:
                                self.Inputs[2] = self.serial_port.read(1)[0]
                                self.Inputs[3] = self.serial_port.read(1)[0]
                                self.Inputs[4] = self.serial_port.read(1)[0]
                                
                                checkSum = (self.Inputs[0] + self.Inputs[1] + 
                                          self.Inputs[2] + self.Inputs[3]) & 0xFF
                                
                                if self.Inputs[4] == checkSum:
                                    self.IR1 = self.Inputs[2]
                                    self.IR2 = self.Inputs[3]
                                    
                                    self.ir1_display.config(text=str(self.IR1))
                                    self.ir2_display.config(text=str(self.IR2))
                                    
                                    self.ir1_data.append(self.IR1)
                                    self.ir2_data.append(self.IR2)
                                    self.update_plot()
                        else:
                            if self.serial_port.in_waiting >= 2:
                                self.serial_port.read(2)
                else:
                    time.sleep(0.01)
            except Exception as e:
                print(f"Read error: {e}")
                time.sleep(0.1)
    
    def update_plot(self):
        """Update real-time graph with IR sensor data"""
        try:
            self.line_ir1.set_data(range(len(self.ir1_data)), list(self.ir1_data))
            self.line_ir2.set_data(range(len(self.ir2_data)), list(self.ir2_data))
            
            max_len = max(len(self.ir1_data), len(self.ir2_data), 50)
            self.ax.set_xlim(0, max_len)
            self.canvas.draw_idle()
        except:
            pass
    
    def on_closing(self):
        """Clean shutdown"""
        print("Shutting down...")
        self.run_serial = False
        time.sleep(0.3)
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    root.geometry("900x650")
    root.configure(bg='#1e1e1e')
    root.resizable(True, True)
    root.minsize(900, 650)
    
    app = ModernSerialGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()